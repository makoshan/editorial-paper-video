#!/usr/bin/env python3
"""暖纸出版 × Risograph 孔版像素（Editorial Riso）参数化双封面生成器。

一套居中 4:3 安全区构图直出：
  - B 站 16:9：cover-1920x1080.png
  - 小红书 4:3：cover-1440x1080.png

用法示例：
  uvx --offline --with pillow --with numpy python make_cover_editorial_riso.py \
    --kicker "PAPER REVIEW" \
    --meta "MIT BSN 2019 → ETH 2024" \
    --title-prefix "脑电帽塞进 " \
    --title-highlight "40g" \
    --title-suffix " 眼镜" \
    --subtitle "AttentivU 到 GAPses · 功耗砍掉九成 · 11 路柔性干电极" \
    --hero assets/gap_whole_paper.png \
    --hero-badge "ETH GAPses" \
    --hero-note "含 8 路脑电 + 3 路眼电柔性干电极 · 脑后挂载 GAP9 端侧芯片" \
    --portrait "assets/att_wear_photo.png|MIT 2019 · 111mW" \
    --portrait "assets/gap_wear_photo.png|ETH 2024 · 12.3mW" \
    --metric "12.3 mW|端侧眼动 96.78% · 推理 1.5 ms|#C8351E" \
    --metric "99.74%|6 人跨多日重戴脑波身份解锁|#1F1F6B" \
    --footer-tag "40G  11CH  EDGE AI" \
    --out-dir build/
"""

from __future__ import annotations

import argparse
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

C_PAPER = (246, 242, 233)    # #F6F2E9
C_GRID = (234, 227, 213)     # #EAE3D5
C_RULE = (194, 185, 167)     # #C2B9A7
C_INK = (28, 27, 24)         # #1C1B18
C_MUTED = (107, 101, 89)     # #6B6559
C_RED = (200, 53, 30)        # #C8351E
C_INDIGO = (31, 31, 107)     # #1F1F6B
C_CREAM = (251, 243, 184)    # #FBF3B8

SANS_PATHS = [
    "/System/Library/Fonts/PingFang.ttc",
    "/System/Library/Fonts/STHeiti Medium.ttc",
]
MONO_PATHS = [
    "/System/Library/Fonts/Menlo.ttc",
    "/System/Library/Fonts/Courier.ttc",
]

