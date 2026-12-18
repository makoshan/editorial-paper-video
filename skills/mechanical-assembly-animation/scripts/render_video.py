# /// script
# requires-python = ">=3.9"
# dependencies = ["playwright>=1.45,<2"]
# ///
"""在本地逐帧采样交互播放器，生成同镜头 H.264 视频。"""
import argparse
import base64
import json
import math
import platform
from pathlib import Path
import subprocess
import tempfile
from playwright.sync_api import sync_playwright

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("html", type=Path)
parser.add_argument("output", type=Path)
parser.add_argument("--fps", type=int, default=20)
parser.add_argument("--chrome", help="可选，本机 Chrome / Chromium 的可执行文件")
args = parser.parse_args()
if args.fps <= 0 or args.output.suffix.lower() != ".mp4":
    parser.error("请给出正整数帧率和 .mp4 输出路径")
args.output.parent.mkdir(exist_ok=True, parents=True)
with tempfile.TemporaryDirectory(dir=args.output.parent) as tmp, sync_playwright() as pw:
    flags = ["--use-angle=metal", "--enable-gpu", "--ignore-gpu-blocklist"] if platform.system() == "Darwin" else []
    browser = pw.chromium.launch(executable_path=args.chrome, channel=None if args.chrome else "chrome", args=flags)
    # 断网打开成品，确保整个回放只使用封装进文件的资源。
    page = browser.new_page(offline=True)
    page.goto(args.html.resolve().as_uri())
    page.wait_for_function("window.ready === true || !!window.failed", timeout=60000)
    error = page.evaluate("window.failed || null")
    if error:
        raise ValueError(error)
    duration = float(page.locator("#seek").get_attribute("max"))
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError("时间轴长度无效")
    frames = max(1, math.ceil(duration * args.fps))
    sample = """async t => {
        await window.seek(t);
        return document.querySelector('canvas').toDataURL('image/jpeg', 0.93).split(',')[1];
    }"""
    # 从结尾倒拖回开头应得到同一帧，能查出累加位移或不可逆的隐藏状态。
    first = page.evaluate(sample, 0)
    page.evaluate(sample, duration)
    if first != page.evaluate(sample, 0):
        raise ValueError("倒拖复测失败：回到零秒后画面与首帧不同")
    movie = Path(tmp) / "animation.mp4"
    with subprocess.Popen(["ffmpeg","-loglevel","error","-f","image2pipe","-framerate",str(args.fps),
            "-vcodec","mjpeg","-i","pipe:0","-an","-vf","scale=in_range=full:out_range=limited,format=yuv420p",
            "-c:v","libx264","-pix_fmt","yuv420p","-color_range","tv",
            "-preset","veryfast","-crf","18","-movflags","+faststart",str(movie)],stdin=subprocess.PIPE) as enc:
        try:
            for i in range(frames):
                # 末帧显示装完的姿态，避免刚到位就被截断。
                t = duration if i == frames-1 else i / args.fps
                enc.stdin.write(base64.b64decode(page.evaluate(sample,t),validate=True))
        finally:
            enc.stdin.close()
        if enc.wait():
            raise RuntimeError("ffmpeg 编码失败")
    browser.close()
    info = json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0",
        "-count_frames","-show_entries","stream=nb_read_frames,width,height,codec_name,pix_fmt,duration","-of","json",str(movie)]))["streams"][0]
    if (int(info["nb_read_frames"]) != frames or info["codec_name"] != "h264"
            or info["pix_fmt"] != "yuv420p" or abs(float(info["duration"]) - frames / args.fps) > .001):
        raise ValueError(f"成片复核失败 {info}")
    movie.replace(args.output)
    print(f"{args.output}  {frames} 帧  {info['duration']} 秒  {info['width']}×{info['height']}")
