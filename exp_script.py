#!/usr/bin/env python3
# 실험 동작 스크립트: 시간대별로 해야 할 행동을 모니터에 안내하고, 현재 동작 태그를 기록에 넘긴다.
#
# 사용:
#   --script pose                                    # 프리셋 (아래 PRESETS)
#   --script "0-5:정면:front,5-10:고개 숙이기:down"   # 직접 지정 (시작-끝:표시문구:파일태그)
import os
import re

import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT_PATHS = [
    "/usr/share/fonts/truetype/nanum/NanumSquareB.ttf",
    "/usr/share/fonts/truetype/nanum/NanumBarunGothicBold.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
]

# (시작초, 끝초, 화면 표시 문구, 파일/로그용 태그)
PRESETS = {
    "pose": [
        (0, 5, "정면을 보세요", "front"),
        (5, 10, "고개를 숙이세요 (화면 보듯이)", "down"),
        (10, 15, "정면을 보세요", "front"),
        (15, 20, "왼쪽으로 고개를 돌리세요", "left"),
        (20, 25, "오른쪽으로 고개를 돌리세요", "right"),
        (25, 30, "정면을 보세요", "front"),
    ],
}


def parse_script(spec):
    """프리셋 이름 또는 '시작-끝:문구[:태그],...' 문자열을 구간 목록으로 변환한다."""
    if spec in PRESETS:
        return PRESETS[spec]
    steps = []
    for i, part in enumerate(p.strip() for p in spec.split(",") if p.strip()):
        m = re.match(r"^([\d.]+)-([\d.]+):([^:]+)(?::([\w-]+))?$", part)
        if not m:
            raise ValueError(f"스크립트 형식 오류: '{part}' (예: 0-5:정면:front)")
        steps.append((float(m[1]), float(m[2]), m[3], m[4] or f"step{i + 1}"))
    if not steps:
        raise ValueError("스크립트가 비어 있음")
    return steps


class ActionScript:
    def __init__(self, spec):
        self.steps = parse_script(spec)
        self.end = max(s[1] for s in self.steps)
        path = next((p for p in FONT_PATHS if os.path.exists(p)), None)
        if path is None:
            raise RuntimeError("한글 폰트를 찾을 수 없음 (fonts-nanum 필요)")
        self.font_big = ImageFont.truetype(path, 30)
        self.font_small = ImageFont.truetype(path, 18)

    def current(self, t):
        """경과 시간 t의 (현재 단계, 다음 단계). 범위 밖이면 None."""
        for i, s in enumerate(self.steps):
            if s[0] <= t < s[1]:
                return s, (self.steps[i + 1] if i + 1 < len(self.steps) else None)
        return None, None

    def tag(self, t):
        cur, _ = self.current(t)
        return cur[3] if cur else "-"

    def draw(self, vis, t):
        """화면 아래쪽에 현재 행동(큰 글씨), 남은 시간, 다음 행동을 그린다."""
        cur, nxt = self.current(t)
        h, w = vis.shape[:2]
        band_h = 78
        # 속도를 위해 아래쪽 띠 영역만 PIL로 변환해서 그린다 (전체 프레임 변환 대비 수 배 빠름)
        band = (vis[h - band_h:h] * 0.35).astype(np.uint8)  # 반투명 검은 띠
        img = Image.fromarray(band[:, :, ::-1])  # BGR → RGB (PIL)
        d = ImageDraw.Draw(img)
        if cur is None:
            d.text((14, 22), "실험 종료", font=self.font_big, fill=(255, 255, 255))
        else:
            remain = cur[1] - t
            # 바뀌기 1초 전에는 노란색으로 경고
            color = (255, 220, 0) if remain < 1.0 else (255, 255, 255)
            d.text((14, 8), cur[2], font=self.font_big, fill=color)
            d.text((14, band_h - 28), f"남은 {remain:3.1f}초", font=self.font_small, fill=color)
            if nxt is not None:
                nt = f"다음: {nxt[2]}"
                tw = d.textlength(nt, font=self.font_small)
                d.text((w - tw - 14, band_h - 28), nt, font=self.font_small, fill=(180, 180, 180))
            # 진행 막대
            frac = min(1.0, (t - cur[0]) / max(cur[1] - cur[0], 1e-6))
            d.rectangle([0, 0, int(w * frac), 3], fill=color)
        vis[h - band_h:h] = np.asarray(img)[:, :, ::-1]
        return vis
