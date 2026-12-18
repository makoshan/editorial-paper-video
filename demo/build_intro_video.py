#!/usr/bin/env python3
"""editorial-paper-video 开源 Skill 介绍视频全自动构建器（1920x1080 @ 30fps）。

特点：
1. 严格执行本 Skill 自身规范：暖宣纸 #F6F2E9 底 + 墨黑 #1C1B18 + 朱红 #A83226 + 松石绿 #24594C；
2. 零个人成绩、零私信隐私，纯讲 Skill 痛点、本地无限改版 + 云端升舱架构、6 条实打实避坑经验；
3. 混剪 4 支真实样例成片 + 30fps 连续动态波形/包络曲线/门禁扫描动效，彻底反 PPT 味；
4. 直接调用本开源包自带的 scripts/cinema_master.py 跑 -14.0 LUFS 静态闪避母带 + 单遍 BT.709 字幕。
"""

from __future__ import annotations

import math
import os
from pathlib import Path
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont

DEMO_DIR = Path(__file__).resolve().parent
OSS_DIR = DEMO_DIR.parent
SCRIPTS_DIR = OSS_DIR / "scripts"
VIDEOS_DIR = DEMO_DIR / "videos"
BUILD_DIR = DEMO_DIR / "_build_intro"
BUILD_DIR.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(SCRIPTS_DIR))
import cinema_master as cm  # noqa: E402

W, H, FPS = 1920, 1080, 30
SR = 48000

# 暖纸出版色板（RGB）
PAPER = (246, 242, 233)
PAPER_DARK = (237, 231, 217)
MOUNT = (250, 247, 240)
GRID = (232, 225, 211)
RULE = (194, 185, 167)
INK = (28, 27, 24)
MUTED = (107, 101, 89)
RED = (168, 50, 38)
TEAL = (36, 89, 76)
RED_SOFT = (248, 236, 233)
TEAL_SOFT = (235, 242, 238)

FONT_SERIF_PATH = Path.home() / "Library/Fonts/SourceHanSerifSC-Bold.otf"
FONT_SANS_BOLD_PATH = Path.home() / "Library/Fonts/SourceHanSansCN-Bold.otf"
FONT_SANS_REG_PATH = Path.home() / "Library/Fonts/SourceHanSansCN-Regular.otf"
FALLBACK_CJK = Path("/System/Library/Fonts/STHeiti Medium.ttc")


def load_font(path: Path, size: int, idx: int = 0) -> ImageFont.FreeTypeFont:
    if path.exists():
        return ImageFont.truetype(str(path), size)
    return ImageFont.truetype(str(FALLBACK_CJK), size, index=idx)


F_SERIF_LG = load_font(FONT_SERIF_PATH, 62)
F_SERIF_MD = load_font(FONT_SERIF_PATH, 42)
F_SERIF_SM = load_font(FONT_SERIF_PATH, 30)
F_SANS_BD = load_font(FONT_SANS_BOLD_PATH, 26)
F_SANS_MD = load_font(FONT_SANS_REG_PATH, 24)
F_SANS_SM = load_font(FONT_SANS_BOLD_PATH, 20)
F_MONO = load_font(FONT_SANS_BOLD_PATH, 21)

