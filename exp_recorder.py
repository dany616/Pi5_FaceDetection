#!/usr/bin/env python3
# 실험 기록기: 실험별 폴더에 설정, 로그, 태깅된 스냅샷, 요약을 자동 저장한다 (랩미팅 발표 자료용).
#
# 폴더 구조:
#   experiments/EXP05_20261201-2030_clahe-minN3/
#     config.json             실행 설정
#     run.log                 프레임별 출력 로그
#     img/EXP05_t005s_face.jpg     시각화 프레임 (파일명에 실험ID, 경과 시간, 검출 여부 태그)
#     img/EXP05_t005s_face_raw.jpg 같은 시점의 원본 흑백 프레임
#     screen_EXP05_t015s.png  --show 실행 시 데스크톱 스크린샷 (grim)
#     summary.md              검출률, fps, 좌표 통계, 구간별 결과
# 실험이 끝나면 experiments/README.md 인덱스 표에 한 줄 추가된다.
import json
import os
import re
import shutil
import statistics as st
import subprocess
import time

import cv2

EXP_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "experiments")
INDEX_HEADER = (
    "# 실험 기록\n\n"
    "| ID | 일시 | 태그 | 설정 | 프레임 | 검출률 | 평균 fps | 중심 좌표 (중앙값) | 메모 |\n"
    "|---|---|---|---|---|---|---|---|---|\n"
)


def next_exp_id():
    """experiments/ 아래 기존 EXPnn 폴더를 보고 다음 번호를 정한다."""
    os.makedirs(EXP_ROOT, exist_ok=True)
    nums = [int(m[1]) for d in os.listdir(EXP_ROOT) if (m := re.match(r"EXP(\d+)_", d))]
    return f"EXP{max(nums, default=0) + 1:02d}"


