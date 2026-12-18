"""暖纸本学术纪录片风（Editorial Paper Video）可复用 ManimCE 主题模块。

用法：拷入视频工程根目录，在 scenes.py 中：
    from editorial_theme import (
        C_PAPER, C_INK, C_MUTED, C_VERMILION, C_TEAL, C_RULE,
        serif, sans, paper_grid, editorial_header, editorial_note,
        archival_plate, paper_plate, spec_col, EditorialPaperScene,
    )
"""

from __future__ import annotations

from contextlib import contextmanager
import json
from pathlib import Path

import numpy as np
from manim import (
    DOWN,
    LEFT,
    RIGHT,
    Group,
    ImageMobject,
    Line,
    Rectangle,
    Text,
    VGroup,
)

from explainer.narration import NarratedMovingCameraScene
from explainer.visuals import fit_width

# v2bio 暖纸本学术出版色板（零荧光、零暗黑霓虹）
C_PAPER = "#F6F2E9"
C_PAPER_DARK = "#EDE7D9"
C_GRID = "#E3DCCD"
C_RULE = "#C2B9A7"
C_INK = "#1C1B18"
C_MUTED = "#6B6559"
C_VERMILION = "#A83226"
C_TEAL = "#24594C"
C_OCHRE = "#9A6B2F"

FONT_SERIF = "Adobe Song Std"
FONT_SANS = "PingFang SC"


def serif(text: str, size: int = 30, color: str = C_INK, weight: str = "NORMAL") -> Text:
    return Text(text, font=FONT_SERIF, font_size=size, color=color, weight=weight)


def sans(text: str, size: int = 20, color: str = C_INK, weight: str = "NORMAL") -> Text:
    return Text(text, font=FONT_SANS, font_size=size, color=color, weight=weight)


def paper_grid(step: float = 0.85, opacity: float = 0.40) -> VGroup:
    """极淡纸本工程坐标细网，保留纸张质感。"""
    g = VGroup()
    for x in np.arange(-6.8, 6.81, step):
        g.add(Line([x, -3.7, 0], [x, 3.7, 0], stroke_color=C_GRID, stroke_width=0.65, stroke_opacity=opacity))
    for y in np.arange(-3.4, 3.41, step):
        g.add(Line([-7.0, y, 0], [7.0, y, 0], stroke_color=C_GRID, stroke_width=0.65, stroke_opacity=opacity))
    return g


def editorial_header(plate_no: str, title: str, right_meta: str) -> VGroup:
    """期刊页眉：朱红小号编号 + 衬线标题 + 细横线，零深色 PPT 顶栏。"""
    p = sans(plate_no, size=15, color=C_VERMILION, weight="BOLD")
    t = serif(title, size=24, color=C_INK, weight="BOLD")
    left_grp = VGroup(p, t).arrange(RIGHT, buff=0.24, aligned_edge=DOWN)
    left_grp.move_to([-6.35 + left_grp.width / 2, 3.48, 0])
    r = sans(right_meta, size=15, color=C_MUTED)
    r.move_to([6.35 - r.width / 2, 3.46, 0])
    rule = Line([-6.4, 3.16, 0], [6.4, 3.16, 0], stroke_color=C_RULE, stroke_width=1.1)
    return VGroup(left_grp, r, rule)


def editorial_note(title: str, body: str, width: float = 4.6, accent: str = C_TEAL, tag: str = "") -> VGroup:
    """纯出版规格条目：细顶线 + 可选小号眉标 + 字重层级，彻底零左竖装饰条。"""
    top_rule = Line([0, 0, 0], [width, 0, 0], stroke_color=C_RULE, stroke_width=1.0)
    parts = []
    if tag:
        parts.append(sans(tag, size=13, color=accent, weight="BOLD"))
    t = sans(title, size=21, color=C_INK, weight="BOLD")
    b = sans(body, size=16, color=C_MUTED)
    fit_width(t, width)
    fit_width(b, width)
    parts.extend([t, b])
    txt = VGroup(*parts).arrange(DOWN, aligned_edge=LEFT, buff=0.09)
    txt.next_to(top_rule, DOWN, buff=0.14, aligned_edge=LEFT)
    return VGroup(top_rule, txt)


def spec_col(tag: str, big: str, desc: str, width: float = 3.7, accent: str = C_INK) -> VGroup:
    """三线出版大数字列：细顶线 + 眉标 + 衬线大数字 + 灰褐说明。"""
    top_r = Line([0, 0, 0], [width, 0, 0], stroke_color=accent, stroke_width=1.6)
    tg = sans(tag, size=13, color=accent, weight="BOLD")
    bg = serif(big, size=56, color=accent, weight="BOLD")
    ds = sans(desc, size=16, color=C_MUTED)
    fit_width(ds, width)
    body = VGroup(tg, bg, ds).arrange(DOWN, aligned_edge=LEFT, buff=0.14)
    body.next_to(top_r, DOWN, buff=0.18, aligned_edge=LEFT)
    return VGroup(top_r, body)