# 6 幕 15 句口播（字幕 text 与 TTS 发音读稿 tts_text 分离，体现前置发音词典规范）
SCENES = [
    {
        "id": "S01",
        "tag": "01 · 为什么开源这套 Skill",
        "title": "把 AI 做专业视频，变成可复现的软件发布",
        "lines": [
            ("用 AI 做技术视频，最怕做成带配音的静态 PPT。", "用 AI 做技术视频，最怕做成带配音的静态 PPT。"),
            ("今天把这套开源的视频 Skill，拆开给你看。", "今天把这套开源的视频 Skill，拆开给你看。"),
        ],
    },
    {
        "id": "S02",
        "tag": "02 · 本地无限改版 × 云端升舱",
        "title": "草稿本地零费用无限改，终版按需升商业 API",
        "lines": [
            ("云端按秒收费，出个穿帮镜头根本舍不得重抽。", "云端按秒收费，出个穿帮镜头根本舍不得崇抽。"),
            ("这套管线草稿走本地开源模型，零费用无限改版。", "这套管线草稿走本地开源模型，零费用无限改版。"),
            ("定稿高光镜头，也能按需无缝切商业视频接口。", "定稿高光镜头，也能按需无缝切商业视频接口。"),
        ],
    },
    {
        "id": "S03",
        "tag": "03 · 六步工程化流水线",
        "title": "12 秒拉片定节奏，去字拍活再过自动门禁",
        "lines": [
            ("开工不盲渲全片，先自动拉十二秒参考片定节奏。", "开工不盲渲全片，先自动拉十二秒参考片定节奏。"),
            ("教材原图先矢量去字，再喂模型拍活、代码叠标注。", "教材原图先矢量去字，再喂模型拍活、代码叠标注。"),
            ("每一幕都像软件发版，过不了自动门禁绝不交付。", "每一幕都像软件发版，过不了自动门禁绝不交付。"),
        ],
    },
    {
        "id": "S04",
        "tag": "04 · 写进脚本的三条血泪避坑",
        "title": "静态闪避、前置词典、逐镜中点全抽帧",
        "lines": [
            ("踩过的坑全写进了脚本：禁整轨动态响度，改静态闪避。", "踩过的坑全写进了脚本：禁整轨动态响度，改静态闪避。"),
            ("多音字别指望识别校验，前置词典替喂单音字最稳。", "多音字别指望识别较验，前置词典替喂单音字最稳。"),
            ("废除按句中点抽帧，强制每镜中点出联系表防漏检。", "废除按句中点抽帧，强制每镜中点出联系表防漏检。"),
        ],
    },
    {
        "id": "S05",
        "tag": "05 · 平台封面分流与色彩门禁",
        "title": "小红书 3:4 满幅单焦点，单遍叠字锁死 BT.709",
        "lines": [
            ("小红书别发多栏参数卡，实测掉量三倍，换满幅单焦点。", "小红书别发多栏参数卡，实测掉量三倍，换满幅单焦点。"),
            ("单遍紧裁叠字锁死色彩，再用量化门禁拦截白屏。", "单遍紧裁叠字锁死色彩，再用量化门禁拦截白屏。"),
        ],
    },
    {
        "id": "S06",
        "tag": "06 · 原创心法与 MIT 开源",
        "title": "AI 负责数据选题和门禁，人负责原创与心思",
        "lines": [
            ("工具负责数据选题和门禁，但核心还是原创与心思。", "工具负责数据选题和门禁，但核心还是原创与心思。"),
            ("整套 Skill 与七个脚本已按 MIT 开源，拿去就能跑。", "整套 Skill 与七个脚本已按 M I T 开源，拿去就能跑。"),
        ],
    },
]


def synth_tts_local(text: str, out_wav: Path) -> float:
    """使用 macOS Tingting 离线合成干净 48kHz 单声道 WAV（已存在则直接复用缓存）。"""
    if not out_wav.exists():
        aiff = out_wav.with_suffix(".aiff")
        subprocess.run(["say", "-v", "Tingting", "-r", "218", "-o", str(aiff), text], check=True)
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(aiff), "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", str(out_wav)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=True,
        )
        aiff.unlink(missing_ok=True)
    with wave.open(str(out_wav), "rb") as wf:
        return wf.getnframes() / wf.getframerate()


def synth_warm_felt_bgm(duration_s: float, out_wav: Path) -> None:
    """生成极克制的暖毡钢琴/环境氛围铺底 WAV（纯正弦泛音 + 柔和包络，零刺耳高频）。"""
    n = int((duration_s + 2.0) * SR)
    t = np.arange(n, dtype=np.float64) / SR
    # 四和弦循环：Cmaj7 -> Am7 -> Fmaj7 -> G6（每 4 秒换一次）
    chords = [
        [261.63, 329.63, 392.00, 493.88],
        [220.00, 261.63, 329.63, 392.00],
        [174.61, 220.00, 261.63, 329.63],
        [196.00, 246.94, 293.66, 329.63],
    ]
    sig = np.zeros(n, dtype=np.float64)
    bar_len = 4.0
    total_bars = int(math.ceil((duration_s + 2.0) / bar_len))
    for b in range(total_bars):
        st_s = b * bar_len
        ed_s = min(st_s + bar_len + 0.6, duration_s + 2.0)
        i0, i1 = int(st_s * SR), min(n, int(ed_s * SR))
        lt = np.arange(i1 - i0, dtype=np.float64) / SR
        env = np.minimum(1.0, lt / 0.18) * np.exp(-lt / 2.2)
        chord = chords[b % len(chords)]
        bar_wave = np.zeros_like(lt)
        for idx, freq in enumerate(chord):
            # 轻柔错拍拨弦感
            delay = idx * 0.09
            m = np.maximum(0.0, lt - delay)
            e = np.where(lt >= delay, np.minimum(1.0, m / 0.08) * np.exp(-m / 2.0), 0.0)
            bar_wave += (0.72 * np.sin(2 * math.pi * freq * m) + 0.18 * np.sin(4 * math.pi * freq * m)) * e
        sig[i0:i1] += bar_wave * env * 0.18

    # 整体淡入淡出
    fade_in = min(n, int(1.0 * SR))
    fade_out = min(n, int(1.8 * SR))
    sig[:fade_in] *= np.linspace(0, 1, fade_in)
    sig[-fade_out:] *= np.linspace(1, 0, fade_out)
    pcm = np.clip(sig * 32767.0, -32767, 32767).astype(np.int16)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


