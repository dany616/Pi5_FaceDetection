#!/bin/bash
# OV9281 카메라 + OpenCV 환경 설정 스크립트 (sudo로 실행)
# 사용법: sudo bash setup_env.sh [cam0|cam1]   (기본값 cam1)
set -e

PORT="${1:-cam1}"
if [ "$PORT" != "cam0" ] && [ "$PORT" != "cam1" ]; then
    echo "포트는 cam0 또는 cam1 이어야 함: $PORT" >&2
    exit 1
fi

CONFIG=/boot/firmware/config.txt

# 1) OpenCV 설치 (apt 사용, pip 금지)
apt install -y python3-opencv opencv-data

# 2) config.txt 백업 (이미 백업이 있으면 덮어쓰지 않음)
[ -f "$CONFIG.bak" ] || cp "$CONFIG" "$CONFIG.bak"

# 3) 카메라 자동 감지 끄기
sed -i 's/^camera_auto_detect=1$/camera_auto_detect=0/' "$CONFIG"

# 4) OV9281 오버레이 설정 (기존 줄이 있으면 포트만 교체, 없으면 추가)
if grep -q '^dtoverlay=ov9281' "$CONFIG"; then
    sed -i "s/^dtoverlay=ov9281.*/dtoverlay=ov9281,$PORT/" "$CONFIG"
else
    echo "dtoverlay=ov9281,$PORT" >> "$CONFIG"
fi

echo "=== 완료: config.txt 카메라 설정 ==="
grep -nE 'camera_auto_detect|ov9281' "$CONFIG"
echo "재부팅(sudo reboot) 후 적용됩니다."