PIXEL_5X7: dict[str, list[str]] = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".####", "#....", "#....", "#..##", "#...#", "#...#", ".####"],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#...#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#...#", "#.#.#", "##.##", "#...#"],
    "X": ["#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "0": [".###.", "#..##", "#.#.#", "#.#.#", "##..#", "#...#", ".###."],
    "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "2": [".###.", "#...#", "....#", "..##.", ".#...", "#....", "#####"],
    "3": ["####.", "....#", "....#", ".###.", "....#", "....#", "####."],
    "4": ["#...#", "#...#", "#...#", "#####", "....#", "....#", "....#"],
    "5": ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    "6": [".###.", "#....", "####.", "#...#", "#...#", "#...#", ".###."],
    "7": ["#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."],
    "8": [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    "9": [".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."],
    ".": [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
    "%": ["##..#", "##.#.", "..#..", ".#...", "#.##.", ".#.##", "....."],
    "-": [".....", ".....", ".....", "#####", ".....", ".....", "....."],
    "+": [".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."],
    " ": [".....", ".....", ".....", ".....", ".....", ".....", "....."],
}


def hex_to_rgb(hx: str) -> tuple[int, int, int]:
    h = hx.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def load_font(paths: list[str], size: int, index: int = 0) -> ImageFont.FreeTypeFont:
    for p in paths:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size=size, index=index)
            except Exception:
                continue
    return ImageFont.load_default()


def draw_pixel_text(draw: ImageDraw.ImageDraw, x: int, y: int, text: str, scale: int, color: tuple[int, int, int]) -> int:
    cx = x
    for ch in text.upper():
        grid = PIXEL_5X7.get(ch, PIXEL_5X7[" "])
        for r, row in enumerate(grid):
            for c, val in enumerate(row):
                if val == "#":
                    draw.rectangle(
                        [cx + c * scale, y + r * scale, cx + (c + 1) * scale - 1, y + (r + 1) * scale - 1],
                        fill=color,
                    )
        cx += 6 * scale
    return cx - x


def bayer_duotone(
    src_path: Path,
    target_size: tuple[int, int],
    dark_col: tuple[int, int, int],
    light_col: tuple[int, int, int],
    pixel_step: int = 2,
    gamma: float = 1.0,
) -> Image.Image:
    im = Image.open(src_path).convert("L")
    im = ImageOps.autocontrast(im, cutoff=2)
    tw, th = target_size
    gw = max(16, tw // pixel_step)
    gh = max(16, th // pixel_step)
    small = im.resize((gw, gh), Image.Resampling.LANCZOS)
    arr = np.clip((np.asarray(small, dtype=np.float32) / 255.0) ** gamma, 0.0, 1.0)
    bayer4 = (
        np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], dtype=np.float32) + 0.5
    ) / 16.0
    tiled = np.tile(bayer4, (gh // 4 + 1, gw // 4 + 1))[:gh, :gw]
    out = np.zeros((gh, gw, 3), dtype=np.uint8)
    out[arr > tiled] = light_col
    out[arr <= tiled] = dark_col
    return Image.fromarray(out).resize((tw, th), Image.Resampling.NEAREST)


def build_cover(args: argparse.Namespace) -> None:
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    W, H = 1920, 1080
    img = Image.new("RGB", (W, H), C_PAPER)
    draw = ImageDraw.Draw(img)

    # 1. 暖纸工程坐标细网 + 4:3 安全区书页双细框
    for x in range(0, W, 48):
        draw.line([(x, 0), (x, H)], fill=C_GRID, width=1)
    for y in range(0, H, 48):
        draw.line([(0, y), (W, y)], fill=C_GRID, width=1)
    draw.rectangle([276, 36, 1644, 1044], outline=C_RULE, width=2)
    draw.rectangle([286, 46, 1634, 1034], outline=(216, 208, 192), width=1)

    # 2. 深靛蓝像素刊头带
    draw.rectangle([286, 46, 1634, 132], fill=C_INDIGO)
    f_ascii = load_font(MONO_PATHS, 15, index=0)
    draw.text((304, 52), "/ / + + : . . # # " * 6, fill=(86, 86, 168), font=f_ascii)
    draw_pixel_text(draw, 316, 78, args.kicker, scale=4, color=C_CREAM)
    f_meta = load_font(SANS_PATHS, 26, index=0)
    rb = draw.textbbox((0, 0), args.meta, font=f_meta)
    draw.text((1604 - (rb[2] - rb[0]), 76), args.meta, fill=C_CREAM, font=f_meta)

    # 3. 暖纸主标题（粗墨黑 + 可选朱砂红斜切高亮块，index=0 + stroke_width 防回退）
    t_size = 94
    while t_size > 64:
        f_title = load_font(SANS_PATHS, t_size, index=0)
        full_w = draw.textbbox((0, 0), args.title_prefix + args.title_highlight + args.title_suffix, font=f_title)[2]
        if full_w <= 1220:
            break
        t_size -= 6
    x0 = 320
    draw.text((x0, 164), args.title_prefix, fill=C_INK, font=f_title, stroke_width=2, stroke_fill=C_INK)
    w1 = draw.textbbox((0, 0), args.title_prefix, font=f_title)[2]
    if args.title_highlight:
        w2 = draw.textbbox((0, 0), args.title_highlight, font=f_title)[2]
        draw.polygon(
            [(x0 + w1 - 10, 162), (x0 + w1 + w2 + 16, 162), (x0 + w1 + w2 + 4, 272), (x0 + w1 - 22, 272)],
            fill=C_RED,
        )
        draw.text((x0 + w1, 164), args.title_highlight, fill=C_CREAM, font=f_title, stroke_width=2, stroke_fill=C_CREAM)
        draw.text((x0 + w1 + w2 + 16, 164), args.title_suffix, fill=C_INK, font=f_title, stroke_width=2, stroke_fill=C_INK)

    f_sub = load_font(SANS_PATHS, 36, index=0)
    draw.text((320, 294), args.subtitle, fill=C_INDIGO, font=f_sub, stroke_width=1, stroke_fill=C_INDIGO)
    draw.line([(320, 356), (1600, 356)], fill=C_INK, width=2)

    # 4. 左侧主视觉：深靛蓝 × 暖纸双色半调网点图 + 朱砂红叠印硬投影
    gx, gy, gw, gh = 320, 394, 790, 420
    g_duo = bayer_duotone(Path(args.hero), (gw, gh), dark_col=C_INDIGO, light_col=C_PAPER, pixel_step=2, gamma=0.92)
    draw.rectangle([gx + 10, gy + 10, gx + gw + 10, gy + gh + 10], fill=C_RED)
    draw.rectangle([gx - 2, gy - 2, gx + gw + 2, gy + gh + 2], fill=C_PAPER, outline=C_INK, width=2)
    img.paste(g_duo, (gx, gy))
    if args.hero_badge:
        f_badge = load_font(SANS_PATHS, 24, index=0)
        bw = draw.textbbox((0, 0), args.hero_badge, font=f_badge)[2]
        draw.rectangle([gx + 16, gy + 16, gx + 40 + bw, gy + 58], fill=C_RED)
        draw.text((gx + 28, gy + 22), args.hero_badge, fill=C_CREAM, font=f_badge, stroke_width=1, stroke_fill=C_CREAM)

    f_slash = load_font(MONO_PATHS, 24, index=0)
    draw.text((320, 846), "/ / / / / / / / / / / / / / /", fill=C_RED, font=f_slash)
    if args.hero_note:
        f_note = load_font(SANS_PATHS, 24, index=0)
        draw.text((320, 888), args.hero_note, fill=C_MUTED, font=f_note)

    # 5. 右栏：竖分割线 + 可选 2 张朱砂红半调小肖像 + 三线指标 + 底部像素条
    draw.line([(1134, 384), (1134, 984)], fill=C_RULE, width=2)
    rx = 1158
    cy = 394
    if args.portrait:
        for idx, raw_p in enumerate(args.portrait[:2]):
            parts = raw_p.split("|")
            p_img = bayer_duotone(Path(parts[0]), (206, 186), dark_col=C_RED, light_col=C_CREAM, pixel_step=2, gamma=1.06)
            px = rx + idx * 232
            draw.rectangle([px + 6, cy + 6, px + 212, cy + 192], fill=C_INDIGO)
            draw.rectangle([px - 2, cy - 2, px + 208, cy + 188], outline=C_INK, width=2)
            img.paste(p_img, (px, cy))
            if len(parts) > 1:
                draw.text((px, cy + 198), parts[1], fill=C_INK, font=load_font(SANS_PATHS, 20, index=0))
        cy = 638
        draw.line([(rx, cy), (1600, cy)], fill=C_INK, width=2)
        cy += 16

    f_big = load_font(SANS_PATHS, 56, index=0)
    f_lbl = load_font(SANS_PATHS, 23, index=0)
    for idx, raw_m in enumerate(args.metric[:3]):
        parts = raw_m.split("|")
        big = parts[0]
        lbl = parts[1] if len(parts) > 1 else ""
        col = hex_to_rgb(parts[2]) if len(parts) > 2 else C_INK
        draw.text((rx, cy), big, fill=col, font=f_big, stroke_width=2, stroke_fill=col)
        draw.text((rx, cy + 76), lbl, fill=C_MUTED, font=f_lbl)
        if idx < min(len(args.metric), 3) - 1:
            draw.line([(rx, cy + 122), (1600, cy + 122)], fill=C_RULE, width=2)
        cy += 138

    if args.footer_tag:
        draw.rectangle([rx, 922, 1600, 982], fill=C_INDIGO)
        draw_pixel_text(draw, rx + 26, 940, args.footer_tag, scale=3, color=C_CREAM)

    # 16:9 外延极简像素方块点缀
    for bx, by, bs, col in [
        (82, 190, 28, C_INDIGO), (144, 540, 22, C_RED), (96, 860, 32, C_INDIGO),
        (1790, 240, 28, C_RED), (1742, 620, 22, C_INDIGO), (1804, 880, 30, C_RED),
    ]:
        draw.rectangle([bx, by, bx + bs, by + bs], fill=col)

    out_169 = out_dir / "cover-1920x1080.png"
    out_43 = out_dir / "cover-1440x1080.png"
    img.save(out_169)
    img.crop((240, 0, 1680, 1080)).save(out_43)
    print(f"SAVED {out_169} & {out_43}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--kicker", required=True, help="顶栏英文像素眉标（仅字母/数字/空格）")
    ap.add_argument("--meta", required=True)
    ap.add_argument("--title-prefix", required=True)
    ap.add_argument("--title-highlight", default="")
    ap.add_argument("--title-suffix", default="")
    ap.add_argument("--subtitle", required=True)
    ap.add_argument("--hero", type=Path, required=True)
    ap.add_argument("--hero-badge", default="")
    ap.add_argument("--hero-note", default="")
    ap.add_argument("--portrait", action="append", default=[], help="格式: 'path|标签'（最多 2 张）")
    ap.add_argument("--metric", action="append", required=True, help="格式: '大字|说明|#HEX'")
    ap.add_argument("--footer-tag", default="")
    ap.add_argument("--out-dir", type=Path, default=Path("build"))
    build_cover(ap.parse_args())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
