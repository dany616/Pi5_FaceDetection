#!/bin/bash
# OV9281 카메라 인식 점검 스크립트 (sudo 불필요) - cam0, cam1 두 포트를 각각 점검한다.
# 사용법: bash check_camera.sh
# 결과는 화면에 출력하고 logs/camera_check.log 에도 누적 기록한다.
#
# 참고: Pi 5는 config.txt에 dtoverlay가 있는 포트에만 I2C 버스와 센서 전원을 켠다.
#       두 포트를 모두 점검하려면 config.txt에 아래 두 줄이 모두 있어야 한다.
#         dtoverlay=ov9281,cam0,arducam
#         dtoverlay=ov9281,cam1,arducam

DIR="$(cd "$(dirname "$0")" && pwd)"
LOG="$DIR/logs/camera_check.log"
CONFIG=/boot/firmware/config.txt
mkdir -p "$DIR/logs"

# 포트별 RP1 I2C 노드 (Pi 5 기준: cam0=i2c@88000, cam1=i2c@80000)
declare -A I2C_NODE=([cam0]="i2c@88000" [cam1]="i2c@80000")
PORTS=(cam0 cam1)

# 포트의 I2C 노드에 해당하는 리눅스 버스 번호를 찾는다 (없으면 빈 문자열)
find_bus() {
    local node="$1" d
    for d in /sys/bus/i2c/devices/i2c-*; do
        if readlink -f "$d/of_node" 2>/dev/null | grep -q "rp1/$node\$"; then
            basename "$d" | sed 's/^i2c-//'
            return
        fi
    done
}

{
echo "=================================================="
echo "점검 시각: $(date '+%F %T')   가동 시간: $(uptime -p)"
echo "=================================================="

# 1) config.txt 카메라 설정
echo "[1] config.txt 카메라 설정"
grep -nE '^(camera_auto_detect|dtoverlay=ov9281)' "$CONFIG" | sed 's/^/    /'

# 2) libcamera 카메라 목록 (전체 한 번만 실행)
LIST=$(rpicam-hello --list-cameras 2>&1)

# 3) Picamera2 프레임 캡처 테스트 (인식된 카메라마다, 결과에 I2C 노드 표시)
CAPTURE=""
if echo "$LIST" | grep -qi 'ov9281\|ov9282'; then
    CAPTURE=$(python3 - <<'EOF' 2>&1 | grep -E '^(OK|FAIL) '
from picamera2 import Picamera2
for i, info in enumerate(Picamera2.global_camera_info()):
    cam_id = info.get("Id", "")
    try:
        p = Picamera2(i)
        p.configure(p.create_video_configuration(main={"size": (640, 400), "format": "YUV420"}))
        p.start()
        for _ in range(5):
            y = p.capture_array("main")[:400, :640]
        p.stop()
        p.close()
        print(f"OK {cam_id} shape={y.shape} 평균밝기={y.mean():.1f}")
    except Exception as e:
        print(f"FAIL {cam_id} {e}")
EOF
)
fi

# 4) 포트별 점검
declare -A RESULT
for PORT in "${PORTS[@]}"; do
    NODE="${I2C_NODE[$PORT]}"
    echo "[2-$PORT] 포트 $PORT (I2C 노드 $NODE)"

    # 4-1) 오버레이 설정 여부
    if grep -qE "^dtoverlay=ov9281,$PORT(,|\$)" "$CONFIG"; then
        OVL=1; echo "    오버레이     : 설정됨"
    else
        OVL=0; echo "    오버레이     : 없음"
    fi

    # 4-2) I2C 버스 활성 여부
    BUS=$(find_bus "$NODE")
    if [ -n "$BUS" ]; then
        echo "    I2C 버스     : i2c-$BUS"
    else
        echo "    I2C 버스     : 비활성"
    fi

    # 4-3) 커널 드라이버 로그 / 바인딩 여부
    KLOG=""
    BOUND=0
    if [ -n "$BUS" ]; then
        KLOG=$(dmesg 2>/dev/null | grep -E "ov9282 $BUS-0060")
        [ -e "/sys/bus/i2c/devices/$BUS-0060/driver" ] && BOUND=1
    fi
    if [ -n "$KLOG" ]; then
        echo "    드라이버 로그:"
        echo "$KLOG" | sed 's/^/        /'
    else
        echo "    드라이버 로그: (없음)"
    fi
    echo "    드라이버 바인딩: $([ $BOUND = 1 ] && echo 성공 || echo 실패/없음)"

    # 4-4) libcamera 인식 / 캡처 결과
    INLIST=0
    echo "$LIST" | grep -q "$NODE/ov9281" && INLIST=1
    echo "    libcamera 인식: $([ $INLIST = 1 ] && echo 예 || echo 아니오)"
    CAP=$(echo "$CAPTURE" | grep "$NODE/ov9281")
    [ -n "$CAP" ] && echo "    캡처 테스트  : $CAP"

    # 4-5) 포트별 진단
    if echo "$CAP" | grep -q '^OK'; then
        RESULT[$PORT]="✅ 정상: 인식 및 프레임 캡처 성공"
    elif [ $INLIST = 1 ]; then
        RESULT[$PORT]="⚠️  인식됐지만 캡처 실패 → 위 캡처 테스트 에러 확인"
    elif [ $OVL = 0 ]; then
        RESULT[$PORT]="⏭️  점검 불가: config.txt에 dtoverlay=ov9281,$PORT 없음"
    elif [ -z "$BUS" ]; then
        RESULT[$PORT]="❌ 오버레이는 있으나 I2C 버스 비활성 → 재부팅 여부 확인"
    elif echo "$KLOG" | grep -q 'error -5\|fail to write'; then
        RESULT[$PORT]="❌ 센서가 I2C에 응답하지 않음 (error -5) → 이 포트에 카메라 미연결 또는 케이블 불량"
    elif [ -z "$KLOG" ]; then
        RESULT[$PORT]="❌ 드라이버 로그 없음 → 재부팅 여부 확인"
    else
        RESULT[$PORT]="❌ 미인식 → 위 드라이버 로그 확인"
    fi
done

echo "[3] rpicam-hello --list-cameras"
echo "$LIST" | sed 's/^/    /'

# 5) 진단 요약
echo "[진단]"
for PORT in "${PORTS[@]}"; do
    echo "    $PORT: ${RESULT[$PORT]}"
done
if ! echo "${RESULT[cam0]}${RESULT[cam1]}" | grep -q '✅'; then
    echo "    → 두 포트 모두 실패하면: 전원 끈 상태에서 케이블 방향/잠금/22핀 여부, 케이블 교체 확인"
fi
echo
} 2>&1 | tee -a "$LOG"