def archival_plate(path: Path, max_w: float = 11.0, max_h: float = 5.4, caption: str = "") -> Group:
    """档案照片或期刊图版装裱：米白薄纸边 + 极淡投影。图版自带图注时 caption 留空。"""
    img = ImageMobject(str(path))
    img.scale_to_fit_width(max_w)
    if img.height > max_h:
        img.scale_to_fit_height(max_h)
    pad = 0.12
    shadow = Rectangle(
        width=img.width + pad * 2,
        height=img.height + pad * 2,
        stroke_width=0,
        fill_color="#8C8375",
        fill_opacity=0.20,
    ).move_to([0.07, -0.07, 0])
    mount = Rectangle(
        width=img.width + pad * 2,
        height=img.height + pad * 2,
        stroke_color=C_RULE,
        stroke_width=1.1,
        fill_color="#FAF7F0",
        fill_opacity=1.0,
    )
    img.move_to(mount.get_center())
    if not caption:
        return Group(shadow, mount, img)
    cap = sans(caption, size=15, color=C_MUTED)
    fit_width(cap, mount.width)
    cap.next_to(mount, DOWN, buff=0.14)
    return Group(shadow, mount, img, cap)


def paper_plate(path: Path, max_w: float, max_h: float, caption: str = "") -> Group:
    """已做乘法融纸的无边框插画/线稿，直接印在暖纸面上。"""
    img = ImageMobject(str(path))
    img.scale_to_fit_width(max_w)
    if img.height > max_h:
        img.scale_to_fit_height(max_h)
    if not caption:
        return Group(img)
    cap = sans(caption, size=15, color=C_MUTED)
    fit_width(cap, max(img.width, 6.0))
    cap.next_to(img, DOWN, buff=0.14)
    return Group(img, cap)


def hud_top_band(text: str) -> tuple[Rectangle, Text]:
    """全屏实拍专用：电影纪录片极简墨色半透明顶带 + 暖米白细字。"""
    scrim = Rectangle(width=14.6, height=0.86, stroke_width=0, fill_color="#1C1B18", fill_opacity=0.80).move_to([0, 3.57, 0])
    lbl = sans(text, size=18, color="#F6F2E9", weight="MEDIUM").move_to([0, 3.57, 0])
    fit_width(lbl, 13.4)
    return scrim, lbl


class EditorialPaperScene(NarratedMovingCameraScene):
    """暖纸出版风场景基类：内置电影墨底暖米白字幕带与时间线导出。"""

    burn_captions = True
    caption_y = -3.22
    caption_size = 24
    caption_max_chars = 26
    caption_max_width = 12.2
    is_transparent_hud = False
    spec_path: Path | None = None
    project_root: Path | None = None

    def setup(self):
        super().setup()
        if not self.is_transparent_hud:
            self.camera.background_color = C_PAPER
        self.line_timings: list[dict] = []
        root = self.project_root or Path.cwd()
        sp = self.spec_path or (root / "spec.json")
        self._lines = {item["id"]: item for item in json.loads(sp.read_text(encoding="utf-8"))["lines"]}

    def caption_mobject(self, text: str) -> VGroup:
        t = Text(text, font=FONT_SANS, font_size=self.caption_size, weight="MEDIUM", color="#F7F4EC")
        if t.width > self.caption_max_width:
            t.scale_to_fit_width(self.caption_max_width)
        bg = Rectangle(
            width=t.width + 0.56,
            height=t.height + 0.24,
            stroke_width=0,
            fill_color="#1C1B18",
            fill_opacity=0.86,
        )
        t.move_to(bg.get_center())
        return VGroup(bg, t).move_to([0, self.caption_y, 0])

    @contextmanager
    def say(self, sid: str):
        item = self._lines[sid]
        t0 = float(self.renderer.time)
        with self.voice(item["spoken"], caption=item.get("caption")):
            yield
        t1 = float(self.renderer.time)
        self.line_timings.append(
            {
                "id": sid,
                "start": round(t0, 3),
                "end": round(t1, 3),
                "caption": item.get("caption", item["spoken"]),
            }
        )

    def tear_down(self):
        super().tear_down()
        root = self.project_root or Path.cwd()
        out = root / "build" / "timings" / f"{type(self).__name__}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(self.line_timings, ensure_ascii=False, indent=2), encoding="utf-8")
