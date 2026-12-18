---
name: mechanical-assembly-animation
description: 用真实 CAD 或已有交互场景制作机械装配动画，从爆炸状态逐步装回，展示插接、穿壳、固定和接触面，并导出可拖动的离线 3D 与同镜头 MP4。适用于用户要求看装配顺序、接口剖面或复用已有装配视频流程时。
---

# 机械装配动画

兼容 Claude Code（`/mechanical-assembly-animation`）、Codex（`$mechanical-assembly-animation`）与 Antigravity，共用本目录下的脚本。

先确定观众看完要能回答的问题。例如排线在哪一步插、金手指朝哪边、穿带后还能否操作卡扣。沿用用户确认的装配稿、镜头和零件名称。

## 从装配件到镜头

1. **核对版本与数量。** 以本次指定的实物、装配模型、板文件和连接器资料核对方向、孔位、可选件及数量。分别记录单侧与整机、孔数与实装数。一体成型件作为一个零件运动。有冲突时在项目记录里标明用了哪版。
2. **在最终装配坐标中做动画。** 保留原点、单位、装配树和重复件实例。静态 STEP 可按零件导出网格，在 Blender 为实际安装动作打关键帧，最后一个姿态与源 CAD 重合。上一件装完后保持到片尾。导出为一条含所有运动节点的 GLB 动画，嵌入贴图。若已有场景能按时间直接绘制，沿用其网格、镜头和轨迹，使用下方自定义入口。
3. **按真实装入路径排时序。** 对每一步记下起始位、入口、到位面和操作空间。硬件沿安装轴运动，织带用移动的前缘表现穿孔，软排线用变化的中心线表现弯折。手上只有终态或浅插位证据时，从已知姿态开始演示并在镜头内标明。力、回弹和锁紧效果只有实测后才能标作已验证。
4. **让观众看清接合处。** 开头交代爆炸状态；插接时用剖视保留入口、触点和止挡；结尾回到完整接触面，让人能数件和辨认朝向。剖切件是完整外壳的另一个显示状态。需要剖视切换、局部镜头或标签时，用自定义场景，将标注与模型一起绘入主画布，确保导出的视频也看得到。

## 生成播放器和视频

脚本相对本技能目录使用。封装需要 Python 3、Node 和装有 `three`、`esbuild` 的 `node_modules`。优先复用项目依赖；空项目可用 `npm install --prefix ./animation-tools three esbuild`，将 `--deps` 指向其 `node_modules`。录制需要本机 Chrome、ffmpeg、ffprobe 和 Python Playwright。下面的 uv 命令会给脚本准备独立环境。

```sh
S=./skills/mechanical-assembly-animation
python3 "$S/scripts/make_demo.py" demo
python3 "$S/scripts/build_player.py" demo/demo.glb demo/装配.html \
  --deps ./animation-tools/node_modules --duration 2 --title '导轨装配' --chapters demo/chapters.json
uv run --script "$S/scripts/render_video.py" demo/装配.html demo/装配.mp4 --fps 20
```

替换 GLB、标题、片长和章节即可制作新项目。章节文件形如 `[[0,"爆炸状态"],[3,"沿导轨装入"]]`，时间单位为秒。通用播放器按整段运动取景，支持旋转、缩放、拖动和按章节跳转。

已有定制镜头时，将封装命令的第一个参数换成项目网格包，增加 `--scene 装配播放.js`。场景从 `#data` 读取 Base64 数据，自行绑定 `#play`、`#seek`、`#reset`、`[data-t]` 控件。加载完设置 `window.ready=true`，失败写 `window.failed`。实现 `window.seek(秒)` 从绝对时刻重建姿态、镜头、字幕，并把完整画面画到首个 canvas；如有异步绘制，让它返回绘制完成的 Promise。画布宽高用偶数。

## 交付前复看

录制器断网打开 HTML，比较首帧与从结尾倒拖后的首帧，再逐帧导出并复核 H.264、帧数、片长和像素格式。另看爆炸、插入中、到位、合拢四种画面，核对是否能从画面直接回答开头的问题。交互版点章节、旋转后复位；核对一次实际零件数。交付 HTML 和 MP4，指出演示中仍待试装的动作。

