# EXP01 haar-default_low-angle

- 일시: 2026-12-01 19:38 (소급 기록, 이미지 없음: 재부팅으로 임시 폴더 삭제)
- 설정: Haar frontalface_default, 전처리 없음, scaleFactor=1.1, minNeighbors=5, minSize=50, 640x400
- 상황: 카메라가 아래에서 올려다보는 각도, 얼굴이 왼쪽으로 돌아감, 천장 조명 역광
- 결과: 289프레임 / 10.0초, 평균 fps 28.8, **검출 0/289 (0%)**
- 추가 확인: 같은 프레임 30장으로 모델 2종(default, alt2) × 전처리 3종(없음, equalizeHist, CLAHE) × minNeighbors(5, 3) 모두 0/30
- 결론: 파이프라인과 fps는 정상이지만 Haar 정면 모델이 비정면, 올려다보는 각도에서 검출 실패 → 카메라 각도 조정
