# EXP07 haar-vs-yunet_offline

- 일시: 2026-12-01 20:33
- 방법: EXP06에서 저장한 원본 프레임 6장에 Haar(CLAHE, sf=1.1, minN=3)와 YuNet(score=0.9, 전처리 없음)을 같은 프레임으로 비교
- 이미지: 왼쪽 Haar, 오른쪽 YuNet (보라 점은 YuNet 랜드마크, 좌표 옆 숫자는 신뢰도)

| 프레임 | Haar 박스 수 | Haar 중심 | YuNet 박스 수 | YuNet 중심 | YuNet 신뢰도 |
|---|---|---|---|---|---|
| t000s | 1 | (312,163) | 1 | (310,168) | 0.92 |
| t005s | 1 | (314,168) | 1 | (312,171) | 0.92 |
| t010s | 1 | (317,168) | 1 | (311,172) | 0.92 |
| t015s | 1 | (310,164) | 1 | (309,171) | 0.92 |
| t020s | 1 | (246,287) | 1 | (309,171) | 0.92 |
| t025s | 1 | (171,353) | 1 | (309,175) | 0.91 |

## 이미지

![EXP07_t000s_haar-vs-yunet.jpg](img/EXP07_t000s_haar-vs-yunet.jpg)
![EXP07_t005s_haar-vs-yunet.jpg](img/EXP07_t005s_haar-vs-yunet.jpg)
![EXP07_t010s_haar-vs-yunet.jpg](img/EXP07_t010s_haar-vs-yunet.jpg)
![EXP07_t015s_haar-vs-yunet.jpg](img/EXP07_t015s_haar-vs-yunet.jpg)
![EXP07_t020s_haar-vs-yunet.jpg](img/EXP07_t020s_haar-vs-yunet.jpg)
![EXP07_t025s_haar-vs-yunet.jpg](img/EXP07_t025s_haar-vs-yunet.jpg)
