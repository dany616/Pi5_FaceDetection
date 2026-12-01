#!/usr/bin/env python3
# OV9281(모노) 카메라로 얼굴을 검출해 가장 큰 얼굴의 중심 좌표와 화면 중앙 기준 오프셋을 출력한다.
#
# 사용 예:
#   python3 face_center.py                       # 좌표만 출력 (헤드리스)
#   python3 face_center.py --show                # 모니터 창에 시각화 (데스크톱/VNC)
#   python3 face_center.py --snapshot snap.jpg   # 시각화 프레임을 파일로 주기 저장 (SSH용)
#   python3 face_center.py --duration 10         # 10초 후 자동 종료
#   python3 face_center.py --exp clahe-minN3 --note "정면, 중앙" --detector haar --clahe --min-neighbors 3 --duration 30
#                                                # 실험 기록: experiments/EXPnn_.../ 에 로그, 태깅 스냅샷, 요약 저장
#   python3 face_center.py --detector haar --show   # 이전 Haar Cascade 검출기 사용 (기본은 YuNet)
import argparse
import os
import signal
import time

import cv2
from picamera2 import Picamera2

# 화면 표시 기본값 (헤드리스 환경에서는 False, --show로 켤 수 있음)
SHOW = False

# 캡처 해상도 (센서 비율 16:10 유지)
W, H = 640, 400

# Haar Cascade 검출 파라미터
CASCADE_PATH = "/usr/share/opencv4/haarcascades/haarcascade_frontalface_default.xml"
SCALE_FACTOR = 1.1
MIN_NEIGHBORS = 5
MIN_SIZE = (50, 50)

# YuNet 검출 파라미터 (모델: OpenCV Zoo face_detection_yunet_2023mar.onnx)
YUNET_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models", "face_detection_yunet_2023mar.onnx")
YUNET_SCORE = 0.5   # 신뢰도 임계값. 흑백 입력이라 점수가 낮게 나와 OpenCV 기본값 0.9 대신 0.5 사용
                    # 근거: 실제 얼굴 최저 0.624 (EXP10 고개 숙임), 빈 화면 오검출 최고 0.38 (EXP11)
YUNET_NMS = 0.3

# 시각화 색상 (표시용 오버레이에만 사용, 검출은 흑백 그대로 수행)
COLOR_BOX = (0, 255, 0)        # 얼굴 박스: 초록
COLOR_CENTER = (0, 0, 255)     # 얼굴 중심점: 빨강
COLOR_SCREEN = (255, 255, 0)   # 화면 중앙 십자선: 하늘색
COLOR_OFFSET = (0, 255, 255)   # 화면 중앙 → 얼굴 중심 화살표: 노랑
COLOR_OTHER = (128, 128, 128)  # 선택되지 않은 다른 얼굴: 회색
COLOR_LANDMARK = (255, 0, 255) # YuNet 랜드마크(눈, 코, 입꼬리): 보라


class HaarDetector:
    name = "haar"

    def __init__(self, args):
        self.cascade = cv2.CascadeClassifier(CASCADE_PATH)
        if self.cascade.empty():
            raise RuntimeError(f"Cascade 파일을 불러올 수 없음: {CASCADE_PATH}")
        self.sf, self.mn = args.scale_factor, args.min_neighbors

    def detect(self, img):
        """흑백 영상 → [(x, y, w, h)], 부가정보(없음)"""
        faces = self.cascade.detectMultiScale(img, scaleFactor=self.sf, minNeighbors=self.mn, minSize=MIN_SIZE)
        return [tuple(int(v) for v in f) for f in faces], {}


