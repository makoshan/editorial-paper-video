#!/usr/bin/env python3
"""将白底论文线稿乘法融纸，或将铜版插画校准到精确暖纸底色 #F6F2E9 并紧裁留白。

用法：
  uvx --with pillow --with numpy python prep_paper_assets.py --multiply in.png --out out.png
  uvx --with pillow --with numpy python prep_paper_assets.py --calibrate in.jpg --out out.png --pad 36
"""

from __future__ import annotations

import argparse
from pathlib import Path
import numpy as np
from PIL import Image

TARGET_BG = np.array([246.0, 242.0, 233.0], dtype=np.float32)  # #F6F2E9


def multiply_to_paper(src: Path, dst: Path) -> None:
    im = Image.open(src).convert("RGB")
    arr = np.asarray(im, dtype=np.float32)
    out = np.clip(arr * (TARGET_BG / 255.0), 0, 255).astype(np.uint8)
    dst.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(out).save(dst)
    print(f"MULTIPLIED: {src.name} -> {dst} {im.size}")


def calibrate_and_trim(src: Path, dst: Path, pad: int = 36, threshold: float = 18.0) -> None:
    im = Image.open(src).convert("RGB")
    arr = np.asarray(im, dtype=np.float32)
    corners = np.concatenate(
        [
            arr[:40, :40].reshape(-1, 3),
            arr[:40, -40:].reshape(-1, 3),
            arr[-40:, :40].reshape(-1, 3),
            arr[-40:, -40:].reshape(-1, 3),
        ],
        axis=0,
    )
    bg = np.median(corners, axis=0)
    mapped = np.clip(arr * (TARGET_BG / np.maximum(bg, 1.0)), 0, 255)
    diff = np.abs(mapped - TARGET_BG).max(axis=2)
    ys, xs = np.where(diff > threshold)
    if len(ys) > 0:
        y0, y1 = max(0, int(ys.min()) - pad), min(arr.shape[0], int(ys.max()) + pad)
        x0, x1 = max(0, int(xs.min()) - pad), min(arr.shape[1], int(xs.max()) + pad)
        mapped = mapped[y0:y1, x0:x1]
    dst.parent.mkdir(parents=True, exist_ok=True)
    out_im = Image.fromarray(mapped.astype(np.uint8))
    out_im.save(dst)
    print(f"CALIBRATED: {src.name} -> {dst} {out_im.size}")


def main() -> int:
    ap = argparse.ArgumentParser()
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--multiply", type=Path, help="白底论文图乘法融纸")
    group.add_argument("--calibrate", type=Path, help="铜版插画四角底色校准并紧裁")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--pad", type=int, default=36)
    args = ap.parse_args()
    if args.multiply:
        multiply_to_paper(args.multiply, args.out)
    else:
        calibrate_and_trim(args.calibrate, args.out, pad=args.pad)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