class ClipSampler:
    """用 ffmpeg 预抽取目标尺寸帧缓存到内存，零 cv2 依赖且渲染极快。"""

    def __init__(self, path: Path, start_s: float, dur_s: float, box_w: int, box_h: int, fps: int = 15):
        self.fps = fps
        vf = f"scale={box_w}:{box_h}:force_original_aspect_ratio=increase,crop={box_w}:{box_h},fps={fps}"
        cmd = [
            "ffmpeg", "-y", "-ss", str(start_s), "-t", str(dur_s),
            "-i", str(path), "-vf", vf,
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
        ]
        raw = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True).stdout
        frame_bytes = box_w * box_h * 3
        n = len(raw) // frame_bytes
        self.frames = [
            Image.frombytes("RGB", (box_w, box_h), raw[i * frame_bytes : (i + 1) * frame_bytes])
            for i in range(max(1, n))
        ] if n > 0 else [Image.new("RGB", (box_w, box_h), PAPER_DARK)]

    def frame_at(self, local_t: float, box_w: int, box_h: int) -> Image.Image:
        idx = int(local_t * self.fps) % len(self.frames)
        im = self.frames[idx]
        if im.size != (box_w, box_h):
            return im.resize((box_w, box_h), Image.Resampling.BILINEAR)
        return im


def make_paper_base() -> Image.Image:
    """预渲染暖宣纸工程坐标细格底图。"""
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    for x in range(64, W, 64):
        d.line([(x, 0), (x, H)], fill=GRID, width=1)
    for y in range(64, H, 64):
        d.line([(0, y), (W, y)], fill=GRID, width=1)
    return img


PAPER_BASE = make_paper_base()


def draw_header(d: ImageDraw.ImageDraw, tag: str, title: str, progress: float) -> None:
    d.text((84, 44), tag, font=F_SANS_SM, fill=RED)
    d.text((W - 360, 44), "EDITORIAL-PAPER-VIDEO · V1.6.6", font=F_SANS_SM, fill=MUTED)
    d.line([(84, 78), (W - 84, 78)], fill=RULE, width=2)
    # 顶部动态进度红线
    px = int(84 + (W - 168) * max(0.0, min(1.0, progress)))
    d.line([(84, 78), (px, 78)], fill=RED, width=3)
    d.text((84, 96), title, font=F_SERIF_MD, fill=INK)


def draw_mounted(img: Image.Image, d: ImageDraw.ImageDraw, patch: Image.Image, x: int, y: int, label: str = "") -> None:
    pw, ph = patch.size
    d.rectangle([x + 6, y + 6, x + pw + 18, y + ph + 18], fill=(213, 204, 185))
    d.rectangle([x, y, x + pw + 12, y + ph + 12], fill=MOUNT, outline=RULE, width=2)
    img.paste(patch, (x + 6, y + 6))
    if label:
        d.rectangle([x + 6, y + 6, x + pw + 6, y + 46], fill=(28, 27, 24))
        d.text((x + 18, y + 14), label, font=F_SANS_SM, fill=(247, 244, 236))


