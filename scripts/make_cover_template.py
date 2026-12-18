#!/usr/bin/env python3
"""参数化暖纸出版风双封面生成器（一套构图直出 16:9 1920x1080 与 4:3 1440x1080）。

用法示例：
  uvx --with pillow python make_cover_template.py \
    --kicker "v2bio 生物电社区  ·  WEEKLY 000" \
    --meta "Carlo J. De Luca · JAB 1997" \
    --title "别把表面肌电当电子秤" \
    --subtitle "1997 奠基综述  ·  贴位双差分 · 磁带慢放疲劳 · v2bio.org" \
    --hero assets/deluca-1997-guide-03-force-nonlinear.png \
    --metric "4 m/s|肌纤维双向传电 · 隔墙听音|#24594C" \
    --metric "5–10 mm|重戴移位即改写空间滤波|#A83226" \
    --metric "v2bio.org|完整授权中译 + 14 张图版|#1C1B18" \
    --out-dir build/
"""

from __future__ import annotations

import argparse
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

SANS_PATHS = [
    "/System/Library/Fonts/PingFang.ttc",
    "/System/Library/Fonts/STHeiti Medium.ttc",
]


def load_font(size: int, index: int = 0) -> ImageFont.FreeTypeFont:
    for p in SANS_PATHS:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size=size, index=index)
            except Exception:
                continue
    return ImageFont.load_default()


def build_cover(args: argparse.Namespace) -> None:
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    W, H = 1920, 1080
    img = Image.new("RGB", (W, H), "#F6F2E9")
    draw = ImageDraw.Draw(img)

    for x in range(0, W, 48):
        draw.line([(x, 0), (x, H)], fill="#EAE3D5", width=1)
    for y in range(0, H, 48):
        draw.line([(0, y), (W, y)], fill="#EAE3D5", width=1)

    # 居中 4:3 安全区书页双细框 (x in [240, 1680])
    draw.rectangle([276, 40, 1644, 1040], outline="#C2B9A7", width=2)
    draw.rectangle([286, 50, 1634, 1030], outline="#D8D0C0", width=1)

    f_meta = load_font(26, index=1)
    draw.text((322, 76), args.kicker, fill="#A83226", font=f_meta)
    rb = draw.textbbox((0, 0), args.meta, font=f_meta)
    draw.text((1598 - (rb[2] - rb[0]), 76), args.meta, fill="#6B6559", font=f_meta)
    draw.line([(322, 122), (1598, 122)], fill="#1C1B18", width=2)

    # 主标题动态防溢出（<= 12 字无感叹号）
    title_size = 104
    while title_size > 68:
        f_title = load_font(title_size, index=0)
        tb = draw.textbbox((0, 0), args.title, font=f_title)
        if (tb[2] - tb[0]) <= 1260:
            break
        title_size -= 6
    draw.text((322, 144), args.title, fill="#1C1B18", font=f_title)

    f_sub = load_font(38, index=1)
    draw.text((322, 276), args.subtitle, fill="#24594C", font=f_sub)
    draw.line([(322, 338), (1598, 338)], fill="#C2B9A7", width=2)

    # 左侧主图（带档案薄纸边与淡阴影）
    hero = Image.open(args.hero).convert("RGB")
    tw = 820
    th = int(hero.height * tw / hero.width)
    if th > 610:
        th = 610
        tw = int(hero.width * th / hero.height)
    hero = hero.resize((tw, th), Image.Resampling.LANCZOS)
    px, py = 322, 382
    draw.rectangle([px + 6, py + 6, px + tw + 12, py + th + 12], fill="#D5CCB9")
    draw.rectangle([px - 6, py - 6, px + tw + 6, py + th + 6], fill="#FAF7F0", outline="#C2B9A7", width=2)
    img.paste(hero, (px, py))

    # 右栏三线指标区
    rx = 1192
    draw.line([(1166, 368), (1166, 986)], fill="#C2B9A7", width=2)
    f_big = load_font(56, index=0)
    f_lbl = load_font(24, index=0)
    cy = 396
    for idx, raw in enumerate(args.metric[:3]):
        parts = raw.split("|")
        big = parts[0]
        lbl = parts[1] if len(parts) > 1 else ""
        col = parts[2] if len(parts) > 2 else "#1C1B18"
        draw.text((rx, cy), big, fill=col, font=f_big)
        draw.text((rx, cy + 82), lbl, fill="#4A463E", font=f_lbl)
        if idx < min(len(args.metric), 3) - 1:
            draw.line([(rx, cy + 148), (1598, cy + 148)], fill="#D8D0C0", width=2)
        cy += 192

    out_169 = out_dir / "cover-1920x1080.png"
    out_43 = out_dir / "cover-1440x1080.png"
    img.save(out_169)
    img.crop((240, 0, 1680, 1080)).save(out_43)
    print(f"SAVED {out_169} & {out_43}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--kicker", required=True)
    ap.add_argument("--meta", required=True)
    ap.add_argument("--title", required=True)
    ap.add_argument("--subtitle", required=True)
    ap.add_argument("--hero", type=Path, required=True)
    ap.add_argument("--metric", action="append", required=True, help="格式: '大字|说明|#HEX'")
    ap.add_argument("--out-dir", type=Path, default=Path("build"))
    build_cover(ap.parse_args())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