class YuNetDetector:
    name = "yunet"

    def __init__(self, args):
        if not os.path.exists(YUNET_PATH):
            raise RuntimeError(f"YuNet 모델 파일이 없음: {YUNET_PATH}")
        self.det = cv2.FaceDetectorYN.create(YUNET_PATH, "", (W, H), args.score, YUNET_NMS)

    def detect(self, img):
        """흑백 영상 → [(x, y, w, h)], {박스: (점수, 랜드마크 5점)}"""
        # YuNet은 3채널 입력이 필요하므로 흑백을 그대로 3채널로 복제 (색 정보 없음)
        _, res = self.det.detect(cv2.cvtColor(img, cv2.COLOR_GRAY2BGR))
        faces, info = [], {}
        if res is not None:
            for r in res:
                box = tuple(int(round(v)) for v in r[:4])
                lm = [(int(r[4 + 2 * k]), int(r[5 + 2 * k])) for k in range(5)]
                faces.append(box)
                info[box] = (float(r[14]), lm)
        return faces, info


def put_label(img, text, org, color, scale=0.5):
    """검은 배경 상자 위에 글자를 써서 어떤 밝기의 배경에서도 읽히게 한다."""
    (tw, th), base = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, scale, 1)
    x, y = org
    # 화면 밖으로 나가지 않도록 위치 보정
    x = max(0, min(x, img.shape[1] - tw - 4))
    y = max(th + 4, min(y, img.shape[0] - base - 2))
    cv2.rectangle(img, (x, y - th - 4), (x + tw + 4, y + base), (0, 0, 0), -1)
    cv2.putText(img, text, (x + 2, y - 2), cv2.FONT_HERSHEY_SIMPLEX, scale, color, 1, cv2.LINE_AA)


