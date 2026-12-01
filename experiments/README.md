# 실험 기록

각 실험 폴더: `config.json`(설정), `run.log`(프레임별 로그), `img/`(태깅된 스냅샷: `EXPnn_t경과초s_face|noface.jpg`, `_raw`는 원본), `screen_*.png`(미리보기 화면 스크린샷), `summary.md`(요약).
새 실험: `python3 face_center.py --exp 태그 --note "메모" [옵션] --duration 30` → 자동으로 폴더 생성, 이 표에 한 줄 추가.
EXP01~03은 재부팅으로 이미지가 사라져 수치만 소급 기록.
이미지(jpg/png: 스냅샷, 원본 프레임, 스크린샷)는 공개 저장소에 올리지 않고 Pi에만 보관 (.gitignore). summary.md의 이미지 링크는 Pi에서만 열림.
기능 변경 기록과 화면: [changelog/README.md](changelog/README.md)
랩미팅 자료 (2026-12-02, 웹 슬라이드 16장): https://claude.ai/artifact/V4BQN34JwPTC7JrhNoi2SB · 원본 파일과 사용 이미지: `labmeeting_20261202/`
Notion 정리 (EXP01–EXP11, 이미지 9장 포함): https://app.notion.com/p/429e4928c8a480f8b548e97ed7917147
동작 안내: `--script pose`(정면/숙임/정면/왼쪽/오른쪽/정면 5초씩) 또는 `--script "0-5:정면:front,5-10:숙이기:down"`. 모니터 하단에 현재 동작 표시, summary.md에 동작별 검출률(YuNet은 임계값별 검출률 포함) 기록.

## 핵심 비교 (정면 착석 30초)

| 검출기 | 실험 | 실제 얼굴 검출률 | 오검출 | cy 흔들림 | fps |
|---|---|---|---|---|---|
| Haar 기본값 | EXP02 | 2% | - | - | 29.2 |
| Haar + CLAHE + minN=3 | EXP06 | 63% | 9% | 46.1px | 27.4 |
| **YuNet (score 0.9)** | EXP08 | **99%** | **0%** | **3.1px** | 24.9 |

발표용 비교 이미지: `EXP07_.../img/EXP07_t020s_haar-vs-yunet.jpg` (같은 프레임에서 Haar는 후드티, YuNet은 얼굴)

| ID | 일시 | 태그 | 설정 | 프레임 | 검출률 | 평균 fps | 중심 좌표 (중앙값) | 메모 |
|---|---|---|---|---|---|---|---|---|
| [EXP01](EXP01_20261201-1938_haar-default_low-angle/summary.md) | 2026-12-01 19:38 | haar-default_low-angle | clahe=False sf=1.1 minN=5 | 289 | 0% | 28.8 | - | 올려다보는 각도, 역광 |
| [EXP02](EXP02_20261201-1945_haar-default_frontal/summary.md) | 2026-12-01 19:4x경 | haar-default_frontal | clahe=False sf=1.1 minN=5 | 293 | 2% | 29.2 | (305,207) | 각도 조정 후 정면 |
| [EXP03](EXP03_20261201-1950_param-sweep/summary.md) | 2026-12-01 19:5x경 | param-sweep | 18개 조합 비교 | 60×18 | 최고 100% | - | (322,184) | 오프라인 비교, CLAHE+sf1.1+minN3 선정 |
| [EXP04](EXP04_20261201-2024_clahe-minN3_preview/summary.md) | 2026-12-01 20:24 | clahe-minN3_preview | clahe=True sf=1.1 minN=3 | 839 | 70% | 27.9 | (306,162) | 미리보기 30초, 정면 구간 95% |
| [EXP05](EXP05_20261201-2027_clahe-minN3_recorder-test/summary.md) | 2026-12-01 20:27 | clahe-minN3_recorder-test | clahe=True sf=1.1 minN=3 | 411 | 7% | 27.4 | (167,172) | 기록기 동작 확인 (실행 중 고개 숙임 → 미검출) |
| [EXP06](EXP06_20261201-2031_clahe-minN3/summary.md) | 2026-12-01 20:31 | clahe-minN3 | clahe=True sf=1.1 minN=3 | 823 | 72% | 27.4 | (312,167) | 1번 후보 정식 실험, 정면 착석. 실제 얼굴 63%, 후드티 패턴 오검출 9% |
| [EXP07](EXP07_20261201-2033_haar-vs-yunet_offline/summary.md) | 2026-12-01 20:33 | haar-vs-yunet_offline | Haar(clahe sf1.1 minN3) vs yunet score=0.9 | 6 | Haar 4/6, YuNet 6/6 | - | YuNet (310,171) | EXP06 원본 프레임 오프라인 비교, 나란히 비교 이미지 |
| [EXP08](EXP08_20261201-2034_yunet-s0.9/summary.md) | 2026-12-01 20:34 | yunet-s0.9 | yunet score=0.9 clahe=False | 747 | 99% | 24.9 | (324,174) | YuNet 정식 실험, EXP06과 같은 조건. 오검출 0, cy 흔들림 3px, 신뢰도 0.90~0.93 |
| [EXP09](EXP09_20261201-2036_yunet-s0.7/summary.md) | 2026-12-01 20:36 | yunet-s0.7 | yunet score=0.7 clahe=False | 744 | 100% | 24.8 | (324,173) | score 0.7 정면 고정. 100%, 오검출 0. 점수 전부 0.91 이상이라 0.7 효과는 미확인 |
| [EXP10](EXP10_20261201-2040_yunet-pose/summary.md) | 2026-12-01 20:40 | yunet-pose | yunet score=0.5 clahe=False | 668 | 100% | 22.2 | (358,167) | 자세 변화 30초. 100%, 점수 최소 0.62. 0.9였다면 숙임 24% 오른쪽 12% |
| [EXP11](EXP11_20261201-2043_yunet-empty/summary.md) | 2026-12-01 20:43 | yunet-empty | yunet score=0.3 clahe=False | 804 | 1% | 23.0 | (168,221) | 빈 화면 30초. 0.5 이상 오검출 0, 저점수(0.30~0.38) 5프레임 |
