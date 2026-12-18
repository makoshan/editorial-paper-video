#!/usr/bin/env python3
"""通用「Spark 本地 MiniMax H3 16mm 复古胶片 × 3Blue1Brown 连续动效」混剪工具。

用途：
  1. splice 模式：将单幕前 N 秒画面替换为全屏 16mm 调色 H3 胶片，按 timings JSON
     用 Pillow 渲染透明底深墨条纯白锐利字幕 PNG 精确叠加（彻底规避 colorkey 抠空暖白字），
     后段硬切回 3Blue1Brown 连续动效并叠加轻 16mm 颗粒与暗角，完整保留原音轨。
  2. grade 模式：给不含 H3 的尾幕或过场统一叠加轻 16mm 颗粒与暗角，对齐 1080p30 / 48kHz
     stereo 编码参数，避免后续 concat -c copy 出现 timebase 漂移或质感断层。

示例：
  python3 splice_h3_cinema.py splice \
    --shot build/shots/S01.mp4 \
    --h3 source/h3_broll/h3_lab.mp4 \
    --timing build/timings/S01.json \
    --out build/shots_v7/S01_h3.mp4 \
    --lead-sec 3.8

  python3 splice_h3_cinema.py grade \
    --shot build/shots/S06.mp4 \
    --out build/shots_v7/S06_16mm.mp4
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

DEFAULT_FONT = "/System/Library/Fonts/STHeiti Medium.ttc"


def ffprobe_dur(path: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=nw=1:nk=1",
            str(path),
        ],
        text=True,
    ).strip()
    return float(out)


def split_caption_clauses(text: str, merge_limit: int = 14) -> list[str]:
    """按中文停顿标点切分短字幕句，避免单行过长并贴合原片节奏。"""
    parts = [p.strip() for p in re.split(r"[，。；！？、]+", text) if p.strip()]
    merged: list[str] = []
    for p in parts:
        if merged and len(merged[-1]) + len(p) <= merge_limit:
            merged[-1] = f"{merged[-1]}，{p}"
        else:
            merged.append(p)
    return merged or [text.strip()]


def render_sub_png(
    text: str,
    out_png: Path,
    font_path: str = DEFAULT_FONT,
    font_size: int = 38,
    y0: int = 944,
) -> Path:
    """生成 1920x1080 纯透明底深墨条纯白字幕 PNG（零抠像、零残影）。"""
    img = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    # STHeiti Medium.ttc 仅含 index 0/1，禁止传 >=2 否则静默回退默认位图字体变豆腐块
    font = ImageFont.truetype(font_path, font_size, index=0)
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    pad_x, pad_y = 32, 16
    box_w = tw + pad_x * 2
    box_h = th + pad_y * 2
    x0 = (1920 - box_w) // 2
    draw.rectangle([x0, y0, x0 + box_w, y0 + box_h], fill=(22, 22, 22, 232))
    tx = (1920 - tw) // 2 - bbox[0]
    ty = y0 + (box_h - th) // 2 - bbox[1]
    draw.text((tx, ty), text, font=font, fill=(250, 247, 240, 255))
    img.save(out_png)
    return out_png


def collect_lead_subs(
    timing_json: Path,
    cut: float,
    sub_dir: Path,
    tag: str,
    font_path: str = DEFAULT_FONT,
) -> list[tuple[float, float, Path]]:
    """提取 [0, cut] 秒内与口播同步的短字幕条 PNG 及起止时间。"""
    items = json.loads(timing_json.read_text(encoding="utf-8"))
    out: list[tuple[float, float, Path]] = []
    idx = 0
    for it in items:
        st, ed = float(it["start"]), float(it["end"])
        if st >= cut:
            break
        clauses = split_caption_clauses(str(it["caption"]))
        weights = [max(1, len(c)) for c in clauses]
        total_w = sum(weights)
        cur = st
        for c, w in zip(clauses, weights):
            dur = (ed - st) * (w / total_w)
            nxt = cur + dur
            s_clip = max(0.0, cur)
            e_clip = min(cut, nxt)
            if e_clip - s_clip > 0.08:
                png = render_sub_png(c, sub_dir / f"{tag}_{idx:02d}.png", font_path=font_path)
                out.append((s_clip, e_clip, png))
                idx += 1
            cur = nxt
    return out


def splice_h3_opener(
    shot_mp4: Path,
    h3_mp4: Path,
    out_mp4: Path,
    timing_json: Path | None = None,
    lead_sec: float = 4.2,
    font_path: str = DEFAULT_FONT,
) -> float:
    """将单幕前 lead_sec 秒替换为全屏 16mm H3 胶片，叠加 Pillow 锐利字幕条并保留原音轨。"""
    h3_dur = ffprobe_dur(h3_mp4)
    cut = min(lead_sec, max(0.5, h3_dur - 0.15))
    total_dur = ffprobe_dur(shot_mp4)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="h3_subs_") as tmp:
        sub_dir = Path(tmp)
        subs = (
            collect_lead_subs(timing_json, cut, sub_dir, shot_mp4.stem, font_path=font_path)
            if timing_json and timing_json.exists()
            else []
        )
        inputs = ["-i", str(shot_mp4), "-i", str(h3_mp4)]
        for _, _, png in subs:
            inputs.extend(["-loop", "1", "-t", f"{cut:.3f}", "-i", str(png)])

        filters = [
            f"[1:v]trim=0:{cut:.3f},setpts=PTS-STARTPTS,"
            "scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,crop=1920:1080,fps=30,"
            "eq=contrast=1.06:saturation=0.88:brightness=-0.02,noise=alls=10:allf=t+u,vignette=angle=PI/6.5[h3_0]"
        ]
        prev = "[h3_0]"
        for idx, (s_clip, e_clip, _) in enumerate(subs):
            in_idx = 2 + idx
            nxt = f"[h3_{idx + 1}]"
            filters.append(
                f"{prev}[{in_idx}:v]overlay=0:0:enable='between(t,{s_clip:.3f},{e_clip:.3f})':shortest=1{nxt}"
            )
            prev = nxt
        filters.append(
            f"[0:v]trim={cut:.3f}:{total_dur:.3f},setpts=PTS-STARTPTS,"
            "fps=30,noise=alls=5:allf=t+u,vignette=angle=PI/8[part2]"
        )
        filters.append(f"{prev}[part2]concat=n=2:v=1:a=0,format=yuv420p[vout]")
        fc = ";".join(filters)

        subprocess.run(
            [
                "ffmpeg", "-y", "-loglevel", "error",
                *inputs,
                "-filter_complex", fc,
                "-map", "[vout]", "-map", "0:a",
                "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "192k",
                str(out_mp4),
            ],
            check=True,
        )
    print(f"[SPLICE-H3] {out_mp4.name} (H3={cut:.2f}s, subs={len(subs)} / total={total_dur:.2f}s)", flush=True)
    return total_dur


def grade_16mm_pass(shot_mp4: Path, out_mp4: Path) -> float:
    """给无 H3 替换的尾幕统一叠加轻 16mm 颗粒与暗角，对齐 1080p30 / 48kHz 编码参数。"""
    total_dur = ffprobe_dur(shot_mp4)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg", "-y", "-loglevel", "error",
            "-i", str(shot_mp4),
            "-vf", "fps=30,noise=alls=5:allf=t+u,vignette=angle=PI/8,format=yuv420p",
            "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "192k",
            str(out_mp4),
        ],
        check=True,
    )
    print(f"[GRADE-16MM] {out_mp4.name} ({total_dur:.2f}s)", flush=True)
    return total_dur


def main() -> int:
    ap = argparse.ArgumentParser(description="Spark H3 16mm 胶片 × 3b1b 动效混剪工具")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_sp = sub.add_parser("splice", help="将单幕前段替换为全屏 16mm H3 胶片并叠加锐利透明字幕")
    p_sp.add_argument("--shot", type=Path, required=True, help="原 3b1b 完整单幕 MP4")
    p_sp.add_argument("--h3", type=Path, required=True, help="Spark MiniMax H3 胶片 MP4")
    p_sp.add_argument("--timing", type=Path, default=None, help="口播时间戳 JSON（与 shot 同名）")
    p_sp.add_argument("--out", type=Path, required=True, help="输出 MP4 路径")
    p_sp.add_argument("--lead-sec", type=float, default=4.2, help="H3 开场替换秒数（默认 4.2s）")
    p_sp.add_argument("--font", type=str, default=DEFAULT_FONT, help="中文字体路径")

    p_gr = sub.add_parser("grade", help="给无 H3 单幕统一 16mm 轻颗粒与 1080p30/48kHz 封装")
    p_gr.add_argument("--shot", type=Path, required=True, help="输入单幕 MP4")
    p_gr.add_argument("--out", type=Path, required=True, help="输出 MP4 路径")

    args = ap.parse_args()
    if args.cmd == "splice":
        splice_h3_opener(args.shot, args.h3, args.out, args.timing, args.lead_sec, args.font)
    else:
        grade_16mm_pass(args.shot, args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
