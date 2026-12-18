"""将带动画的 GLB 或项目已有的 Three.js 场景封装成单文件离线播放器。"""
import argparse
import base64
import html
import json
import math
import os
from pathlib import Path
import subprocess
import tempfile

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("model", type=Path, help="带动画的自包含 GLB，或自定义场景的数据文件")
parser.add_argument("output", type=Path, help="输出 HTML")
parser.add_argument("--deps", required=True, type=Path, help="包含 three、esbuild 的 node_modules")
parser.add_argument("--scene", type=Path, default=Path(__file__).resolve().parents[1] / "assets/glb-player.js")
parser.add_argument("--duration", required=True, type=float)
parser.add_argument("--title", required=True)
parser.add_argument("--chapters", type=Path, help='UTF-8 JSON，如 [[0,"展开"],[2,"落位"]]')
args = parser.parse_args()
if not math.isfinite(args.duration) or args.duration <= 0:
    parser.error("时长须为正数")
chapters = json.loads(args.chapters.read_text()) if args.chapters else []
last = -1
buttons = []
for t, label in chapters:
    if not (last < t <= args.duration and t >= 0 and isinstance(label, str) and label.strip()):
        parser.error("章节须按时间递增，包含名称，并在片长范围内")
    last = t
    buttons.append(f'<button data-t="{t}">{html.escape(label)}</button>')
deps = args.deps.resolve()
with tempfile.TemporaryDirectory() as tmp:
    js = Path(tmp) / "scene.js"
    subprocess.run([deps / ".bin/esbuild", args.scene.resolve(), "--bundle", "--minify", "--format=iife",
                    "--loader:.wasm=binary", f"--outfile={js}"], check=True,
                   env={**os.environ, "NODE_PATH": str(deps)})
    bundle = js.read_text().replace("</script", r"<\/script")
data = base64.b64encode(args.model.read_bytes()).decode()
title = html.escape(args.title)
page = f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title>
<style>*{{box-sizing:border-box}}body{{margin:0;background:#edf0eb;color:#243e32;font:16px system-ui,sans-serif}}
main{{max-width:1440px;margin:auto;background:#fafbf7}}canvas{{width:100%;display:block;touch-action:none}}nav{{display:flex;align-items:center;gap:.6em;flex-wrap:wrap;padding:1em}}
button{{border:1px solid #b3c3b6;background:#fff;color:inherit;padding:.45em .8em;border-radius:.35em;cursor:pointer}}input{{flex:1;min-width:10em;accent-color:#426d55}}</style>
<main><canvas></canvas><nav><button id="play">播放</button><input id="seek" type="range" min="0" max="{args.duration}" step="0.01" value="0" aria-label="时间轴">
{''.join(buttons)}<button id="reset">复位视角</button><small>拖动旋转 · 滚轮缩放</small></nav><output id="msg"></output></main>
<script id="data" type="application/octet-stream">{data}</script><script>{bundle}</script></html>"""
args.output.parent.mkdir(parents=True, exist_ok=True)
args.output.write_text(page, encoding="utf-8")
