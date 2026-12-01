# CLAUDE.md

## 프로젝트 개요
Raspberry Pi 5 + Arducam OV9281 카메라로 얼굴을 실시간 검출하고,
가장 큰 얼굴 하나의 중심 좌표 (cx, cy)와 화면 중앙 기준 오프셋 (dx, dy)을 출력한다.

## 하드웨어 / 환경
- Raspberry Pi 5, Raspberry Pi OS 64-bit (Bookworm)
- 카메라: Arducam OV9281 (1MP 1280x800, 모노, 글로벌 셔터)
- 카메라 설정: `/boot/firmware/config.txt`에 `camera_auto_detect=0`, `dtoverlay=ov9281,cam0` (CAM1 포트면 cam1)
- 대부분 SSH로 접속하는 헤드리스 환경

## 기술 스택
- Python 3 (시스템 Python)
- Picamera2 (OS 기본 포함)
- OpenCV: apt의 `python3-opencv`, `opencv-data`
- 얼굴 검출 (기본): YuNet `cv2.FaceDetectorYN`, 모델 `models/face_detection_yunet_2023mar.onnx` (OpenCV Zoo)
- 얼굴 검출 (비교용): Haar Cascade `/usr/share/opencv4/haarcascades/haarcascade_frontalface_default.xml` (`--detector haar`)

## 주요 명령어
```bash
rpicam-hello --list-cameras     # 카메라 인식 확인
rpicam-still -o test.jpg        # 촬영 테스트
python3 face_center.py          # 메인 실행 (YuNet, score 0.5)
python3 face_center.py --show   # 모니터 미리보기 (q로 종료)
```

## 핵심 설계
- 캡처 해상도 640x400 (센서 비율 16:10 유지), 포맷 `YUV420`
- 흑백 영상은 `yuv[:H, :W]`로 Y 채널만 잘라서 사용 (색 변환 없음)
- 검출기 기본값: YuNet, 신뢰도 기준 `score=0.5`, NMS 0.3. 흑백은 GRAY2BGR로 3채널 복제해 입력 (색 정보 없음)
  - 0.5 근거: 흑백 입력에서는 점수가 낮게 나옴. 실제 얼굴 최저 0.624 (EXP10 고개 숙임), 빈 화면 오검출 최고 0.38 (EXP11). OpenCV 기본값 0.9로는 고개 돌림·숙임 검출률 12~39%
- Haar 파라미터 (`--detector haar`): scaleFactor=1.1, minNeighbors=5, minSize=(50, 50). 이 카메라 환경에서는 정면 검출률이 낮고(EXP02 2%), CLAHE+minN=3도 63%에 옷 무늬 오검출 9% (EXP06)
- 여러 얼굴이 잡히면 면적(w*h)이 가장 큰 얼굴 하나만 사용
- 출력 형식: `center=(cx,cy) offset=(dx,dy) fps=N.N boxes=N score=0.xxx` (score는 YuNet일 때만), 미검출 시 `no face fps=N.N`
- 좌표계: 왼쪽 위가 (0,0), dx>0은 오른쪽, dy>0은 아래쪽
- `SHOW` 플래그 또는 `--show`로 화면 표시 on/off (헤드리스에서는 False)

## 규칙
- 패키지는 apt로 설치한다. pip로 opencv를 설치하지 말 것 (Picamera2와 충돌)
- 가상환경이 필요하면 `python3 -m venv --system-site-packages venv`로 만든다
- `config.txt` 수정, `sudo` 명령, 재부팅은 실행 전에 반드시 사용자에게 확인받는다
- 헤드리스 환경을 기본으로 가정하고 `cv2.imshow`에 의존하는 테스트를 하지 않는다
- 카메라는 모노 센서다. 컬러 전제 코드(BGR 변환, 피부색 필터 등)를 쓰지 않는다
- 코드 주석과 설명은 한국어로 작성한다

## 테스트 방법
- 변경 후 `SHOW=False`로 10초 정도 실행해 에러 여부와 fps를 확인한다
- 카메라 오류 시 `rpicam-hello --list-cameras` 결과부터 확인한다
- 실험(파라미터·모델 비교 등)은 `--exp 태그 --note "메모"`로 실행해 `experiments/EXPnn_날짜_태그/`에 기록한다 (랩미팅 발표용: 태깅된 스냅샷, 스크린샷, summary.md, `experiments/README.md` 인덱스)

## 완료된 확장
- YuNet으로 검출 모델 교체 (2026-12-01, 비교 실험 EXP06~EXP11, `experiments/README.md` 참고)

## 확장 계획 (요청 시 진행)
- 좌표 이동 평균으로 떨림 보정
- offset 기반 팬·틸트 서보 추적
- UART / UDP / MQTT로 좌표 전송
- systemd 서비스로 부팅 시 자동 실행
