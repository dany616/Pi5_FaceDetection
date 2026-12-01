# EXP05 clahe-minN3_recorder-test

- 일시: 2026-12-01 20:27
- 메모: 기록기 동작 확인, 정면
- 설정: `{"detector": "haar_frontalface_default", "size": [640, 400], "clahe": true, "scale_factor": 1.1, "min_neighbors": 3, "min_size": [50, 50], "duration": 15.0, "show": true, "screenshot_at": 7.5}`
- 프레임: 411 / 15.0초, 평균 fps 27.4
- 검출률: 30/411 (7%)
- 박스 2개 이상 (오검출 가능): 3프레임
- cx: 중앙값 167, 표준편차 42.7, 범위 72~232
- cy: 중앙값 172, 표준편차 35.0, 범위 157~277

## 5초 구간별

| 구간 | 검출 | 평균 위치 |
|---|---|---|
| 0~5초 | 28/125 | (152,188) |
| 5~10초 | 1/141 | (186,213) |
| 10~15초 | 0/143 | - |

## 스냅샷

![EXP05_t000s_face.jpg](img/EXP05_t000s_face.jpg)
![EXP05_t005s_noface.jpg](img/EXP05_t005s_noface.jpg)
![EXP05_t010s_noface.jpg](img/EXP05_t010s_noface.jpg)

## 메모 (사후 확인)

- 기록기(`--exp`) 동작 확인용 실행. 폴더, 로그, 태깅 스냅샷, 데스크톱 스크린샷(`screen_EXP05_t007s.png`), 요약, 인덱스 모두 정상 생성
- 검출률이 낮은 이유: 실행 중 고개를 숙여 화면을 보고 있었음(스냅샷 t005s, t010s). 처음 0~5초는 화면 왼쪽에서 정면 → 28/125 검출
- 시사점: 고개 숙임(pitch)에서도 Haar는 실패 → 운전자 시나리오에서 YuNet 비교 근거