def draw_overlay(gray, faces, target, center, fps, info=None, det_name=""):
    """흑백 프레임 위에 얼굴 박스, 중심 좌표, 오프셋 화살표를 그린 표시용 영상을 만든다."""
    # 표시용으로만 3채널 변환 (컬러 오버레이를 그리기 위함)
    vis = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
    center_x, center_y = center

    # 화면 중앙 십자선
    cv2.drawMarker(vis, (center_x, center_y), COLOR_SCREEN, cv2.MARKER_CROSS, 24, 1)

    # 선택되지 않은 얼굴은 회색 얇은 박스
    for (x, y, w, h) in faces:
        if target is None or (x, y, w, h) != target:
            cv2.rectangle(vis, (int(x), int(y)), (int(x + w), int(y + h)), COLOR_OTHER, 1)

    if target is not None:
        x, y, w, h = target
        cx, cy = int(x + w // 2), int(y + h // 2)
        dx, dy = cx - center_x, cy - center_y

        # 얼굴 박스
        cv2.rectangle(vis, (int(x), int(y)), (int(x + w), int(y + h)), COLOR_BOX, 2)
        # YuNet이면 랜드마크와 신뢰도 표시
        score = None
        if info and target in info:
            score, lm = info[target]
            for p in lm:
                cv2.circle(vis, p, 2, COLOR_LANDMARK, -1, cv2.LINE_AA)
        # 화면 중앙 → 얼굴 중심 오프셋 화살표
        if abs(dx) + abs(dy) > 3:
            cv2.arrowedLine(vis, (center_x, center_y), (cx, cy), COLOR_OFFSET, 1, cv2.LINE_AA, tipLength=0.05)
        # 얼굴 중심점 (테두리 원 + 채운 점)
        cv2.circle(vis, (cx, cy), 8, COLOR_CENTER, 1, cv2.LINE_AA)
        cv2.circle(vis, (cx, cy), 3, COLOR_CENTER, -1, cv2.LINE_AA)
        # 얼굴 중심 좌표 라벨 (박스 위쪽, 공간 없으면 박스 아래)
        label_y = int(y) - 6 if y > 24 else int(y + h) + 18
        label = f"({cx},{cy})" + (f" {score:.2f}" if score is not None else "")
        put_label(vis, label, (int(x), label_y), COLOR_CENTER)

        status = f"center=({cx},{cy}) offset=({dx:+d},{dy:+d})"
    else:
        status = "no face"

    # 상단 상태 표시줄
    tag = f"[{det_name.upper()}] " if det_name else ""
    put_label(vis, f"{tag}{status}  fps={fps:.1f}", (4, 18), (255, 255, 255))
    return vis


def parse_args():
    p = argparse.ArgumentParser(description="OV9281 얼굴 중심 좌표 검출 + 시각화")
    p.add_argument("--show", action="store_true", default=SHOW, help="모니터 창에 시각화 표시")
    p.add_argument("--snapshot", metavar="PATH", help="시각화 프레임을 이 경로에 주기적으로 덮어써 저장")
    p.add_argument("--interval", type=float, default=1.0, help="--snapshot 저장 간격(초), 기본 1.0")
    p.add_argument("--duration", type=float, default=0, help="N초 후 자동 종료 (0이면 무한)")
    # 실험용 옵션 (기본값은 CLAUDE.md 설계값 그대로)
    p.add_argument("--detector", choices=["haar", "yunet"], default="yunet", help="검출기 선택, 기본 yunet")
    p.add_argument("--score", type=float, default=YUNET_SCORE, help=f"YuNet 신뢰도 임계값, 기본 {YUNET_SCORE}")
    p.add_argument("--clahe", action="store_true", help="검출 전 CLAHE 국소 대비 보정 적용")
    p.add_argument("--scale-factor", type=float, default=SCALE_FACTOR, help=f"기본 {SCALE_FACTOR}")
    p.add_argument("--min-neighbors", type=int, default=MIN_NEIGHBORS, help=f"기본 {MIN_NEIGHBORS}")
    # 실험 기록 옵션 (랩미팅 자료용)
    p.add_argument("--exp", metavar="TAG", help="실험 태그. 지정하면 experiments/EXPnn_날짜_TAG/ 에 기록")
    p.add_argument("--note", default="", help="실험 메모 (자세, 조명, 위치 등)")
    p.add_argument("--exp-interval", type=float, default=5.0, help="실험 스냅샷 저장 간격(초), 기본 5")
    p.add_argument("--script", metavar="SPEC",
                   help="동작 안내 스크립트: 프리셋 'pose' 또는 '0-5:정면:front,5-10:고개 숙이기:down,...'")
    return p.parse_args()


def main():
    args = parse_args()

    if args.show and not os.environ.get("DISPLAY") and not os.environ.get("WAYLAND_DISPLAY"):
        print("# 경고: 디스플레이가 없어 --show를 끕니다. SSH에서는 --snapshot을 사용하세요.", flush=True)
        args.show = False

    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)) if args.clahe else None
    detector = YuNetDetector(args) if args.detector == "yunet" else HaarDetector(args)
    if args.detector == "yunet":
        print(f"# 설정: detector=yunet clahe={args.clahe} score={args.score}", flush=True)
    else:
        print(f"# 설정: detector=haar clahe={args.clahe} scaleFactor={args.scale_factor} "
              f"minNeighbors={args.min_neighbors}", flush=True)

    script = None
    if args.script:
        from exp_script import ActionScript
        script = ActionScript(args.script)
        if not args.duration:
            args.duration = script.end  # 스크립트 길이만큼 실행
        print("# 동작 스크립트: " + ", ".join(f"{a:g}-{b:g}s {txt}" for a, b, txt, _ in script.steps), flush=True)

    recorder = None
    if args.exp:
        from exp_recorder import ExperimentRecorder
        recorder = ExperimentRecorder(
            args.exp,
            {**({"detector": "yunet_2023mar", "score": args.score, "nms": YUNET_NMS}
                if args.detector == "yunet" else
                {"detector": "haar_frontalface_default", "scale_factor": args.scale_factor,
                 "min_neighbors": args.min_neighbors, "min_size": list(MIN_SIZE)}),
             "size": [W, H], "clahe": args.clahe, "duration": args.duration, "show": args.show,
             "script": [list(st_) for st_ in script.steps] if script else None,
             "screenshot_times": [(a + b) / 2 for a, b, _, _ in script.steps] if script else None,
             "screenshot_at": min(10.0, args.duration / 2) if args.duration else 10.0},
            note=args.note, snap_interval=args.exp_interval, screenshot=args.show,
        )

    # timeout 등으로 SIGTERM을 받아도 카메라를 정상 종료하도록 KeyboardInterrupt로 변환
    signal.signal(signal.SIGTERM, lambda *_: (_ for _ in ()).throw(KeyboardInterrupt))

    picam2 = Picamera2()
    config = picam2.create_video_configuration(main={"size": (W, H), "format": "YUV420"})
    picam2.configure(config)
    picam2.start()

    center = (W // 2, H // 2)
    frames = 0
    t_start = time.time()
    t_prev = t_start
    t_snap = 0.0
    fps = 0.0
    need_vis = args.show or bool(args.snapshot) or recorder is not None or script is not None

    try:
        while True:
            yuv = picam2.capture_array("main")
            # Y 채널만 잘라서 흑백 영상으로 사용 (색 변환 없음)
            gray = yuv[:H, :W]

            # 검출 입력 (CLAHE 옵션 시 대비 보정, 화면 표시는 원본 사용)
            det_in = clahe.apply(gray) if clahe is not None else gray
            faces, info = detector.detect(det_in)

            # fps 계산 (지수 이동 평균으로 표시값 안정화)
            now = time.time()
            inst = 1.0 / max(now - t_prev, 1e-6)
            fps = inst if frames == 0 else 0.9 * fps + 0.1 * inst
            t_prev = now
            frames += 1

            if faces:
                # 면적이 가장 큰 얼굴 하나만 사용
                target = max(faces, key=lambda f: f[2] * f[3])
                x, y, w, h = target
                cx, cy = x + w // 2, y + h // 2
                dx, dy = cx - center[0], cy - center[1]
                line = f"center=({cx},{cy}) offset=({dx},{dy}) fps={fps:.1f} boxes={len(faces)}"
                if target in info:
                    line += f" score={info[target][0]:.3f}"
            else:
                target = None
                line = f"no face fps={fps:.1f}"
            print(line, flush=True)

            if need_vis:
                vis = draw_overlay(gray, faces, target, center, fps, info, detector.name)
                t_el = now - t_start
                # 실험 중 동작 타이밍을 맞추기 위해 오른쪽 위에 경과 시간 표시
                if recorder is not None or script is not None:
                    put_label(vis, f"t={t_el:4.1f}s", (W - 80, 18), (255, 255, 255))
                step = None
                if script is not None:
                    step, _ = script.current(t_el)
                    script.draw(vis, t_el)  # 화면 아래 동작 안내

                if recorder is not None:
                    recorder.log_line(f"t={t_el:.2f} step={step[3] if step else '-'} {line}")
                    score = info[target][0] if target in info else None
                    recorder.add(gray, vis, (cx, cy) if target else None, len(faces), fps,
                                 t=t_el, step=step, score=score)

                if args.snapshot and now - t_snap >= args.interval:
                    # 임시 파일에 쓴 뒤 교체해서 보는 쪽에서 깨진 이미지를 읽지 않게 함
                    root, ext = os.path.splitext(args.snapshot)
                    tmp = f"{root}.tmp{ext or '.jpg'}"
                    cv2.imwrite(tmp, vis)
                    os.replace(tmp, args.snapshot)
                    t_snap = now

                if args.show:
                    cv2.imshow("face_center", vis)
                    if cv2.waitKey(1) & 0xFF == ord("q"):
                        break

            if args.duration and now - t_start >= args.duration:
                break
    except KeyboardInterrupt:
        pass
    finally:
        picam2.stop()
        if args.show:
            cv2.destroyAllWindows()
        elapsed = time.time() - t_start
        if frames > 0 and elapsed > 0:
            print(f"# 종료: {frames} 프레임 / {elapsed:.1f}초, 평균 fps={frames / elapsed:.1f}", flush=True)
        if recorder is not None:
            recorder.finish(frames, elapsed)


if __name__ == "__main__":
    main()