class ExperimentRecorder:
    def __init__(self, tag, config, note="", snap_interval=5.0, screenshot=False):
        self.exp_id = next_exp_id()
        self.tag = re.sub(r"[^\w.-]+", "-", tag).strip("-") or "run"
        self.started = time.strftime("%Y-%m-%d %H:%M")
        self.dir = os.path.join(EXP_ROOT, f"{self.exp_id}_{time.strftime('%Y%m%d-%H%M')}_{self.tag}")
        self.img_dir = os.path.join(self.dir, "img")
        os.makedirs(self.img_dir)
        self.config = config
        self.note = note
        self.snap_interval = snap_interval
        self.screenshot = screenshot and shutil.which("grim") is not None
        # 스크린샷 시점 목록 (동작 스크립트가 있으면 각 동작의 중간 시점, 없으면 1장)
        self.shot_times = list(config.get("screenshot_times") or [config.get("screenshot_at", 10)])
        self.log = open(os.path.join(self.dir, "run.log"), "w")
        self.t0 = time.time()
        self.t_snap = -1e9
        # (경과 시간, cx, cy, 박스 수) 또는 (경과 시간, None, None, 0)
        self.records = []
        self.fps_list = []
        with open(os.path.join(self.dir, "config.json"), "w") as f:
            json.dump({"id": self.exp_id, "tag": self.tag, "started": self.started, "note": note, **config},
                      f, ensure_ascii=False, indent=2)
        print(f"# 실험 기록: {self.dir}", flush=True)

    def log_line(self, line):
        self.log.write(line + "\n")

    def add(self, gray, vis, target_center, n_boxes, fps, t=None, step=None, score=None):
        """프레임 결과를 기록하고, 간격마다 태깅된 스냅샷을 저장한다.
        t: 카메라 시작 기준 경과 시간 (동작 스크립트와 맞추기 위해 호출 측에서 넘김)
        step: 동작 스크립트의 현재 단계 (시작, 끝, 문구, 태그) 또는 None
        score: 선택된 얼굴의 신뢰도 (YuNet) 또는 None"""
        if t is None:
            t = time.time() - self.t0
        cx, cy = target_center if target_center else (None, None)
        self.records.append((t, cx, cy, n_boxes, step, score))
        if len(self.records) > 5:  # 시작 직후 워밍업 fps 제외
            self.fps_list.append(fps)

        if t - self.t_snap >= self.snap_interval:
            state = "face" if target_center else "noface"
            action = f"_{step[3]}" if step else ""
            base = f"{self.exp_id}_t{t:04.1f}s{action}_{state}"
            cv2.imwrite(os.path.join(self.img_dir, base + ".jpg"), vis)
            cv2.imwrite(os.path.join(self.img_dir, base + "_raw.jpg"), gray)
            self.t_snap = t

        # 화면 표시 중이면 정해진 시점에 데스크톱 스크린샷 (미리보기 창이 뜬 실제 화면)
        if self.screenshot and self.shot_times and t >= self.shot_times[0]:
            self.shot_times.pop(0)
            action = f"_{step[3]}" if step else ""
            path = os.path.join(self.dir, f"screen_{self.exp_id}_t{t:04.1f}s{action}.png")
            subprocess.Popen(["grim", path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def _step_table(self):
        """동작 스크립트 단계별 검출률. 신뢰도가 기록됐으면 임계값별 검출률도 계산한다."""
        steps = []
        for r in self.records:
            if r[4] is not None and r[4] not in steps:
                steps.append(r[4])
        if not steps:
            return []
        has_score = any(r[5] is not None for r in self.records)
        run_th = self.config.get("score")
        ths = [th for th in (0.9, 0.8, 0.7, 0.6, 0.5) if run_th is None or th >= run_th - 1e-9] if has_score else []
        head = "| 구간 | 동작 | 검출 | 평균 위치 |" + "".join(f" score≥{th} |" for th in ths)
        lines = ["", "## 동작별", "", head, "|---" * (4 + len(ths)) + "|"]

        def row(name, act, seg):
            sh = [r for r in seg if r[1] is not None]
            pos = f"({st.mean(r[1] for r in sh):.0f},{st.mean(r[2] for r in sh):.0f})" if sh else "-"
            cells = "".join(
                f" {sum(r[5] is not None and r[5] >= th for r in seg)}/{len(seg)}"
                f" ({100 * sum(r[5] is not None and r[5] >= th for r in seg) / len(seg):.0f}%) |" for th in ths)
            return f"| {name} | {act} | {len(sh)}/{len(seg)} ({100 * len(sh) / len(seg):.0f}%) | {pos} |{cells}"

        for stp in steps:
            seg = [r for r in self.records if r[4] == stp]
            lines.append(row(f"{stp[0]:g}~{stp[1]:g}초", stp[2], seg))
        # 같은 태그끼리 합계 (예: front 3구간)
        tags = []
        for stp in steps:
            if stp[3] not in tags:
                tags.append(stp[3])
        lines += ["", "### 동작 태그별 합계", "", head.replace("| 구간 |", "| 태그 |"), "|---" * (4 + len(ths)) + "|"]
        for tg in tags:
            seg = [r for r in self.records if r[4] is not None and r[4][3] == tg]
            lines.append(row(tg, next(s[2] for s in steps if s[3] == tg), seg))
        if has_score:
            sc = [r[5] for r in self.records if r[5] is not None]
            lines += ["", f"- 신뢰도: 최소 {min(sc):.3f}, 중앙값 {st.median(sc):.3f}, 최대 {max(sc):.3f}",
                      "- score≥x 열: 같은 영상에서 임계값을 x로 했을 때의 검출 수 (기록된 가장 큰 얼굴의 점수 기준 사후 계산)"]
        return lines

    def finish(self, frames, elapsed):
        self.log.close()
        n = len(self.records)
        hits = [r for r in self.records if r[1] is not None]
        rate = 100 * len(hits) / n if n else 0
        avg_fps = frames / elapsed if elapsed > 0 else 0
        lines = [
            f"# {self.exp_id} {self.tag}",
            "",
            f"- 일시: {self.started}",
            f"- 메모: {self.note or '-'}",
            f"- 설정: `{json.dumps(self.config, ensure_ascii=False)}`",
            f"- 프레임: {n} / {elapsed:.1f}초, 평균 fps {avg_fps:.1f}",
            f"- 검출률: {len(hits)}/{n} ({rate:.0f}%)",
            f"- 박스 2개 이상 (오검출 가능): {sum(r[3] > 1 for r in hits)}프레임",
        ]
        center = "-"
        if hits:
            cx = [r[1] for r in hits]
            cy = [r[2] for r in hits]
            center = f"({st.median(cx):.0f},{st.median(cy):.0f})"
            lines += [
                f"- cx: 중앙값 {st.median(cx):.0f}, 표준편차 {st.pstdev(cx):.1f}, 범위 {min(cx)}~{max(cx)}",
                f"- cy: 중앙값 {st.median(cy):.0f}, 표준편차 {st.pstdev(cy):.1f}, 범위 {min(cy)}~{max(cy)}",
            ]
        # 5초 구간별 결과
        lines += ["", "## 5초 구간별", "", "| 구간 | 검출 | 평균 위치 |", "|---|---|---|"]
        seg_len = 5.0
        # 마지막 1초 미만 자투리 구간은 표에서 제외
        for i in range(max(1, int((elapsed + 0.999) // seg_len))):
            seg = [r for r in self.records if i * seg_len <= r[0] < (i + 1) * seg_len]
            if not seg:
                continue
            sh = [r for r in seg if r[1] is not None]
            pos = f"({st.mean(r[1] for r in sh):.0f},{st.mean(r[2] for r in sh):.0f})" if sh else "-"
            lines.append(f"| {i * 5}~{i * 5 + 5}초 | {len(sh)}/{len(seg)} | {pos} |")
        lines += self._step_table()
        imgs = sorted(f for f in os.listdir(self.img_dir) if not f.endswith("_raw.jpg"))
        lines += ["", "## 스냅샷", ""] + [f"![{f}](img/{f})" for f in imgs]
        with open(os.path.join(self.dir, "summary.md"), "w") as f:
            f.write("\n".join(lines) + "\n")

        # 인덱스에 한 줄 추가
        index = os.path.join(EXP_ROOT, "README.md")
        if not os.path.exists(index):
            with open(index, "w") as f:
                f.write(INDEX_HEADER)
        cfg = self.config
        if str(cfg.get("detector", "")).startswith("yunet"):
            setting = f"yunet score={cfg.get('score')} clahe={cfg.get('clahe')}"
        else:
            setting = (f"clahe={cfg.get('clahe')} sf={cfg.get('scale_factor')} "
                       f"minN={cfg.get('min_neighbors')}")
        rel = os.path.basename(self.dir)
        with open(index, "a") as f:
            f.write(f"| [{self.exp_id}]({rel}/summary.md) | {self.started} | {self.tag} | {setting} | {n} | "
                    f"{rate:.0f}% | {avg_fps:.1f} | {center} | {self.note or '-'} |\n")
        print(f"# 실험 요약: {os.path.join(self.dir, 'summary.md')}", flush=True)
