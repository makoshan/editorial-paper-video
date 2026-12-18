#!/usr/bin/env python3
"""自动在 YouTube 或 B 站检索参考片，只切 12 秒片段并生成 12 格拉片联系表（供三步蒸馏闭环）。

用法示例：
  # 1. 自动搜索参考片（YouTube / B 站）
  python3 fetch_ref_clip.py search --platform youtube --query "Vox vintage newspaper animation" --limit 5
  python3 fetch_ref_clip.py search --platform bilibili --query "复古 纸本 科普 动画" --limit 5

  # 2. 只下载前 12 秒（或任意区间）并自动生成 12 格拉片联系表 + 逐秒原帧
  python3 fetch_ref_clip.py clip --url "https://www.bilibili.com/video/BV1Sb4y1R7Gk" --start 0 --dur 12 --out-dir ./ref_study
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import urllib.parse
import urllib.request


def fmt_hms(sec: float) -> str:
    s = max(0, int(round(sec)))
    h, s = divmod(s, 3600)
    m, s = divmod(s, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def search_youtube(query: str, limit: int) -> list[dict]:
    cmd = [
        "uvx", "yt-dlp", "--flat-playlist", "--no-warnings",
        "--print", "%(id)s\t%(duration)s\t%(view_count)s\t%(title)s",
        f"ytsearch{limit}:{query}",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    items = []
    for line in res.stdout.splitlines():
        parts = line.split("\t")
        if len(parts) < 4:
            continue
        vid, dur, views, title = parts[0], parts[1], parts[2], parts[3]
        items.append({
            "platform": "youtube",
            "id": vid,
            "url": f"https://www.youtube.com/watch?v={vid}",
            "duration": dur,
            "views": views,
            "title": title,
        })
    return items


def search_bilibili(query: str, limit: int) -> list[dict]:
    qs = urllib.parse.urlencode({
        "search_type": "video",
        "keyword": query,
        "order": "click",
        "page_size": str(limit),
    })
    url = f"https://api.bilibili.com/x/web-interface/search/type?{qs}"
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
        "Referer": "https://www.bilibili.com/",
    })
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if data.get("code") != 0:
        raise RuntimeError(f"Bilibili API error: {data.get('code')} {data.get('message')}")
    items = []
    for r in (data.get("data", {}).get("result") or [])[:limit]:
        bvid = r.get("bvid", "")
        title = re.sub(r"<[^>]+>", "", r.get("title", ""))
        items.append({
            "platform": "bilibili",
            "id": bvid,
            "url": f"https://www.bilibili.com/video/{bvid}",
            "duration": r.get("duration", ""),
            "views": r.get("play", 0),
            "title": title,
        })
    return items


def download_and_analyze_clip(url: str, start: float, dur: float, out_dir: Path) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    raw_mp4 = out_dir / "ref_clip.mp4"
    frames_dir = out_dir / "frames"
    frames_dir.mkdir(exist_ok=True)
    sheet_png = out_dir / "contact_sheet.png"

    section = f"*{fmt_hms(start)}-{fmt_hms(start + dur)}"
    cmd = [
        "uvx", "yt-dlp", "--no-warnings",
        "--download-sections", section,
        "--force-keyframes-at-cuts",
        "-f", "bv*[height<=1080][ext=mp4]+ba[ext=m4a]/b[height<=1080][ext=mp4]/b",
        "--merge-output-format", "mp4",
        "-o", str(raw_mp4),
    ]
    if "youtube.com" in url or "youtu.be" in url:
        cmd.extend(["--extractor-args", "youtube:player_client=tv,web_safari"])
    cmd.append(url)
    if raw_mp4.exists():
        raw_mp4.unlink()
    subprocess.run(cmd, check=True)

    # 精确裁剪到 dur 秒以内并统一 1080p 以下便于快速拉片
    clipped_mp4 = out_dir / "ref_12s.mp4"
    subprocess.run(
        [
            "ffmpeg", "-y", "-loglevel", "error",
            "-i", str(raw_mp4), "-t", f"{dur:.2f}",
            "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k",
            str(clipped_mp4),
        ],
        check=True,
    )

    # 抽 1fps 逐秒原帧 + 4x3 联系表（供 Agent 直接 read_file 拉片）
    subprocess.run(
        [
            "ffmpeg", "-y", "-loglevel", "error",
            "-i", str(clipped_mp4),
            "-vf", "fps=1,scale=960:-2",
            str(frames_dir / "sec_%02d.png"),
        ],
        check=True,
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-loglevel", "error",
            "-i", str(clipped_mp4),
            "-vf", "fps=1,scale=480:270:force_original_aspect_ratio=decrease,pad=480:270:(ow-iw)/2:(oh-ih)/2:color=#1C1B18,tile=4x3:padding=6:margin=8:color=#1C1B18",
            "-frames:v", "1",
            str(sheet_png),
        ],
        check=True,
    )

    # 检测镜头切换点（scene score > 0.30）
    sc = subprocess.run(
        [
            "ffmpeg", "-i", str(clipped_mp4),
            "-vf", "select='gt(scene,0.30)',showinfo",
            "-f", "null", "-",
        ],
        capture_output=True, text=True,
    )
    cuts = []
    for m in re.finditer(r"pts_time:([0-9.]+)", sc.stderr):
        cuts.append(round(float(m.group(1)), 2))

    report = {
        "url": url,
        "start_s": start,
        "duration_s": dur,
        "clip_mp4": str(clipped_mp4),
        "contact_sheet": str(sheet_png),
        "frames_count": len(list(frames_dir.glob("sec_*.png"))),
        "detected_cuts_s": cuts,
        "avg_shot_len_s": round(dur / max(1, len(cuts) + 1), 2),
    }
    (out_dir / "ref_breakdown.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description="YouTube / B 站自动搜参考片与 12 秒拉片工具")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sp_s = sub.add_parser("search", help="检索候选参考片")
    sp_s.add_argument("--platform", choices=["youtube", "bilibili"], required=True)
    sp_s.add_argument("--query", required=True)
    sp_s.add_argument("--limit", type=int, default=5)

    sp_c = sub.add_parser("clip", help="只切指定 12 秒片段并生成拉片联系表")
    sp_c.add_argument("--url", required=True)
    sp_c.add_argument("--start", type=float, default=0.0)
    sp_c.add_argument("--dur", type=float, default=12.0)
    sp_c.add_argument("--out-dir", type=Path, required=True)

    args = ap.parse_args()
    if args.cmd == "search":
        rows = search_youtube(args.query, args.limit) if args.platform == "youtube" else search_bilibili(args.query, args.limit)
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    else:
        rep = download_and_analyze_clip(args.url, args.start, args.dur, args.out_dir)
        print(json.dumps(rep, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
