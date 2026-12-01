# Pi5_FaceDetection

Raspberry Pi 5와 Arducam OV9281 모노 카메라로 얼굴을 실시간 검출하고, 가장 큰 얼굴 하나의 **중심 좌표 (cx, cy)** 와 **화면 중앙 기준 오프셋 (dx, dy)** 을 출력합니다. 운전자 얼굴 추적(팬·틸트 서보 등)의 입력으로 쓰는 것이 목표입니다.

```
center=(324,174) offset=(4,-26) fps=27.6 boxes=1 score=0.930
```

- 좌표계: 왼쪽 위가 (0,0), dx가 양수면 오른쪽, dy가 양수면 아래쪽, 화면 중앙은 (320,200)
- 얼굴이 여러 개 잡히면 면적(w×h)이 가장 큰 얼굴 하나만 사용

## 하드웨어와 환경

| 항목 | 내용 |
|---|---|
| 보드 | Raspberry Pi 5, Raspberry Pi OS 64-bit (Bookworm) |
| 카메라 | Arducam OV9281 (1MP 1280×800, 모노, 글로벌 셔터) |
| 캡처 | 640×400 `YUV420`, Y 채널만 잘라 흑백으로 사용 (색 변환 없음) |
| 라이브러리 | Picamera2 (OS 기본), OpenCV 4.10 (`python3-opencv`, `opencv-data`, apt 설치) |
| 검출기 | YuNet (기본, `models/face_detection_yunet_2023mar.onnx`) 또는 Haar Cascade |

## 설치

1. OpenCV 설치. pip로 설치하면 Picamera2와 충돌하므로 apt를 사용합니다.
   ```bash
   sudo apt install -y python3-opencv opencv-data
   ```
2. `/boot/firmware/config.txt`에 카메라 설정을 넣고 재부팅합니다. CAM1 포트에 연결했다면 `cam1`로 바꿉니다.
   ```
   camera_auto_detect=0
   dtoverlay=ov9281,cam0,arducam
   ```
   `setup_env.sh`가 1, 2번을 대신하고, `add_cam1.sh`는 cam1 줄을 추가합니다 (둘 다 sudo 필요).
3. 카메라 인식 확인
   ```bash
   rpicam-hello --list-cameras   # ov9281 이 보이면 정상
   bash check_camera.sh          # 포트별 상세 점검, logs/camera_check.log에 기록
   ```

가상환경이 필요하면 `python3 -m venv --system-site-packages venv`로 만들어야 시스템의 Picamera2와 OpenCV를 쓸 수 있습니다.

## 사용법

```bash
python3 face_center.py                  # 좌표만 출력 (헤드리스 기본)
python3 face_center.py --show           # 모니터에 시각화 창 표시 (q로 종료)
python3 face_center.py --snapshot s.jpg # SSH용: 시각화 프레임을 1초마다 파일로 저장
python3 face_center.py --duration 10    # 10초 후 자동 종료
python3 face_center.py --detector haar  # 이전 Haar Cascade 검출기 사용
```

| 옵션 | 설명 | 기본값 |
|---|---|---|
| `--detector {yunet,haar}` | 검출기 선택 | `yunet` |
| `--score` | YuNet 신뢰도 기준 | `0.5` |
| `--clahe` | 검출 전 CLAHE 대비 보정 | 끔 |
| `--scale-factor`, `--min-neighbors` | Haar 파라미터 | `1.1`, `5` |
| `--show` | 화면 표시 | 끔 |
| `--snapshot PATH`, `--interval` | 시각화 프레임 주기 저장 | 끔, 1초 |
| `--duration` | N초 후 종료 (0이면 무한) | `0` |
| `--exp TAG`, `--note`, `--exp-interval` | 실험 기록 (아래 참고) | 끔, -, 5초 |
| `--script SPEC` | 모니터에 시간대별 동작 안내 (`pose` 프리셋 등) | 끔 |

화면 시각화에는 얼굴 박스(초록), 중심점과 좌표(빨강), YuNet 랜드마크 5점(보라), 화면 중앙 십자(하늘색), 중앙에서 얼굴까지의 오프셋 화살표(노랑), 상단 상태줄이 표시됩니다.

## 실험 기록

```bash
python3 face_center.py --exp yunet-pose --note "자세 변화" --show --script pose
```

`experiments/EXPnn_날짜_태그/`에 설정(`config.json`), 프레임별 로그(`run.log`), 태깅된 스냅샷, 동작별 스크린샷, 요약(`summary.md`)이 저장되고 `experiments/README.md` 목록에 한 줄이 추가됩니다. `--script pose`는 정면 → 고개 숙임 → 정면 → 왼쪽 → 오른쪽 → 정면을 5초씩 안내하고, 요약에 동작별·신뢰도 기준별 검출률 표를 만듭니다.

이미지(스냅샷, 원본 프레임, 스크린샷)는 얼굴 사진이 포함되어 이 저장소에는 올리지 않았습니다 (`.gitignore`).

## 실험 결과 요약

실내 조명, 피험자 1명 기준 (EXP01–EXP11, 자세한 내용은 [experiments/README.md](experiments/README.md))

| 검출기 | 실험 | 실제 얼굴 검출률 (정면 30초) | 오검출 | 비고 |
|---|---|---|---|---|
| Haar 기본값 | EXP02 | 2% | - | 정면에서도 거의 못 잡음 |
| Haar + CLAHE + minN 3 | EXP06 | 63% | 9% (옷 무늬) | 파라미터 탐색(EXP03)으로 선정 |
| **YuNet** (기준 0.9) | EXP08 | **99%** | **0%** | 신뢰도가 0.90–0.93에 몰림 |

- 흑백 입력에서는 YuNet 신뢰도가 낮게 나와, 기본값 0.9로는 고개를 돌리거나 숙이면 검출률이 12–39%로 떨어짐 (EXP10)
- 빈 화면 오검출 최고 점수 0.38 (EXP11), 실제 얼굴 최저 점수 0.624 (EXP10 고개 숙임) → 사이 값인 **0.5**를 기본 기준으로 채택
- 기본값으로 화면 표시 없이 10초 실행: 평균 27.6 fps, 검출 100% ([변경 기록](experiments/changelog/README.md))

## 파일 구조

```
face_center.py      검출, 좌표 출력, 시각화 (메인)
exp_recorder.py     실험 기록기 (--exp)
exp_script.py       동작 안내 스크립트 (--script)
models/             YuNet 모델 (OpenCV Zoo, face_detection_yunet_2023mar)
check_camera.sh     카메라 포트별 점검
setup_env.sh        OpenCV 설치 + config.txt 카메라 설정 (sudo)
add_cam1.sh         config.txt에 cam1 오버레이 추가 (sudo)
experiments/        실험별 요약과 로그, 변경 기록(changelog), 랩미팅 발표자료 원본
CLAUDE.md           프로젝트 설계와 작업 규칙
```

## 다음 단계

- 좌표 이동 평균으로 떨림 보정
- offset 기반 팬·틸트 서보 추적
- UART / UDP / MQTT로 좌표 전송
- systemd 서비스로 부팅 시 자동 실행
