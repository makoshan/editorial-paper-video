# editorial-paper-video

一套把「AI 做专业视频」变成**可复现软件发布**的 Agent Skill 与工程脚本集（v1.7.1，融合 **Code2Video** 三智能体代码教学闭环、**CodeVideoModel** 代码代理驱动 MiniMax-H3 范式与人体视觉去血肉硬门禁）。

[![Watch 75s 1080p Intro Video (v1.6.6 Release)](assets/hero-6frames.jpg)](https://github.com/makoshan/editorial-paper-video/releases/tag/v1.6.6)
> **点击上图观看 75 秒 1080p 官方介绍视频（[Release v1.6.6](https://github.com/makoshan/editorial-paper-video/releases/tag/v1.6.6)）** — 由本 Skill 自身的 `cinema_master.py`（`-14.0 LUFS / BT.709`）与 `film_gate.py`（快动帧 `13.7%` / 空屏 `0.000s`）全绿产出。

### 一套 Skill，三种高频用法
1. **做小红书 / B 站专业视频**：自动适配 16:9 / 9:16、平台封面分流与 `-14 / -16 LUFS` 双响度，对外输出高质感内容；
2. **用视频总结 AI 回复**：AI 干完复杂任务或长回复后，自动生成 30–60 秒可视化汇报视频，告别硬啃长段 Markdown；
3. **学新知识 / 啃晦涩论文**：呼应 Karpathy 的 3Blue1Brown 动效理解范式，把英文论文与复杂机理拆成直观动态推导视频。

核心理念：
- **本地无限改版 × 按需云端升舱**：草稿与迭代用本地 GPU（MiniMax H3 + Qwen3-TTS + ACE-Step + Whisper）零 API 费反复打磨；定稿高光镜头可按需切换商业视频 API（如 Seedance）。
- **AI 负责数据选题与工程门禁，人负责原创与心思**：不要指望 AI 自动一键产出好视频；把踩过的坑写成确定性脚本门禁，把精力留给一手拆解与原创表达。

## 目录结构

- `SKILL.md` — 主视频生产 Agent Skill（兼容 Claude Code / Codex / Antigravity）
- `skills/english-to-chinese-media-pack/SKILL.md` — 姐妹 Skill：把任意英文播客/访谈/论文 PDF **一源三发**转为「中文精剪文字稿（+可选克隆播客）+ 中文深度博客（图版与 Gwern 脚注）+ 中文精讲视频」
- `skills/product-render/` — Blender Cycles + `kicad-cli` 硬件与 PCB 影棚级渲染 Skill（含 `studio.py`、`pcb_render.py`、`pcb3d_export.py`、`compare.py` 与 `setup.sh`：正交俯视/斜视/微距、暗底托盘与近白无缝光棚、缎面沉金/哑光芯片材质、过曝门禁与量化对色）
- `skills/mechanical-assembly-animation/` — 真实 CAD / Blender 3D 机械爆炸与装回动画 Skill（含 `build_player.py`、`render_video.py`、`glb-player.js`：输出离线可拖动 3D HTML 播放器与同镜头 H.264 MP4）
- `scripts/fetch_ref_clip.py` — 自动拉取参考片前 12 秒并生成 4×3 拉片联系表
- `scripts/prep_paper_assets.py` — 白底论文/教材线稿乘法融纸与底色校准
- `scripts/splice_h3_cinema.py` — 16mm 本地 H3 胶片 × 代码动效混剪与透明字幕叠加
- `scripts/multi_node_h3.py` — 双机 GPU 动态抢单并发调度器（Windows RTX 5070 Ti + DGX Spark GB10 同时跑 MiniMax H3 4-step Turbo，内置 GPU 礼让预检、防血肉/防人物硬门禁与远端临时产物自动清理）
- `scripts/cinema_master.py` — `-14 LUFS` 静态闪避母带 + 单遍紧裁 `BT.709` 锁色 + 切点对齐 + `.notdef` 防豆腐块（内置 `--self-test`）
- `scripts/film_gate.py` — 运动帧占比 / 空屏 / AI slop 蓝紫占比自动化量化门禁
- `scripts/make_cover_editorial_riso.py` — 暖纸出版 × 孔版像素（Editorial Riso）16:9 / 4:3 双封面生成器
- `templates/` — Manim 暖纸主题基类与并行增量渲染模板
- `demo/index.html` — 离线可打开的纯经验与成片样例演示页

### 配套 Skill 实测产出效果

| `product-render`：Blender 暗底托盘 × 哑光黑金 PCB | `product-render`：浅灰无缝光棚 × 柔和接触阴影 |
| :---: | :---: |
| ![Blender Cycles 暗底托盘 PCB 渲染](assets/skill-product-render-dark.jpg) | ![Blender Cycles 浅灰无缝光棚 PCB 渲染](assets/skill-product-render-light.jpg) |

| `mechanical-assembly-animation`：透明壳与双板 3D 爆炸装配 | `english-to-chinese-media-pack`：英文一源三发（双语周刊 + 克隆播客） |
| :---: | :---: |
| ![3D 机械爆炸装配动画效果](assets/skill-assembly-exploded.jpg) | ![英文一源三发双语周刊与中文播客效果](assets/skill-media-pack-weekly.png) |

## 六条实打实的踩坑经验（已固化进脚本）

1. **小红书封面分流**：实测多栏参数 Riso 报纸卡在小红书竖屏同日掉量 `3.3×`、掉赞 `14×` → B 站留 16:9 报纸风，小红书死守 `3:4` 满幅单焦点实拍首图（主体 ≥75%、≤10 字）。
2. **逐镜抽帧防漏检**：单句拆 `0.45 + 0.55` 两镜时，按句中点 `0.50` 抽帧 100% 漏检前半镜错配 → 强制全片每个独立镜头中点出 `all_shots_sheet` 联系表。
3. **禁整轨动态 `loudnorm`**：动态 `loudnorm` 会抬吵前奏并压扁首字瞬态 ~5 dB → 改单句 `-23.2 LUFS` 静态定标 + 配乐 `-34.5 LUFS` 连续闪避 `-7.5 dB`（换音轨 `-c:v copy` 仅 12 秒）。
4. **多音字别信 Whisper**：Whisper 对 `重戴(chóng)` / `重(zhòng)` 都输出「重」→ 送 TTS 前过发音词典替喂同音单音字（字幕保持原字）+ 审 WAV 首尾 10ms。
5. **AI 底片防穿帮**：PyMuPDF 矢量无损去字再喂图生视频；空手动作必加 `strictly EMPTY BARE FINGERS, NO pen`；叠引线底片锁 `static camera`（代码层运镜，漂移 ≤3px）。
6. **本地显存共存 + 色彩/缺字门禁**：ComfyUI ↔ Qwen3-TTS 切换调 `POST $COMFYUI_URL/free` 释显存（不杀进程）；单遍紧裁叠字双锁 `BT.709`；`.notdef` 位图指纹拦截西文字体缺中文豆腐块。

## 6 大视频风格矩阵（按题材分流，不是单一 AI 抽卡画风）

![Four sample video styles produced by this workflow](assets/samples-2x2.jpg)
> 同一套工程管线跨题材产出样例：硬件内部结构拆解（9:16 竖屏）、Editorial Riso 16mm 访谈精讲、3Blue1Brown 连续波形推演、3D CAD 装配与实机混剪。

| 风格 | 视觉语言与质感 | 典型引擎 / 管线 | 适用场景 |
|---|---|---|---|
| **01 · 暖纸本学术纪录片 × 16mm 胶片**（主力） | 暖宣纸 `#F6F2E9` 工程细格 + 铜版插画 + 1970s 16mm 颗粒暗角 + 3b1b 连续推演 | `editorial-paper-video`（MiniMax H3 + Manim/Remotion + `cinema_master`） | 论文精讲、硬件/专利拆解、大牛访谈 |
| **02 · 纯 3Blue1Brown 数学/物理推演** | 实时连续波形、方程演化、信号级联与动态柱状图 | `manim-explainer`（ManimCE + 离线克隆配音） | 呼应 Karpathy 范式，啃晦涩英文论文与算法原理 |
| **03 · Apple 风格单色工程红线动效** | 极简黑白单色尺寸图，线条自绘入场 → 拉远 → 图层爆炸（~10s） | `dimensional-drawing-motion` | 硬件/UI 规格解剖、产品片头 |
| **04 · 真实 CAD 3D 机械装配动画** | 基于真实 3D 模型从爆炸态逐步装回，展示插接、穿壳与剖面 | `mechanical-assembly-animation` + Blender 写实渲染 | 开源硬件装配演示、结构卖点展示 |
| **05 · 科研总装图进展汇报视频** | STE 分区总装图 + 3D 图表 + 同源网页播放器 | `progress-video` | 每次 AI 工作完/实验结束后的 30–60 秒可视化总结汇报 |
| **06 · 实拍快剪 & 剧情动画混剪** | ① 9:16 App/硬件录屏去死时间快剪；② 静态分镜 → 本地草稿 → Seedance 终版 | `xhs-demo-cut` / `agentic-video-factory` | App 功能演示、线下聚会实录、IP 剧情短片 |

## 架构分工与每个组件到底干什么用

```mermaid
flowchart LR
  A["1. 选题与拉片<br/>fetch_ref_clip.py"] --> B["2. 量子位口播 + 配音<br/>Qwen3-TTS / 付费API"]
  B --> C["3. 词级锁帧<br/>Whisper + 前置词典"]
  A --> D["4. 无字底片 + 配乐<br/>ComfyUI (H3/ACE) / Seedance"]
  C --> E["5. 3b1b动效 + 母带<br/>Manim/Remotion + cinema_master"]
  D --> E
  E --> F["6. 量化门禁交付<br/>film_gate + 逐镜抽帧"]
```

| 组件 / 概念 | 它到底干什么用？ | 为什么选它（实测原因） | 怎么换成别的方案（不锁死） |
|---|---|---|---|
| **`fetch_ref_clip.py`** | **拉片学运镜**：自动搜标杆片，只切前 12 秒出 `4×3` 联系表 + 算切镜秒数（`scene>0.30`） | 不给参考直接让 AI 盲渲，99% 会做成静态贴图 PPT；先看联系表学别人节奏再出 12s 样片最稳 | 也可手动丢任意 12s 本地参考视频进 FFmpeg 抽联系表 |
| **量子位活人感稿件** | **去 AI 味写口播**：把晦涩论文翻成短句、反差体感和人话 | 避免 AI 写「不是 X 而是 Y / 三条启示」八股；参考「量子位」写法 + `humanizer-zh` 观众才听得下去 | 可替换为你自己偏好的专栏/UP 主文风样本 |
| **`Qwen3-TTS-1.7B`** | **配音与音色克隆**：生成 48kHz 单句口播 WAV（支持个人/双人跨语种克隆） | 1.7B 本地飞快跑、中英混读自然、按句缓存改一词零成本，完美支持「无限改版」 | 配音层完全解耦，随时可换 **ElevenLabs / 豆包 / 阿里云 / MiniMax / Gemini TTS** |
| **`Whisper` + 前置词典** | **锁字幕时间轴 + 根治多音字**：词典事前防读错，ASR 事后对齐词级秒数与捉吞字 | 所有输出汉字的 ASR 都查不出多音字（会把读错的 `zhòng 戴` 纠偏成「重戴」），必须前置替单音字 | 纯中文项目可把 Whisper 无缝换为 **FunASR / SenseVoice / Qwen3-ForcedAligner** |
| **关键帧 / 首帧静态图** | **先锁画面再拍视频**：决定成片长什么样，绝不拿视频 API 盲抽首帧 | ① 论文/硬件用 PyMuPDF 去字真图；② **Codex `image_gen`（`codex exec -i`）** 擅长多参考图锁角色定妆照与构图；③ **Nano Banana（Gemini 生图）** 擅长复古铜版插画与高审美主视觉 | 按题材任选，锁定首帧后再喂 I2V（注意：Seedream 是生图，Seedance 才是视频） |
| **`ComfyUI` + `16mm H3`** | **无头 GPU 推理微服务**：把锁定首帧拍活成 4–5 秒无字 16mm 复古底片 + 24s 配乐 | 全程云端 API 反复抽卡非常烧钱；先本地 H3 零费用无限改版，只调 5 个 HTTP 接口（含 `/free` 释显存），文字全交代码层 | 定稿高光镜头需要拔高上限，或无本地 GPU 时，无缝切 **Seedance（火山引擎/抖音 API）** |
| **`cinema_master` + `film_gate`** | **音画母带与质量闸门**：`-14 LUFS` 静态闪避、单遍锁 `BT.709`、拦截空屏与 PPT 感 | 避开动态 `loudnorm` 压扁人声 ~5 dB、PNG 叠字偏色、西文字体中文豆腐块等高频翻车 | 纯 Python + FFmpeg 零绑定，任何视频项目都能直接单独拿去跑体检 |

## Code-as-Video 演进（v1.7.1 融合 Code2Video + CodeVideoModel + 自建零版权底片库）

![23 original zero-human bioelectric stock animations generated on local MiniMax H3](assets/original-h3-stock-all23.jpg)
> 本地 DGX Spark MiniMax H3 实测产出的 **23 条原创无字零人物科教动画底片**（`t=2.5s` 实帧全览，全部通过代码级防血肉/防人物硬门禁）：覆盖离子通道、肌电手环脉冲、髓鞘跳跃传导、突触囊泡释放、电压门控三态失活、RC 膜电路、空间常数衰减、钠钾泵、频率编码、差分降噪、水合壳滤器、电极-皮肤 RC 阻抗、20–450 Hz 滤波漏斗、MUAP 叠加、16 路环形热力图、5mm 跨佩戴偏移、双极双向传播、EEG 频带棱镜与 24-bit vs 12-bit ADC 量化对比。
> 完整 **68 支零人物纯动画素材库**（23 条原创 H3 + 39 支精选课程纯动画 + 6 条 16mm 空镜 + 离线交互仿真器）已独立开源至 **[makoshan/bioelectric-video-stock](https://github.com/makoshan/bioelectric-video-stock)**。

吸收 [showlab/Code2Video](https://github.com/showlab/Code2Video)（ICML 2026）与 [code-video-model/CodeVideoModel](https://github.com/code-video-model/CodeVideoModel) 的核心范式，将「代码做视频」沉淀为三条可执行规则（详见 `SKILL.md` 第 12 节）：
1. **三智能体代码闭环（`Planner → Coder → Critic`）**：公式、电路与交互原理全部交由 Manim / HTML Canvas / SVG / Three.js 代码生成，并由视觉 Critic 按 Structure / Style / Quality 三维度抽帧反馈自动修代码。
2. **代码几何代理 + 参考图定妆 → `MiniMax-H3` 物理升维**：用 Three.js / HTML 导出 100% 精确控运镜的代理视频，抽首帧经生图锁死风格与零文字构图，最后交本地 `MiniMax-H3` 拍活电影级材质动态。
3. **四类自建零版权混合媒材素材库**：按题材混剪「桌面水彩剪纸定格」「黑白高反差钢笔漫画」「扁平手绘水粉动效」「白底交互仿真 + 公共领域 16mm 科普老片」，每 `3–5s` 推进一次视觉状态。

## 博客与长文如何配图？（同纸同墨 · 十派变奏 · 两段式零错字）

![Wellcome multi-school archival scientific plates showcase](assets/plates-showcase.jpg)
> 实测四连变奏图版样例（铜版解剖与波形 / Marey 暗底熏烟纸记纹鼓 / 德式无框弧排 / 红黑图数核对账本）：生图模型只出零文字原生底图，中文与数据标注全部由确定性 SVG 叠加，彻底告别 AI 错别字。

给长文或周刊配图最怕两件事：① AI 生图把中文字画花；② 整篇文章配图全是同一个模子。本套流程采用经实测验证的四步法：

1. **按内容路由 10 大历史科学画派（防「一个调」）**：力学/结构用 Harvey 雕刻排线、信号流用卡哈尔钢笔手稿、横断面用德式无框弧排、器件横评用 18 世纪器械标本页、波形频谱用 Marey 深炭黑熏烟纸记纹鼓、连续动作用 Muybridge 暗底九宫格——**相邻两图绝不用同画派、同骨架**。
2. **两段式零错字管线**：生图模型**只出零文字原生底图** → ImageMagick 去透明黑底并线性融纸到暖纸底色（`#f8f5ec`）→ 叠加同源复古 SVG 标注（羽状箭、弧排文字、花体 `Fig.`）→ `rsvg-convert --width=2460` 导 3× Retina PNG。
3. **一鱼两吃复用视频静止帧**：从配套原理视频中抽静止帧、裁掉底部字幕条、用 `magick -fuzz 3% -fill '#f8f5ec' -opaque '#ffffff'` 融入暖纸底。
4. **逐张肉眼抽检**：上线前逐张检查无黑底、无白纸块、无字叠线。

## 快速自检

```bash
python3 scripts/cinema_master.py --self-test
```

## License

MIT
