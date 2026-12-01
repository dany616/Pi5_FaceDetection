# 기능 변경 기록

## 2026-12-01 기본 검출기를 YuNet(신뢰도 기준 0.5)으로 변경

- `face_center.py` 기본값: `--detector haar` → `yunet`, `--score` 0.9 → 0.5. Haar는 `--detector haar`로 계속 사용 가능
- 근거 실험

| 실험 | 내용 | 결과 |
|---|---|---|
| EXP06 | Haar+CLAHE+minN3, 정면 | 실제 얼굴 63%, 옷 무늬 오검출 9% |
| EXP08 | YuNet 0.9, 정면 | 99%, 오검출 0 |
| EXP10 | YuNet, 자세 변화 | 0.9면 숙임 24%·오른쪽 12%, 0.6 이하면 전 동작 100% (최저 0.624) |
| EXP11 | YuNet, 빈 화면 | 0.5 이상 오검출 0 (최고 0.38) |

- 화면 예시 (이전 실험에서 촬영): `../EXP10_20261201-2040_yunet-pose/screen_EXP10_t07.5s_down.png` (고개 숙임, 신뢰도 0.65로 검출), `../EXP07_20261201-2033_haar-vs-yunet_offline/img/EXP07_t020s_haar-vs-yunet.jpg`
- 변경 후 실행 테스트 (2026-12-02, `python3 face_center.py --duration 10`, 옵션 없음, 화면 표시 없음): 에러 없이 정상 종료, 설정줄 `detector=yunet score=0.5` 확인, 276프레임 / 10.0초, 평균 27.6 fps, 검출 276/276 (100%), 박스 2개 이상 0, 신뢰도 0.929–0.941. 로그: `20261202_default-yunet-s0.5_10s.log`
- 참고: 화면 표시 없이 돌리면 27.6 fps로, 미리보기를 띄운 EXP08(24.9 fps)보다 빠름. 발표자료의 "YuNet이 약 9% 느림"은 미리보기를 켠 상태끼리 비교한 값

## 2026-12-01 동작 안내 스크립트 (`--script`)

- 실험 중 모니터 아래쪽에 시간대별로 해야 할 동작을 한글로 표시 (현재 동작, 남은 시간, 다음 동작, 진행 막대, 전환 1초 전 노란색 경고)
- 오른쪽 위에 경과 시간 `t=..s` 표시
- 기록: 프레임 로그에 동작 태그, 스냅샷 파일명에 동작 태그(`EXP10_t07.9s_down_face.jpg`), summary.md에 동작별/임계값별 검출률 표, 동작마다 데스크톱 스크린샷 1장
- 프리셋 `pose`: 정면 → 고개 숙임 → 정면 → 왼쪽 → 오른쪽 → 정면 (각 5초)
- 성능: 처음에는 프레임 전체를 PIL로 변환해 11.7ms/프레임 → 아래 띠 영역만 변환하도록 바꿔 3.6ms/프레임
- 실사용: [EXP10](../EXP10_20261201-2040_yunet-pose/summary.md)

| 화면 | 파일 |
|---|---|
| 정면 단계 | ![](20261201_action-script_t02.0s_front.jpg) |
| 고개 숙임 단계 | ![](20261201_action-script_t07.0s_down.jpg) |
| 전환 1초 전 (노란색 경고) | ![](20261201_action-script_t09.5s_down-warn.jpg) |
| 왼쪽 단계 | ![](20261201_action-script_t17.0s_left.jpg) |
| 실제 모니터 화면 | `../EXP10_20261201-2040_yunet-pose/screen_EXP10_t07.5s_down.png` |

## 2026-12-01 YuNet 검출기 (`--detector yunet`, `--score`)

- OpenCV Zoo `face_detection_yunet_2023mar.onnx` (models/), 흑백 프레임을 3채널로 복제해 입력
- 화면에 랜드마크 5점(보라)과 신뢰도 표시, 상단 상태줄에 `[YUNET]` 표시
- 비교 이미지: `../EXP07_20261201-2033_haar-vs-yunet_offline/img/`

## 2026-12-01 실험 기록기 (`--exp`, `--note`)

- experiments/EXPnn_날짜_태그/ 에 config.json, run.log, 태깅 스냅샷, 스크린샷, summary.md 저장, README.md 인덱스 자동 추가

## 2026-12-01 시각화 (`--show`, `--snapshot`)

- 얼굴 박스, 중심점과 좌표, 화면 중앙 십자선, 오프셋 화살표, 상태줄
