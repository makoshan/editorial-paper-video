#!/usr/bin/env python3
"""暖纸本学术纪录片视频并行渲染、增量跳过、实拍透明 HUD 叠加与双响度封装模板。"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"
SHOTS_DIR = BUILD / "shots"
MANIM_SCRIPTS = Path(os.environ.get("MANIM_EXPLAINER_SCRIPTS", str(Path.home() / ".agents/skills/manim-explainer/scripts")))

# 按项目修改：slug、音色名、实拍源字典与分幕表
PROJECT_SLUG = "paper-slug"
VOICE_ENGINE = os.environ.get("VOICE_ENGINE", "qwen_local")
VOICE_NAME = os.environ.get("VOICE_NAME", "custom_speaker")
FOOTAGE_SOURCES: dict[str, Path] = {
    # "demo": ROOT / "source" / "footage" / "demo.mp4",
}

# (Scene类, 章节名, 是否透明HUD叠实拍, 实拍切片[(src_key, start_s, dur_s)])
SHOTS: list[tuple[str, str, bool, list[tuple[str, float, float]]]] = [
    # ("S01_Hook", "01 · 开场钩子", False, []),
]


def ffprobe_dur(path: Path) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)],
        text=True,
    ).strip()
    return float(out)


def fmt_srt(sec: float) -> str:
    ms = max(0, int(round(sec * 1000)))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def build_bg_clip(cls: str, segs: list[tuple[str, float, float]]) -> Path:
    tmp = BUILD / "bg_clips"
    tmp.mkdir(parents=True, exist_ok=True)
    parts = []
    for i, (src_key, s0, dur) in enumerate(segs):
        p = tmp / f"{cls}_p{i}.mp4"
        src = FOOTAGE_SOURCES[src_key]
        vf = "scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,crop=1920:1080,fps=30,unsharp=5:5:0.45:3:3:0.0,format=yuv420p"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{s0:.2f}", "-t", f"{dur:.2f}", "-i", str(src), "-vf", vf, "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "17", str(p)],
            check=True,
        )
        parts.append(p)
    lst = tmp / f"{cls}_list.txt"
    lst.write_text("\n".join(f"file '{p.resolve()}'" for p in parts) + "\n", encoding="utf-8")
    out = tmp / f"{cls}_bg.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(out)], check=True)
    return out


def render_one_shot(cls: str, is_hud: bool, segs: list[tuple[str, float, float]], env: dict[str, str]) -> Path:
    SHOTS_DIR.mkdir(parents=True, exist_ok=True)
    final_shot = SHOTS_DIR / f"{cls}.mp4"
    timing_json = BUILD / "timings" / f"{cls}.json"
    if final_shot.exists() and timing_json.exists() and os.environ.get("FORCE_RENDER") != "1":
        print(f"[SKIP]  {cls} ({ffprobe_dur(final_shot):.2f}s)", flush=True)
        return final_shot

    m_dir = ROOT / "media_workers" / cls
    cmd = ["uvx", "--from", "manim", "manim", "-r", "1920,1080", "--fps", "30", "--disable_caching", "--media_dir", str(m_dir)]
    if is_hud:
        cmd.extend(["-t", "--format=mov"])
    cmd.extend(["scenes.py", cls])
    print(f"[START] {cls} (hud={is_hud})", flush=True)
    res = subprocess.run(cmd, cwd=str(ROOT), env=env, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"Manim failed on {cls}:\n{res.stdout[-1200:]}\n{res.stderr[-1200:]}")

    if is_hud:
        mov_src = m_dir / "videos" / "scenes" / "1080p30" / f"{cls}.mov"
        bg_mp4 = build_bg_clip(cls, segs)
        dur = ffprobe_dur(mov_src)
        subprocess.run(
            [
                "ffmpeg", "-y", "-loglevel", "error",
                "-stream_loop", "-1", "-i", str(bg_mp4),
                "-i", str(mov_src),
                "-filter_complex", "[0:v][1:v]overlay=0:0:shortest=1[vout]",
                "-map", "[vout]", "-map", "1:a",
                "-t", f"{dur:.3f}",
                "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "192k",
                str(final_shot),
            ],
            check=True,
        )
    else:
        mp4_src = m_dir / "videos" / "scenes" / "1080p30" / f"{cls}.mp4"
        subprocess.run(
            [
                "ffmpeg", "-y", "-loglevel", "error",
                "-i", str(mp4_src),
                "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "192k",
                str(final_shot),
            ],
            check=True,
        )
    print(f"[DONE]  {cls} ({ffprobe_dur(final_shot):.2f}s)", flush=True)
    return final_shot


def main() -> int:
    subprocess.run(
        [sys.executable, "-B", str(MANIM_SCRIPTS / "lint_scene.py"), str(ROOT / "scenes.py"), "--spec", str(ROOT / "spec.json")],
        check=True,
    )
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT)
    env["VOICE"] = VOICE_NAME
    env["VOICE_ENGINE"] = VOICE_ENGINE

    with ThreadPoolExecutor(max_workers=4) as pool:
        futs = [pool.submit(render_one_shot, cls, is_hud, segs, env) for cls, _, is_hud, segs in SHOTS]
        for fut in as_completed(futs):
            fut.result()

    concat_list = BUILD / "concat.txt"
    lines_txt, srt_blocks, timeline = [], [], []
    offset, srt_idx = 0.0, 1
    for cls, label, _, _ in SHOTS:
        mp4 = SHOTS_DIR / f"{cls}.mp4"
        dur = ffprobe_dur(mp4)
        lines_txt.append(f"file '{mp4.resolve()}'")
        timeline.append({"act": cls, "label": label, "start_sec": round(offset, 3), "mid_sec": round(offset + dur * 0.65, 3), "duration_sec": round(dur, 3)})
        tj = BUILD / "timings" / f"{cls}.json"
        if tj.exists():
            for item in json.loads(tj.read_text(encoding="utf-8")):
                srt_blocks.append(f"{srt_idx}\n{fmt_srt(offset + float(item['start']))} --> {fmt_srt(offset + float(item['end']))}\n{item['caption']}\n")
                srt_idx += 1
        offset += dur

    concat_list.write_text("\n".join(lines_txt) + "\n", encoding="utf-8")
    raw_mp4 = BUILD / f"{PROJECT_SLUG}-raw.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(concat_list), "-c", "copy", str(raw_mp4)], check=True)
    srt_path = BUILD / f"{PROJECT_SLUG}.srt"
    srt_path.write_text("\n".join(srt_blocks), encoding="utf-8")
    (BUILD / "timeline.json").write_text(json.dumps(timeline, ensure_ascii=False, indent=2), encoding="utf-8")

    for tag, lufs in [("bilibili-16lufs", "-16"), ("xhs-14lufs", "-14")]:
        out_mp4 = BUILD / f"{PROJECT_SLUG}-1080p-{tag}.mp4"
        subprocess.run([sys.executable, "-B", str(MANIM_SCRIPTS / "finish.py"), str(raw_mp4), "--out", str(out_mp4), "--lufs", lufs, "--srt", str(srt_path)], check=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