def _ease(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


def apply_camera_move(img: Image.Image, scene_idx: int, local_t: float, scene_dur: float) -> Image.Image:
    """按镜头语言做有来有回的摄影机运动（推 1.0s → 停住读字 → 横移 0.9s → 停 → 拉远 0.9s），消灭静态 PPT 感。"""
    # 每幕关键焦点轨迹：(t_start, t_end, zoom0, cx0, cy0, zoom1, cx1, cy1)
    # 坐标为归一化画面中心 (0..1)
    if scene_idx == 0:
        segs = [
            (0.0, 0.9, 1.24, 0.22, 0.48, 1.24, 0.22, 0.48),
            (0.9, 1.8, 1.24, 0.22, 0.48, 1.24, 0.50, 0.48),
            (1.8, 3.6, 1.24, 0.50, 0.48, 1.24, 0.50, 0.48),
            (3.6, 4.5, 1.24, 0.50, 0.48, 1.00, 0.50, 0.50),
        ]
    elif scene_idx == 1:
        segs = [
            (0.0, 1.2, 1.00, 0.50, 0.50, 1.28, 0.26, 0.46),
            (1.2, 4.0, 1.28, 0.26, 0.46, 1.28, 0.26, 0.46),
            (4.0, 5.0, 1.28, 0.26, 0.46, 1.26, 0.68, 0.36),
            (5.0, 8.2, 1.26, 0.68, 0.36, 1.26, 0.68, 0.36),
            (8.2, 9.2, 1.26, 0.68, 0.36, 1.26, 0.68, 0.62),
            (9.2, 12.2, 1.26, 0.68, 0.62, 1.26, 0.68, 0.62),
            (12.2, 13.1, 1.26, 0.68, 0.62, 1.00, 0.50, 0.50),
        ]
    elif scene_idx == 2:
        segs = [
            (0.0, 1.1, 1.00, 0.50, 0.50, 1.26, 0.32, 0.48),
            (1.1, 4.2, 1.26, 0.32, 0.48, 1.26, 0.32, 0.48),
            (4.2, 5.2, 1.26, 0.32, 0.48, 1.26, 0.72, 0.48),
            (5.2, 9.2, 1.26, 0.72, 0.48, 1.26, 0.72, 0.48),
            (9.2, 10.2, 1.26, 0.72, 0.48, 1.00, 0.50, 0.50),
        ]
    elif scene_idx == 3:
        segs = [
            (0.0, 1.0, 1.00, 0.50, 0.50, 1.30, 0.22, 0.36),
            (1.0, 4.4, 1.30, 0.22, 0.36, 1.30, 0.22, 0.36),
            (4.4, 5.3, 1.30, 0.22, 0.36, 1.30, 0.50, 0.36),
            (5.3, 8.8, 1.30, 0.50, 0.36, 1.30, 0.50, 0.36),
            (8.8, 9.7, 1.30, 0.50, 0.36, 1.30, 0.78, 0.36),
            (9.7, 12.6, 1.30, 0.78, 0.36, 1.30, 0.78, 0.36),
            (12.6, 13.5, 1.30, 0.78, 0.36, 1.00, 0.50, 0.50),
        ]
    elif scene_idx == 4:
        segs = [
            (0.0, 1.0, 1.00, 0.50, 0.50, 1.28, 0.28, 0.48),
            (1.0, 4.4, 1.28, 0.28, 0.48, 1.28, 0.28, 0.48),
            (4.4, 5.3, 1.28, 0.28, 0.48, 1.28, 0.74, 0.48),
            (5.3, 8.2, 1.28, 0.74, 0.48, 1.28, 0.74, 0.48),
            (8.2, 9.1, 1.28, 0.74, 0.48, 1.00, 0.50, 0.50),
        ]
    else:
        segs = [
            (0.0, 1.0, 1.26, 0.36, 0.38, 1.00, 0.50, 0.50),
        ]

    z, cx, cy = 1.0, 0.5, 0.5
    for t0, t1, z0, x0, y0, z1, x1, y1 in segs:
        if local_t <= t1:
            u = _ease((local_t - t0) / max(0.01, t1 - t0))
            z = z0 + (z1 - z0) * u
            cx = x0 + (x1 - x0) * u
            cy = y0 + (y1 - y0) * u
            break
        z, cx, cy = z1, x1, y1

    if z <= 1.001:
        return img
    cw = W / z
    ch = H / z
    left = max(0.0, min(W - cw, cx * W - cw * 0.5))
    top = max(0.0, min(H - ch, cy * H - ch * 0.5))
    cropped = img.crop((left, top, left + cw, top + ch))
    return cropped.resize((W, H), Image.Resampling.BILINEAR)


def render_frame(scene_idx: int, local_t: float, scene_dur: float, global_p: float, clips: dict[str, ClipSampler]) -> np.ndarray:
    img = PAPER_BASE.copy()
    d = ImageDraw.Draw(img)
    sc = SCENES[scene_idx]
    p = max(0.0, min(1.0, local_t / max(0.01, scene_dur)))
    draw_header(d, sc["tag"], sc["title"], global_p)

    # ---- S01：三联真实成片动态快剪 ----
    if scene_idx == 0:
        w_box, h_box = 540, 660
        specs = [
            ("teardown", 84, 186, "SAMPLE 01 · 硬件内部结构拆解"),
            ("reardon", 684, 186, "SAMPLE 02 · 16mm 复古访谈精讲"),
            ("ads", 1284, 186, "SAMPLE 03 · 连续物理机理推演"),
        ]
        for i, (key, bx, by, lbl) in enumerate(specs):
            # 轻微交错浮入动效
            slide_y = int(max(0.0, 1.0 - min(1.0, (local_t - i * 0.18) / 0.45)) * 42)
            patch = clips[key].frame_at(local_t, w_box, h_box)
            draw_mounted(img, d, patch, bx, by + slide_y, lbl)

    # ---- S02：本地无限改版 × 云端按需升舱动态架构 ----
    elif scene_idx == 1:
        # 左侧：大脑节点
        d.rectangle([84, 220, 560, 740], fill=MOUNT, outline=RULE, width=2)
        d.line([(84, 220), (560, 220)], fill=TEAL, width=5)
        d.text((112, 246), "BRAIN · 总编导与质检", font=F_SANS_SM, fill=TEAL)
        d.text((112, 286), "Agent + Skill", font=F_SERIF_MD, fill=INK)
        d.text((112, 356), "读一手原文与专利\n写活人感口播与代码\n看逐镜联系表自查", font=F_SANS_MD, fill=MUTED)
        # 动态脉动波形
        pts = []
        for x in range(112, 530, 6):
            nx = (x - 112) / 418.0
            y = 580 + int(math.sin(nx * 14 + local_t * 6.5) * 28 * math.exp(-((nx - ((local_t * 0.45) % 1.0)) * 4) ** 2))
            pts.append((x, y))
        d.line(pts, fill=TEAL, width=3)
        d.text((112, 650), f"ITERATION MODE: INFINITE  |  FRAME {int(local_t*FPS):03d}", font=F_MONO, fill=RED)

        # 动态流动光点连接线
        for y_line in [360, 610]:
            d.line([(560, y_line), (720, y_line)], fill=RULE, width=3)
            dot_x = int(560 + ((local_t * 180) % 160))
            d.ellipse([dot_x - 8, y_line - 8, dot_x + 8, y_line + 8], fill=RED)

        # 右上：本地零费用无限改版
        d.rectangle([720, 220, 1836, 465], fill=TEAL_SOFT, outline=TEAL, width=2)
        d.text((752, 244), "LOCAL GPU · 90% 草稿与反复试错（0 API 费）", font=F_SANS_SM, fill=TEAL)
        d.text((752, 282), "MiniMax H3  +  Qwen3-TTS  +  ACE-Step  +  Whisper", font=F_SERIF_SM, fill=INK)
        d.text((752, 336), "单镜 ~97s · 按句缓存增量重录 · 穿帮直接整版推翻重来，零心理负担", font=F_SANS_MD, fill=MUTED)
        # 动态进度条
        bar_w = int(1020 * ((local_t * 0.35) % 1.0))
        d.rectangle([752, 396, 1772, 424], fill=MOUNT, outline=RULE, width=1)
        d.rectangle([752, 396, 752 + bar_w, 424], fill=TEAL)

        # 右下：按需升舱商业 API
        d.rectangle([720, 505, 1836, 740], fill=RED_SOFT, outline=RED, width=2)
        d.text((752, 530), "CLOUD FINAL · 10% 定稿高光镜头（按需升舱）", font=F_SANS_SM, fill=RED)
        d.text((752, 568), "Seedance 等商业视频 API 无缝切换", font=F_SERIF_SM, fill=INK)
        d.text((752, 622), "分镜与运镜在本地 100% 锁定后，再把预算精准花在终版高光镜头上", font=F_SANS_MD, fill=MUTED)
        d.text((752, 676), "草稿 0 元试错  →  定稿按需提上限", font=F_SANS_BD, fill=RED)

    # ---- S03：六步工程流水线 + 左侧实片演示 ----
    elif scene_idx == 2:
        clip_key = "ads" if local_t < scene_dur * 0.5 else "demo"
        lbl = "实时机理推演（Manim + 融纸）" if clip_key == "ads" else "硬表面 3D 渲染与实机混剪"
        patch = clips[clip_key].frame_at(local_t, 820, 620)
        draw_mounted(img, d, patch, 84, 196, lbl)

        steps = [
            ("STEP 01", "自动拉 12s 参考片，先出 Demo 验真"),
            ("STEP 02", "活人感口播 + 前置发音词典克隆"),
            ("STEP 03", "PyMuPDF 无损去字 → H3 拍活底片"),
            ("STEP 04", "Manim/Remotion 连续推演 + 固定引线"),
            ("STEP 05", "cinema_master 静态闪避 + 单遍 BT.709"),
            ("STEP 06", "逐镜中点全抽帧 + film_gate 红灯拦截"),
        ]
        active_step = min(5, int(p * 6))
        for i, (st, desc) in enumerate(steps):
            y = 196 + i * 106
            is_act = i == active_step
            bg = TEAL_SOFT if is_act else MOUNT
            bd = TEAL if is_act else RULE
            d.rectangle([960, y, 1836, y + 88], fill=bg, outline=bd, width=3 if is_act else 1)
            d.text((986, y + 14), st, font=F_SANS_SM, fill=RED if is_act else TEAL)
            d.text((986, y + 42), desc, font=F_SANS_BD if is_act else F_SANS_MD, fill=INK)

    # ---- S04：三条最狠的实测避坑（带实时包络动画） ----
    elif scene_idx == 3:
        cards = [
            ("PITFALL 01 · 音画母带", "禁用整轨动态 loudnorm", "改单句 -23.2 LUFS + 配乐 -7.5 dB 静态闪避", RED),
            ("PITFALL 02 · 多音字盲放", "Whisper 查不出多音字", "送 TTS 前置词典替喂单音字（重戴→崇戴）", TEAL),
            ("PITFALL 03 · 漏检穿帮", "废除句中点 0.50 抽帧", "强制全片每个独立镜头中点出联系表", RED),
        ]
        focus = min(2, int(p * 3))
        for i, (tag, pit, fix, col) in enumerate(cards):
            x = 84 + i * 590
            is_f = i == focus
            d.rectangle([x, 196, x + 556, 510], fill=MOUNT, outline=col if is_f else RULE, width=4 if is_f else 2)
            d.line([(x, 196), (x + 556, 196)], fill=col, width=6)
            d.text((x + 24, 224), tag, font=F_SANS_SM, fill=col)
            d.text((x + 24, 268), pit, font=F_SERIF_SM, fill=INK)
            d.line([(x + 24, 342), (x + 532, 342)], fill=RULE, width=1)
            d.text((x + 24, 368), fix, font=F_SANS_BD, fill=TEAL)

        # 底部：实时绘制静态闪避包络线动画（直观展示 -7.5 dB 压低不抽吸）
        d.rectangle([84, 548, 1836, 826], fill=MOUNT, outline=RULE, width=2)
        d.text((112, 566), "LIVE SIMULATION · cinema_master.py 静态闪避包络（人声高于配乐 18.8 dB）", font=F_SANS_SM, fill=TEAL)
        env_pts = []
        vo_pts = []
        scan_x = int(112 + 1680 * p)
        for x in range(112, 1792, 8):
            nx = (x - 112) / 1680.0
            talking = (0.08 < nx < 0.36) or (0.44 < nx < 0.72) or (0.78 < nx < 0.94)
            bgm_y = 768 if talking else 664
            env_pts.append((x, bgm_y))
            vo_amp = int(abs(math.sin(nx * 90 + local_t * 10)) * (48 if talking else 4))
            vo_pts.append((x, 690 - vo_amp))
        d.line(env_pts, fill=RED, width=4)
        d.line(vo_pts, fill=TEAL, width=2)
        d.line([(scan_x, 610), (scan_x, 804)], fill=INK, width=2)

    # ---- S05：小红书封面分流 + film_gate 量化门禁 ----
    elif scene_idx == 4:
        # 左：封面分流对照
        d.rectangle([84, 196, 940, 820], fill=MOUNT, outline=RULE, width=2)
        d.line([(84, 196), (940, 196)], fill=RED, width=5)
        d.text((116, 224), "PLATFORM COVER SPLIT · 实测对照", font=F_SANS_SM, fill=RED)
        d.text((116, 266), "小红书发多栏参数卡：掉量 3.3× · 掉赞 14×", font=F_SERIF_SM, fill=INK)
        patch = clips["teardown"].frame_at(local_t, 340, 440)
        draw_mounted(img, d, patch, 116, 336, "✓ 小红书 3:4 满幅单焦点")
        d.text((500, 360), "B 站 16:9 横屏：\n保留 Editorial Riso 报纸封面\n\n小红书 9:16 竖屏：\n主主体 ≥75% 画面\n全图 ≤10 个大字\n零多栏参数表", font=F_SANS_MD, fill=INK)

        # 右：film_gate.py 实时量化门禁面板
        d.rectangle([980, 196, 1836, 820], fill=MOUNT, outline=TEAL, width=2)
        d.line([(980, 196), (1836, 196)], fill=TEAL, width=5)
        d.text((1012, 224), "AUTOMATED GATE · film_gate.py + BT.709", font=F_SANS_SM, fill=TEAL)
        d.text((1012, 266), "量化红灯拦截，全绿才交付", font=F_SERIF_SM, fill=INK)
        metrics = [
            ("快动帧占比 (≥ 3.5%)", 0.88, "PASS · 0.074"),
            ("中段空屏/白屏 (== 0s)", 1.0, "PASS · 0.000s"),
            ("跨切点死挂字幕 (== 0)", 1.0, "PASS · 0 cuts"),
            ("全链色彩元数据 (BT.709)", 1.0, "PASS · bt709"),
            ("FreeType .notdef 缺字", 1.0, "PASS · 0 tofu"),
        ]
        for i, (m_name, ratio, badge) in enumerate(metrics):
            my = 344 + i * 90
            fill_r = min(ratio, max(0.0, (p * 1.4 - i * 0.14)))
            d.text((1012, my), m_name, font=F_SANS_MD, fill=INK)
            d.text((1560, my), badge, font=F_SANS_SM, fill=TEAL)
            d.rectangle([1012, my + 38, 1796, my + 60], fill=PAPER_DARK, outline=RULE, width=1)
            d.rectangle([1012, my + 38, 1012 + int(784 * fill_r), my + 60], fill=TEAL)

    # ---- S06：原创心法与 MIT 开源落版 ----
    else:
        d.rectangle([84, 210, 1836, 540], fill=MOUNT, outline=RULE, width=2)
        d.line([(84, 210), (1836, 210)], fill=RED, width=6)
        d.text((124, 250), "OPEN-SOURCE AGENT SKILL  ·  MIT LICENSE", font=F_SANS_SM, fill=RED)
        d.text((124, 300), "editorial-paper-video", font=F_SERIF_LG, fill=INK)
        d.text((124, 398), "AI 负责数据选题、无限改版与自动门禁；人负责原创与心思。", font=F_SERIF_SM, fill=TEAL)
        d.text((124, 456), "包含完整 SKILL.md + 7 个即用工程脚本 + 2 套渲染模板，装进 Agent 即可运行。", font=F_SANS_MD, fill=MUTED)

        cols = [
            ("SKILL.md", "全流程规范与 6 条硬经验"),
            ("cinema_master.py", "-14 LUFS 闪避 + BT.709"),
            ("film_gate.py", "运动帧/空屏量化体检"),
            ("fetch_ref_clip.py", "12s 自动拉片联系表"),
        ]
        for i, (cname, cdesc) in enumerate(cols):
            cx = 84 + i * 448
            d.line([(cx, 586), (cx + 412, 586)], fill=TEAL if i % 2 == 0 else RED, width=3)
            d.text((cx, 606), cname, font=F_SERIF_SM, fill=INK)
            d.text((cx, 654), cdesc, font=F_SANS_MD, fill=MUTED)

    img = apply_camera_move(img, scene_idx, local_t, scene_dur)
    return np.array(img, dtype=np.uint8)


def main() -> None:
    print("== 1. 合成口播与切分时间轴 ==")
    tts_dir = BUILD_DIR / "tts"
    tts_dir.mkdir(exist_ok=True)

    timeline = []  # (scene_idx, start_s, end_s, caption_text, wav_path)
    scene_ranges = []  # (scene_idx, start_s, end_s)
    cursor = 0.35
    idx_line = 0
    for s_idx, sc in enumerate(SCENES):
        s_start = cursor
        for cap_txt, tts_txt in sc["lines"]:
            idx_line += 1
            wav_p = tts_dir / f"line_{idx_line:02d}.wav"
            dur = synth_tts_local(tts_txt, wav_p)
            timeline.append((s_idx, cursor, cursor + dur, cap_txt, wav_p))
            cursor += dur + 0.24
        cursor += 0.22
        scene_ranges.append((s_idx, s_start, cursor))

    total_dur = cursor + 0.6
    cuts = [ed for _, _, ed in scene_ranges[:-1]]
    print(f"Total duration: {total_dur:.2f}s, {len(timeline)} lines, {len(cuts)} cuts")

    print("== 2. 合成暖毡氛围 BGM 并调用 cinema_master 静态闪避母带 ==")
    bgm_wav = BUILD_DIR / "bgm.wav"
    synth_warm_felt_bgm(total_dur, bgm_wav)
    norm_dir = BUILD_DIR / "norm_vo"
    norm_dir.mkdir(exist_ok=True)
    n_tot = int(round(total_dur * SR))
    vo_buf = np.zeros((n_tot, 2), dtype=np.float64)
    vo_spans = []
    raw_cues = []
    for i, (_, st, ed, cap_txt, wav_p) in enumerate(timeline):
        n_wav = norm_dir / f"vo_{i:02d}.wav"
        cm.normalize_single_vo(wav_p, n_wav, target_lufs=-23.2)
        _, seg = cm.read_wav_float(n_wav)
        i0 = int(round(st * SR))
        i1 = min(n_tot, i0 + len(seg))
        if i1 > i0:
            vo_buf[i0:i1] += seg[: i1 - i0]
        vo_spans.append((st, st + len(seg) / float(SR)))
        raw_cues.append((st, ed, cap_txt, True))

    vo_timeline_wav = BUILD_DIR / "vo_timeline.wav"
    cm.write_wav_float(vo_timeline_wav, SR, vo_buf)
    master_wav = BUILD_DIR / "master_minus14.wav"
    master_stats = cm.mix_and_master_static(
        vo_timeline_wav=vo_timeline_wav,
        vo_spans=vo_spans,
        total_dur=total_dur,
        out_master_wav=master_wav,
        bgm_path=bgm_wav,
        bgm_target_lufs=-34.5,
        duck_db=-7.5,
        master_lufs=-14.0,
    )
    print("MASTER_STATS:", master_stats)

    print("== 3. 预抽取 4 支实片帧并渲染 1080p30 无声动态视频底片 ==")
    clips = {
        "teardown": ClipSampler(VIDEOS_DIR / "00-meta-teardown.mp4", start_s=2.0, dur_s=8.0, box_w=540, box_h=660),
        "reardon": ClipSampler(VIDEOS_DIR / "01-meta-reardon.mp4", start_s=6.0, dur_s=8.0, box_w=540, box_h=660),
        "ads": ClipSampler(VIDEOS_DIR / "02-ads1298-explainer.mp4", start_s=8.0, dur_s=9.0, box_w=820, box_h=620),
        "demo": ClipSampler(VIDEOS_DIR / "03-openemg-demo.mp4", start_s=0.5, dur_s=8.0, box_w=820, box_h=620),
    }

    raw_video = BUILD_DIR / "raw_video.mp4"
    ff_cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "-",
        "-vf", "noise=alls=5:allf=t+u,vignette=angle=PI/8",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-pix_fmt", "yuv420p",
        str(raw_video),
    ]
    proc = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    assert proc.stdin is not None

    total_frames = int(math.ceil(total_dur * FPS))
    for f in range(total_frames):
        gt = f / FPS
        # 找所属幕
        s_idx, s_st, s_ed = scene_ranges[-1]
        for cand in scene_ranges:
            if cand[1] <= gt < cand[2]:
                s_idx, s_st, s_ed = cand
                break
        if gt < scene_ranges[0][1]:
            s_idx, s_st, s_ed = scene_ranges[0]
        arr = render_frame(s_idx, max(0.0, gt - s_st), max(0.1, s_ed - s_st), gt / total_dur, clips)
        proc.stdin.write(arr.tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg rawvideo 编码失败")

    print("== 4. 调用 cinema_master 切点硬对齐 + 单遍紧裁 RGBA 叠字 + 双锁 BT.709 ==")
    aligned = cm.align_captions_to_cuts(raw_cues, cuts, fps=FPS, lead_out_frames=6)
    assert cm.count_cut_crossings(aligned, cuts) == 0, "存在跨切点字幕！"

    out_mp4 = DEMO_DIR / "editorial-paper-video-intro-1080p.mp4"
    cm.mux_single_pass_bt709(
        raw_video=raw_video,
        master_audio_wav=master_wav,
        cues=aligned,
        out_mp4=out_mp4,
        total_dur=total_dur,
        crf=18,
        cx=960,
        cy=968,
        max_x=1840,
    )
    print("DONE:", out_mp4)


if __name__ == "__main__":
    main()
