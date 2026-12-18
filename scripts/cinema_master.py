#!/usr/bin/env python3
"""editorial-paper-video 公共单遍 BT.709 字幕合成与静态 -14 LUFS 闪避母带引擎。

沉淀自多支 1080p 竖横屏实测成片的四条硬工程机制：
1. 字幕切点吸附与收尾：自动剥离句末句逗（保留问号/叹号/破折号），句尾提前 6 帧收，且强制吸附/避让镜头硬切点（0 跨切点残字）；
2. 单遍小框 RGBA + 全链路 BT.709 精确取整：仅渲染胶囊紧致外框 PNG 并用单张 -filter_complex_script 一次压完，带 accurate_rnd+full_chroma_int+full_chroma_inp 与 bt709 元数据，消灭多批串行重编码暗沉与耗时；
3. 单句配音静态归一 -23.2 LUFS + 首尾 3ms/15ms 淡化 + 防截头补静音；
4. 旁白期配乐 -5 dB 动态闪避（12 帧 dB 线性斜坡，句间 <1.5s 保持不松开防抽吸）+ 整片单一静态常数增益推至 -14.0 LUFS + 5ms 前视 / 60ms 释放峰值限制器（严禁对整片跑动态 loudnorm 导致前段推高音乐、尾句压低 5 dB）。
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT_HEI = "/System/Library/Fonts/STHeiti Medium.ttc"
TRAILING_STRIP_PUNCT = "，。、；：,.;:"


def load_font(path: str, size: int, index: int = 0) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(path, size, index=index)
    except Exception:
        return ImageFont.truetype(FONT_HEI, size, index=0)


def find_tofu_chars(font: ImageFont.FreeTypeFont, text: str) -> list[str]:
    """用 FreeType .notdef 位图指纹检测当前字体无法渲染、会画出 □ 豆腐块或空白吞字的字符。"""
    notdef_probes = []
    for p in ("\uffff", "\u0378", "\U0010ffff"):
        mp = font.getmask(p)
        notdef_probes.append((mp.size, bytes(mp)))

    missing: list[str] = []
    seen: set[str] = set()
    for ch in text:
        if ch in seen or ch.isspace() or ord(ch) < 32 or ord(ch) in (0x200B, 0x200C, 0x200D, 0xFEFF):
            continue
        m_ch = font.getmask(ch)
        b_ch = bytes(m_ch)
        is_missing = len(b_ch) == 0 or any(
            len(bp) > 0 and m_ch.size == sp and b_ch == bp for sp, bp in notdef_probes
        )
        if is_missing:
            missing.append(ch)
            seen.add(ch)
    return missing


def assert_no_tofu(font: ImageFont.FreeTypeFont, text: str, context: str = "") -> None:
    """硬门禁：一旦字体缺字将渲染出 □ 豆腐块，当场抛错指明缺字与改法。"""
    bad = find_tofu_chars(font, text)
    if bad:
        fname = getattr(font, "path", str(font))
        ctx = f" [{context}]" if context else ""
        chars = "".join(bad)
        raise ValueError(
            f"字体缺字将产生 □ 豆腐块{ctx}: 字体 {fname!r} 缺少字符 {chars!r}；"
            f"请改用 STHeiti/Songti 或调用 draw_text_checked(..., fallback_font=...) 自动分段混排"
        )


def split_font_runs(
    text: str,
    primary_font: ImageFont.FreeTypeFont,
    fallback_font: ImageFont.FreeTypeFont,
) -> list[tuple[str, ImageFont.FreeTypeFont]]:
    """按逐字符缺字检测将中英混排串拆分为 (子串, 字体) 连续段，并对每段强跑 assert_no_tofu。"""
    if not text:
        return []
    bad_set = set(find_tofu_chars(primary_font, text))
    runs: list[tuple[str, ImageFont.FreeTypeFont]] = []
    cur_chars: list[str] = []
    cur_font: ImageFont.FreeTypeFont | None = None
    for ch in text:
        target_f = fallback_font if ch in bad_set else primary_font
        if cur_font is not None and target_f is not cur_font:
            seg = "".join(cur_chars)
            assert_no_tofu(cur_font, seg, context="split_font_runs")
            runs.append((seg, cur_font))
            cur_chars = [ch]
            cur_font = target_f
        else:
            cur_chars.append(ch)
            cur_font = target_f
    if cur_chars and cur_font is not None:
        seg = "".join(cur_chars)
        assert_no_tofu(cur_font, seg, context="split_font_runs")
        runs.append((seg, cur_font))
    return runs


def draw_text_checked(
    draw: ImageDraw.ImageDraw,
    xy: tuple[float, float],
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: tuple[int, ...],
    fallback_font: ImageFont.FreeTypeFont | None = None,
    align_center_box: tuple[float, float] | None = None,
    context: str = "",
) -> None:
    """带零豆腐块硬门禁与跨字体基线对齐的文字绘制函数。"""
    if not text:
        return
    if fallback_font is None:
        assert_no_tofu(font, text, context=context)
        runs = [(text, font)]
    else:
        runs = split_font_runs(text, font, fallback_font)

    max_ascent = max(f.getmetrics()[0] for _, f in runs)
    advs = [float(draw.textlength(seg, font=f)) for seg, f in runs]
    total_w = sum(advs)
    cur_x = ((align_center_box[0] + align_center_box[1] - total_w) / 2.0) if align_center_box is not None else float(xy[0])
    top_y = float(xy[1])

    for (seg, f), adv in zip(runs, advs):
        ascent, _ = f.getmetrics()
        draw.text((cur_x, top_y + (max_ascent - ascent)), seg, font=f, fill=fill)
        cur_x += adv


def clean_caption_text(text: str) -> str:
    """去掉句末逗号、句号、顿号、分号、冒号，保留问号、感叹号、破折号。"""
    s = text.strip()
    while s and s[-1] in TRAILING_STRIP_PUNCT:
        s = s[:-1].strip()
    return s


def align_captions_to_cuts(
    cues: list[tuple[float, float, str, bool]],
    cut_times: list[float],
    fps: float = 30.0,
    lead_out_frames: int = 6,
    min_cue_dur: float = 0.36,
) -> list[tuple[float, float, str]]:
    """将短字幕时间轴吸附到镜头切点并提前 6 帧收尾，保证 0 条字幕跨越镜头硬切点。

    cues 每项为 (start_s, end_s, text, is_sentence_tail)。
    """
    dt = 1.0 / float(fps)
    cuts = sorted(float(c) for c in cut_times if c > 0.05)
    aligned: list[tuple[float, float, str]] = []

    for idx, (st_raw, ed_raw, raw_txt, is_tail) in enumerate(cues):
        txt = clean_caption_text(raw_txt)
        if not txt:
            continue
        st = float(st_raw)
        # 句尾提前 6 帧收，句中子句提前 1 帧让位给下一句
        shrink = (lead_out_frames * dt) if is_tail else dt
        ed = max(st + min_cue_dur, float(ed_raw) - shrink)
        if idx + 1 < len(cues):
            ed = min(ed, float(cues[idx + 1][0]) - dt)

        # 检查是否跨越任何镜头硬切点
        for tc in cuts:
            if st < tc < ed:
                left_span = tc - st
                right_span = ed - tc
                if left_span >= right_span and left_span >= min_cue_dur * 0.75:
                    ed = tc - dt
                elif right_span >= min_cue_dur * 0.75:
                    st = tc + dt
                else:
                    # 极短句恰好骑在切点正中：放到占比更大的一侧并保底显示
                    if left_span >= right_span:
                        ed = tc - dt
                        st = max(0.0, min(st, ed - 0.25))
                    else:
                        st = tc + dt
                        ed = max(ed, st + 0.25)

        if ed > st + 0.12:
            aligned.append((round(st, 3), round(ed, 3), txt))
    return aligned


def count_cut_crossings(cues: list[tuple[float, float, str]], cut_times: list[float], eps: float = 1e-4) -> int:
    crossings = 0
    for st, ed, _ in cues:
        for tc in cut_times:
            if st + eps < tc < ed - eps:
                crossings += 1
    return crossings


def measure_ebur128_lufs(audio_path: Path) -> tuple[float, float]:
    """用 ffmpeg ebur128 滤镜实测 Integrated LUFS 与 True Peak (dBTP)。"""
    res = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(audio_path), "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True,
        text=True,
        check=True,
    )
    m_i = re.findall(r"I:\s*(-?\d+(?:\.\d+)?)\s*LUFS", res.stderr)
    m_tp = re.findall(r"Peak:\s*(-?\d+(?:\.\d+)?)\s*dBFS", res.stderr)
    if not m_i:
        raise RuntimeError(f"ebur128 failed to parse LUFS on {audio_path}:\n{res.stderr[-800:]}")
    i_lufs = float(m_i[-1])
    tp_db = float(m_tp[-1]) if m_tp else 0.0
    return i_lufs, tp_db


def read_wav_float(path: Path) -> tuple[int, np.ndarray]:
    """读取 PCM16 WAV 为 shape=(N, ch) 的 float64 数组，范围 [-1.0, 1.0]。"""
    with wave.open(str(path), "rb") as wf:
        sr = wf.getframerate()
        ch = wf.getnchannels()
        sw = wf.getsampwidth()
        raw = wf.readframes(wf.getnframes())
    if sw != 2:
        raise ValueError(f"Expected 16-bit PCM WAV, got sampwidth={sw} on {path}")
    arr = np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0
    return sr, arr.reshape((-1, ch))


def write_wav_float(path: Path, sr: int, data: np.ndarray) -> Path:
    clipped = np.clip(np.rint(data * 32767.0), -32767, 32767).astype("<i2")
    ch = 1 if data.ndim == 1 else data.shape[1]
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(ch)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(clipped.tobytes())
    return path


def lookahead_peak_limiter(
    audio: np.ndarray,
    sr: int,
    ceiling_db: float = -2.0,
    lookahead_ms: float = 5.0,
    release_ms: float = 60.0,
) -> np.ndarray:
    """5ms 前视 + 60ms 指数释放峰值限制器：压 >-2.0 dBFS 样本尖峰（留 0.5 dB 过采样真峰裕量，对齐 06-ai-workflow §7.4）。"""
    ceiling = 10.0 ** (ceiling_db / 20.0)
    env = np.max(np.abs(audio), axis=1) if audio.ndim == 2 else np.abs(audio)
    if float(np.max(env)) <= ceiling:
        return audio.copy()

    la = max(1, int(round(sr * (lookahead_ms / 1000.0))))
    n = len(env)
    # 精确前视窗口最大值：用长度 la 的分块前缀/后缀算法 O(N) 精确求 max(env[i : i+la+1])
    w = la + 1
    pad_len = (w - (n % w)) % w
    padded = np.pad(env, (0, pad_len + la), mode="edge")
    # 精确滑动窗口最大值（无步进漏点）
    from numpy.lib.stride_tricks import sliding_window_view
    future_peak = np.max(sliding_window_view(padded[: n + la], w), axis=1)
    target_gain = np.where(future_peak > ceiling, ceiling / np.maximum(future_peak, 1e-9), 1.0)

    # 攻击在 la 采样内精确降到底 + 60ms 指数释放
    rel_coef = math.exp(-1.0 / max(1.0, sr * (release_ms / 1000.0)))
    max_drop_per_sample = 1.0 / float(la)
    g = np.empty(n, dtype=np.float64)
    cur_g = 1.0
    for i in range(n):
        tg = float(target_gain[i])
        if tg < cur_g:
            cur_g = max(tg, cur_g - max_drop_per_sample)
        else:
            cur_g = tg + rel_coef * (cur_g - tg)
        g[i] = min(cur_g, ceiling / max(float(env[i]), 1e-9)) if env[i] > ceiling else cur_g

    return audio * g[:, None] if audio.ndim == 2 else audio * g


def build_ducking_envelope_db(
    n_samples: int,
    sr: int,
    vo_spans: list[tuple[float, float]],
    duck_db: float = -5.0,
    ramp_sec: float = 0.40,
    hold_gap_sec: float = 1.50,
) -> np.ndarray:
    """生成采样级配乐闪避线性增益包络（句间 <1.5s 保持闪避不松开，前后 12 帧按 dB 线性斜坡）。"""
    if not vo_spans:
        return np.ones(n_samples, dtype=np.float64)

    # 合并空隙 < hold_gap_sec 的相邻台词段
    sorted_spans = sorted((float(a), float(b)) for a, b in vo_spans if b > a)
    merged: list[list[float]] = [[sorted_spans[0][0], sorted_spans[0][1]]]
    for a, b in sorted_spans[1:]:
        if a - merged[-1][1] < hold_gap_sec:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])

    t = np.arange(n_samples, dtype=np.float64) / float(sr)
    db_env = np.zeros(n_samples, dtype=np.float64)
    ramp = max(0.02, float(ramp_sec))
    for st, ed in merged:
        # 梯形包络：st-ramp..st 从 0 降到 duck_db；st..ed 保持 duck_db；ed..ed+ramp 升回 0
        down = np.clip((t - (st - ramp)) / ramp, 0.0, 1.0)
        up = np.clip(((ed + ramp) - t) / ramp, 0.0, 1.0)
        trap = np.minimum(down, up) * duck_db
        db_env = np.minimum(db_env, trap)

    return 10.0 ** (db_env / 20.0)


def normalize_single_vo(
    src_wav: Path,
    dst_wav: Path,
    target_lufs: float = -23.2,
    sr_out: int = 48000,
) -> dict:
    """将单句配音转 48kHz 立体声，首尾 3ms/15ms 淡化（若开头 10ms >= -50dB 补 30ms 头静音），静态增益推至 -23.2 LUFS。"""
    with tempfile.TemporaryDirectory() as td:
        tmp48 = Path(td) / "vo48.wav"
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", str(src_wav), "-ar", str(sr_out), "-ac", "2", "-c:a", "pcm_s16le", str(tmp48)],
            check=True,
        )
        sr, data = read_wav_float(tmp48)
        win10 = max(1, int(sr * 0.010))
        head_rms = float(np.sqrt(np.mean(data[:win10] ** 2)))
        head_db = 20.0 * math.log10(max(head_rms, 1e-7))
        padded_head = False
        if head_db >= -50.0:
            pad = np.zeros((int(sr * 0.030), data.shape[1]), dtype=np.float64)
            data = np.vstack([pad, data])
            padded_head = True

        f_in = min(len(data) // 4, max(1, int(sr * 0.003)))
        f_out = min(len(data) // 4, max(1, int(sr * 0.015)))
        data[:f_in] *= np.linspace(0.0, 1.0, f_in)[:, None]
        data[-f_out:] *= np.linspace(1.0, 0.0, f_out)[:, None]

        pre_wav = Path(td) / "pre.wav"
        write_wav_float(pre_wav, sr, data)
        in_lufs, _ = measure_ebur128_lufs(pre_wav)
        gain_db = target_lufs - in_lufs
        g = 10.0 ** (gain_db / 20.0)
        leveled = lookahead_peak_limiter(data * g, sr, ceiling_db=-2.0)
        write_wav_float(dst_wav, sr, leveled)
        return {"in_lufs": round(in_lufs, 2), "gain_db": round(gain_db, 2), "padded_head": padded_head, "duration_s": round(len(leveled) / float(sr), 4)}


def mix_and_master_static(
    vo_timeline_wav: Path,
    vo_spans: list[tuple[float, float]],
    total_dur: float,
    out_master_wav: Path,
    bgm_path: Path | None = None,
    bgm_target_lufs: float = -27.8,
    duck_db: float = -5.0,
    ramp_frames: int = 12,
    fps: float = 30.0,
    hold_gap_sec: float = 1.50,
    master_lufs: float = -14.0,
    ceiling_db: float = -2.0,
) -> dict:
    """混合已归一配音轨与带 -5 dB 闪避的配乐轨，并用单一静态常数增益推至 -14.0 LUFS + 5ms 前视限幅器。"""
    sr = 48000
    n_tot = int(round(total_dur * sr))
    _, vo_data = read_wav_float(vo_timeline_wav)
    if len(vo_data) < n_tot:
        vo_data = np.vstack([vo_data, np.zeros((n_tot - len(vo_data), 2), dtype=np.float64)])
    else:
        vo_data = vo_data[:n_tot]

    mix = vo_data.copy()
    if bgm_path is not None and bgm_path.is_file():
        with tempfile.TemporaryDirectory() as td:
            bgm_wav = Path(td) / "bgm_loop.wav"
            subprocess.run(
                [
                    "ffmpeg", "-y", "-v", "error",
                    "-stream_loop", "-1", "-i", str(bgm_path),
                    "-t", f"{total_dur:.4f}", "-ar", str(sr), "-ac", "2", "-c:a", "pcm_s16le",
                    str(bgm_wav),
                ],
                check=True,
            )
            bgm_in_lufs, _ = measure_ebur128_lufs(bgm_wav)
            _, bgm_data = read_wav_float(bgm_wav)
            if len(bgm_data) < n_tot:
                bgm_data = np.vstack([bgm_data, np.zeros((n_tot - len(bgm_data), 2), dtype=np.float64)])
            else:
                bgm_data = bgm_data[:n_tot]
            # 先按实测响度将配乐对齐到 bgm_target_lufs（如 -27.8 LUFS，配合 -23.2 LUFS 人声）
            bgm_data *= 10.0 ** ((bgm_target_lufs - bgm_in_lufs) / 20.0)
            # 叠加旁白期 -5 dB 持续闪避包络
            duck_env = build_ducking_envelope_db(
                n_tot, sr, vo_spans, duck_db=duck_db, ramp_sec=ramp_frames / float(fps), hold_gap_sec=hold_gap_sec
            )
            bgm_data *= duck_env[:, None]
            # 首尾 1.0s / 2.6s 音乐自然淡入淡出
            fi = min(n_tot // 4, int(sr * 1.0))
            fo = min(n_tot // 3, int(sr * 2.6))
            bgm_data[:fi] *= np.linspace(0.0, 1.0, fi)[:, None]
            bgm_data[-fo:] *= np.linspace(1.0, 0.0, fo)[:, None]
            mix = mix + bgm_data

    with tempfile.TemporaryDirectory() as td2:
        raw_mix = Path(td2) / "raw_mix.wav"
        write_wav_float(raw_mix, sr, mix * 0.5)  # 先留 6dB 余量测真实积分 LUFS 防裁剪误差
        measured_half_lufs, _ = measure_ebur128_lufs(raw_mix)
        raw_lufs = measured_half_lufs + 20.0 * math.log10(2.0)
        static_gain_db = master_lufs - raw_lufs
        mastered = lookahead_peak_limiter(mix * (10.0 ** (static_gain_db / 20.0)), sr, ceiling_db=ceiling_db, lookahead_ms=5.0, release_ms=60.0)
        write_wav_float(out_master_wav, sr, mastered)
        final_lufs, final_tp = measure_ebur128_lufs(out_master_wav)
        # 若限幅压掉了 >0.25 LU 能量，做一次微小的 2nd-pass 静态补偿
        if abs(final_lufs - master_lufs) > 0.25:
            trim_db = master_lufs - final_lufs
            mastered = lookahead_peak_limiter(
                mix * (10.0 ** ((static_gain_db + trim_db) / 20.0)), sr, ceiling_db=ceiling_db, lookahead_ms=5.0, release_ms=60.0
            )
            write_wav_float(out_master_wav, sr, mastered)
            final_lufs, final_tp = measure_ebur128_lufs(out_master_wav)
            static_gain_db += trim_db

    return {
        "pre_master_lufs": round(raw_lufs, 2),
        "static_gain_db": round(static_gain_db, 2),
        "final_lufs": round(final_lufs, 2),
        "final_peak_dbfs": round(final_tp, 2),
    }


def render_cropped_caption_pill(
    text: str,
    out_png: Path,
    cx: int = 488,
    cy: int = 1468,
    max_text_w: int = 820,
    min_x: int = 44,
    max_x: int = 946,
    base_size: int = 38,
) -> tuple[int, int]:
    """仅渲染紧致胶囊小图（约 600x84 RGBA，而非 1080x1920 全幅大图），返回贴图左上坐标 (x0, y0)。"""
    dummy = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    dd = ImageDraw.Draw(dummy)
    sz = base_size
    f = load_font(FONT_HEI, sz, index=0)
    assert_no_tofu(f, text, context="caption_pill")
    bb = dd.textbbox((0, 0), text, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    while tw > max_text_w and sz > 24:
        sz -= 2
        f = load_font(FONT_HEI, sz, index=0)
        bb = dd.textbbox((0, 0), text, font=f)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]

    pad_x, pad_y = 28, 16
    x0 = max(min_x, cx - tw // 2 - pad_x)
    x1 = min(max_x, x0 + tw + pad_x * 2)
    y0 = cy - th // 2 - pad_y
    y1 = cy + th // 2 + pad_y
    # 保证宽高为偶数防 yuv420 色度半像素抖动
    w = (x1 - x0) + ((x1 - x0) % 2)
    h = (y1 - y0) + ((y1 - y0) % 2)

    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([1, 1, w - 2, h - 2], radius=12, fill=(18, 18, 16, 232), outline=(194, 185, 167, 115), width=2)
    tx = (w - tw) // 2 - bb[0]
    ty = (h - th) // 2 - bb[1]
    d.text((tx, ty), text, font=f, fill=(248, 245, 238, 255))
    img.save(out_png)
    return (x0 - (x0 % 2)), (y0 - (y0 % 2))


def mux_single_pass_bt709(
    raw_video: Path,
    master_audio_wav: Path,
    cues: list[tuple[float, float, str]],
    out_mp4: Path,
    total_dur: float,
    crf: int = 18,
    cx: int = 488,
    cy: int = 1468,
    max_x: int = 946,
) -> Path:
    """单遍完成全部小胶囊字幕叠加 + BT.709 精确取整编码 + 静态母带音轨封装（零多轮往返重编码暗沉）。"""
    with tempfile.TemporaryDirectory() as td:
        tp = Path(td)
        in_args = ["-i", str(raw_video), "-i", str(master_audio_wav)]
        fc_lines = []
        prev = "0:v"

        for idx, (st, ed, txt) in enumerate(cues):
            p_png = tp / f"pill_{idx:03d}.png"
            px, py = render_cropped_caption_pill(txt, p_png, cx=cx, cy=cy, max_x=max_x)
            in_args.extend(["-i", str(p_png)])
            nxt = f"v{idx+1}"
            fc_lines.append(f"[{prev}][{idx+2}:v]overlay={px}:{py}:enable='between(t,{st:.3f},{ed:.3f})'[{nxt}]")
            prev = nxt

        fc_lines.append(
            f"[{prev}]scale=in_color_matrix=bt709:out_color_matrix=bt709:in_range=tv:out_range=tv:"
            f"flags=accurate_rnd+full_chroma_int+full_chroma_inp,"
            f"format=yuv420p,setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709:range=tv[vfinal]"
        )
        out_mp4.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [
                "ffmpeg", "-y", "-loglevel", "error",
                *in_args,
                "-filter_complex", ";".join(fc_lines),
                "-map", "[vfinal]", "-map", "1:a",
                "-t", f"{total_dur:.3f}",
                "-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv420p",
                "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
                "-bsf:v", "h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0",
                "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "192k",
                "-movflags", "+faststart",
                str(out_mp4),
            ],
            check=True,
        )
    return out_mp4


def run_self_test() -> int:
    # 1. 字幕标点清洗与跨镜头切点吸附（正例 + 必跨切点反例）
    assert clean_caption_text("脑电帽一秒采 200 次，") == "脑电帽一秒采 200 次"
    assert clean_caption_text("怎么塞进同一个网络？") == "怎么塞进同一个网络？"
    assert clean_caption_text("信号采样——") == "信号采样——"

    raw_cues = [
        (0.20, 2.95, "第一句横跨在 2.80 秒切点上，", False),
        (2.96, 5.60, "第二句完整落在镜头二。", True),
    ]
    cuts = [2.80, 5.65]
    assert count_cut_crossings([(a, b, c) for a, b, c, _ in raw_cues], cuts) == 1, "反例构造失败：原始字幕必须跨切点"
    fixed_cues = align_captions_to_cuts(raw_cues, cuts, fps=30.0, lead_out_frames=6)
    assert count_cut_crossings(fixed_cues, cuts) == 0, f"切点吸附失败，仍跨切点: {fixed_cues}"
    assert fixed_cues[0][2] == "第一句横跨在 2.80 秒切点上"
    assert fixed_cues[1][1] <= 5.60 - (6.0 / 30.0) + 1e-3, f"句末未提前 6 帧收尾: {fixed_cues[1]}"

    # 2. <1.5s 空隙闪避保持不松开（防抽吸） vs >=1.5s 正常松开
    sr = 1000
    env_hold = build_ducking_envelope_db(6000, sr, [(0.5, 2.0), (2.9, 4.5)], duck_db=-5.0, ramp_sec=0.4, hold_gap_sec=1.5)
    mid_hold_db = 20.0 * math.log10(float(env_hold[2450]))
    assert abs(mid_hold_db - (-5.0)) < 0.05, f"<1.5s 句间空隙闪避误松开: {mid_hold_db} dB"

    env_rel = build_ducking_envelope_db(7000, sr, [(0.5, 1.5), (3.8, 5.0)], duck_db=-5.0, ramp_sec=0.4, hold_gap_sec=1.5)
    mid_rel_db = 20.0 * math.log10(float(env_rel[2650]))
    assert abs(mid_rel_db - 0.0) < 0.05, f">=1.5s 句间空隙闪避未回升: {mid_rel_db} dB"

    # 3. 静态增益 -14 LUFS 母带（验证安静段与高潮段相对电平差保持恒定 + BT.709 单遍封装校验）
    with tempfile.TemporaryDirectory() as td:
        tp = Path(td)
        sr48 = 48000
        t3 = np.arange(sr48 * 4, dtype=np.float64) / sr48
        # 前 2s 安静弦音 (-26 dBFS)，后 2s 口号强音 (-12 dBFS)，带 1 个 -0.2 dBFS 瞬态尖峰
        quiet = 0.05 * np.sin(2.0 * math.pi * 220.0 * t3[: sr48 * 2])
        loud = 0.25 * np.sin(2.0 * math.pi * 330.0 * t3[sr48 * 2 :])
        sig = np.concatenate([quiet, loud])
        sig[sr48 * 3] = 0.98  # 必触发 5ms 前视限幅的瞬态尖峰
        stereo = np.column_stack([sig, sig])
        vo_in = write_wav_float(tp / "vo_test.wav", sr48, stereo)
        master_out = tp / "master_test.wav"
        rep = mix_and_master_static(vo_in, [(2.0, 3.8)], 4.0, master_out, bgm_path=None, master_lufs=-14.0)
        assert abs(rep["final_lufs"] - (-14.0)) <= 0.45, f"静态母带响度偏离 -14 LUFS: {rep}"
        assert rep["final_peak_dbfs"] <= -1.45, f"前视限幅器未拦住 -0.2 dBFS 尖峰: {rep}"

        _, m_arr = read_wav_float(master_out)
        in_ratio_db = 20.0 * math.log10(np.sqrt(np.mean(loud[:sr48] ** 2)) / np.sqrt(np.mean(quiet[:sr48] ** 2)))
        out_ratio_db = 20.0 * math.log10(
            np.sqrt(np.mean(m_arr[sr48 * 2 : sr48 * 3, 0] ** 2)) / np.sqrt(np.mean(m_arr[:sr48, 0] ** 2))
        )
        assert abs(in_ratio_db - out_ratio_db) < 0.15, f"动态比例被破坏（疑似误做动态 AGC）: in={in_ratio_db:.2f} vs out={out_ratio_db:.2f}"

        # 验证单遍 BT.709 封装色彩元数据写入成功
        raw_v = tp / "raw.mp4"
        # 故意给输入流打上 PNG/sRGB 常见的 iec61966-2-1 传递特性，验证 mux_single_pass_bt709 能将 MP4 colr 盒与 H.264 VUI 双重收敛为 bt709
        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=#181715:s=1080x1920:r=30:d=2.0",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-color_trc", "iec61966-2-1", str(raw_v),
            ],
            check=True,
        )
        out_v = tp / "out_bt709.mp4"
        mux_single_pass_bt709(raw_v, master_out, [(0.2, 1.5, "单遍 BT.709 胶囊字幕测试")], out_v, total_dur=2.0)
        pr = json.loads(
            subprocess.check_output(
                ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=color_space,color_primaries,color_transfer", "-of", "json", str(out_v)],
                text=True,
            )
        )["streams"][0]
        assert pr.get("color_space") == "bt709" and pr.get("color_primaries") == "bt709" and pr.get("color_transfer") == "bt709", (
            f"BT.709 色彩标注缺失: {pr}"
        )

    # 4. 西文字体混排中文 .notdef 豆腐块硬拦截反例（真实事故回归：Menlo 绘中文必红）+ 自动基线混排正例
    menlo_path = "/System/Library/Fonts/Menlo.ttc"
    if Path(menlo_path).is_file():
        f_menlo = load_font(menlo_path, 20, index=0)
        f_hei = load_font(FONT_HEI, 21, index=0)
        bug_str = "facebookresearch/universal-brain · 论文拆解与复测脚本"
        caught_tofu = False
        try:
            assert_no_tofu(f_menlo, bug_str, context="outro_sub")
        except ValueError as exc:
            caught_tofu = "论文拆解" in str(exc)
        assert caught_tofu, "Menlo 渲染中文未触发 .notdef 豆腐块门禁！"

        canvas = Image.new("RGBA", (960, 120), (246, 242, 233, 255))
        cd = ImageDraw.Draw(canvas)
        draw_text_checked(cd, (0, 40), bug_str, font=f_menlo, fill=(86, 80, 72, 255), fallback_font=f_hei, align_center_box=(72, 916))

    print("PASS: cinema_master.py --self-test")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--self-test", action="store_true", help="运行离线正反例自检")
    args = ap.parse_args()
    if args.self_test:
        return run_self_test()
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
