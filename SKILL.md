---
name: editorial-paper-video
version: 1.7.0
description: 制作「暖纸本学术纪录片风格（Editorial / Vox × 复古科学期刊）」的论文精讲与社区宣传视频（横竖屏 1080p30，兼容 B 站 / 小红书 / X）。包含自动检索 YouTube/B 站参考片与 12 秒拉片三步蒸馏闭环（防 PPT 味）、12s Demo 先行与 SRT 逐词卡点分工、暖纸色板与去 AI 味视觉铁律、白底论文图乘法融纸脚本、19 世纪铜版科学插画 Prompt 规范、MiniMax H3 × 3b1b 暗房混剪、单遍紧裁胶囊 BT.709 与静态 -14 LUFS 闪避母带引擎（cinema_master.py）、自动化门禁（film_gate.py）与参数化双封面生成。当用户要把论文、教材插图、技术周刊或深度文章做成高质感学术精讲视频、复古纸本风科普视频或自动找参考片拉片进化视频风格时使用。
---

# 暖纸本学术纪录片论文视频（Editorial Paper Video · 1.6）

本技能沉淀自 Saponas et al. (CHI 2008)、Carlo J. De Luca (1997) 与 EEG Glasses V4 胶片版实打成片，建立在 `manim-explainer` 运行时之上，专门解决技术讲解视频常见的「暗黑霓虹圆角框 + 左竖彩条 + 静态贴图翻页 PPT 味」问题。

## 0 · 反 PPT 铁律：自动拉片 + 12s Demo 先行 + 三步蒸馏闭环（1.1 核心升级）

**严禁拿到选题就直接盲渲 3 分钟全片**（全靠 AI 临场猜节奏极易做成静态 PPT）。新风格或新题材开工前必须走「**自动找参考片 → 12s Demo 验真 → 蒸馏固化**」闭环：

1. **自动从 YouTube / B 站检索参考片并切 12 秒拉片**（零手动下载）：
   ```bash
   # 检索候选参考片（YouTube 走 yt-dlp，B 站走公开检索 API）
   python3 scripts/fetch_ref_clip.py search --platform youtube --query "Vox vintage paper animation" --limit 5
   python3 scripts/fetch_ref_clip.py search --platform bilibili --query "复古 纸本 科普 动画" --limit 5
   # 只切目标视频 12 秒片段，自动输出 4×3 联系表、逐秒帧与镜头切换时间点
   python3 scripts/fetch_ref_clip.py clip --url "<URL>" --start 0 --dur 12 --out-dir build/ref_study
   ```
   用 `read_file` 看 `contact_sheet.png` 和 `ref_breakdown.json`，明确记录参考片的**平均镜头长度（秒）、构图占比、文字入场与口播卡点时机、切镜停顿节奏**。
2. **三步蒸馏闭环**：
   - **Step 1（验真）**：先按参考片前 12 秒做纯画面/短样片复刻，确认动效节奏、遮挡与质感对路；
   - **Step 2（换题对照）**：换入本项目素材与 SRT 跑 **10–15 秒短样片**，与参考片并排核对（说到词才弹重点、切图后停半秒给观众读图，严禁右侧堆静态 `editorial_note` 文字说明书卡片）；
   - **Step 3（蒸馏固化）**：确认满意后再扩全片，并将「跨视频通用规则」回写进本 Skill，单条个性化参数留在工程目录。
3. **人机黄金分工与 5 秒完播红线**：
   - 真人口播/实拍类项目：剪映 3 分钟做粗剪去气口并导出 **MP4 + 同版 SRT** → 代码引擎（Manim / Remotion / HyperFrames）按 SRT 逐词卡点做动效精包装与 16mm 胶片质感叠加 → 回剪映加 BGM；
- **物理原理类与复古教材插图动画（MiniMax H3 真电影管线，彻底告别 2D PPT 味）**：
  - 严禁只拿 Manim 挪动 2D 静态图片或放全屏 `1920×1080` 纸纹 `ImageMobject`（既像 PPT 又拖慢 45 倍渲染）；
  - **PDF 原生无损去字**：对电子矢量教材/论文 PDF（如 Kandel），用 PyMuPDF `page.add_redact_annot(..., fill=False)` + `page.apply_redactions(images=0, graphics=0)` 无损剥离全部英文标注、只留纯矢量画稿再融进斑驳羊皮纸 `1024×576` 首帧（防 AI 视频字母畸变）；
  - **Spark 本地 MiniMax H3 4-step Turbo I2V**：走 ComfyUI `127.0.0.1:8199` 标准 HTTP API（`/upload/image` → `/prompt` → `/history` → `/view`）顺序拍活为真实 16mm 电影镜头（单条 107 帧 @ 24fps 仅 ~97 秒）；
  - **极克制电影 HUD 混剪**：彻底去掉横贯全屏的 PPT 页眉线，仅在左上放极简罗马章标、在关键台词卡点处浮现复古衬线大数字浮标（Pillow 渲染透明 PNG + `ffmpeg overlay`），底部配原生抗锯齿电影字幕带；若叠加做旧羊皮纸乘法底纹须在 `ffmpeg` 中用 `format=gbrp` 做 `blend=all_mode=multiply`（避开 `rgb24` 回退 YUV 变绿坑）；
   - 文案铁律：每句相比前一句必须有信息增量，犹豫要不要删的句子直接砍；重点盯前 5 秒钩子（5 秒完播率 `< 40%` 直接回炉砍开头废话）。

## 1 · 视觉铁律（去 AI 味红线）

### 必须遵守
- **暖纸出版色板**：统一底色 `#F6F2E9`（极淡工程坐标细格 `#E3DCCD`，40% 透明度），仅用三色体系——墨黑 `#1C1B18`（主文与轴线）、朱红 `#A83226`（核心数字/红线警示）、松石绿 `#24594C`（信号/有效方法），辅助灰褐 `#6B6559` 与细分割线 `#C2B9A7`。
- **字体层次**：页眉标题与超大数字用衬线宋体（`Adobe Song Std`），正文、眉标与数据标签用干净无衬线（`PingFang SC`）；Pillow 生成封面时避开超出 `.ttc` 索引范围的 `index`（`STHeiti Medium.ttc` 仅 `0/1`）。
- **结构语言**：全片用「期刊页眉细横线 + 细顶线三线规格列（`tag` 小号眉标 + 墨黑标题 + 灰褐说明）+ 呼吸留白」排版，配合 `NarratedMovingCameraScene` 极克制推拉运镜（缩放 `0.94–0.96`、水平偏移 `≤ ±0.20`，防切页眉或压字幕）。
- **反 PPT 硬动画内核（2026-12 升级）**：严禁做成「静态 PNG 贴图 + `FadeIn` 翻页」PPT！每幕必须由至少 1 条 **3Blue1Brown 级连续物理/数学动态演化**驱动（`ValueTracker` + `always_redraw` 实时波形/信号级联放大、电池实时掉电、干扰弹开、神经网络光标扫描、动态坍塌柱状图或 `DecimalNumber` 滚动进度轨），静态论文原图只做实证对照而不占满全屏。
- **16mm 复古胶片与博物学镜头层（2026-12 升级）**：片头与章间转场可接入 **古董显微镜织纹黑边圆窗遮罩**、**三联竖切胶片拼贴（赭黄旧纸｜微动 B-roll｜黑白颗粒档案）** + 画面正中极简白色衬线词 / `\ 等宽标签 \`；全片末尾统一叠极克制 16mm 动态胶片细颗粒与轻暗角（`noise=alls=6:allf=t+u,vignette=angle=PI/7.5`），消除数码冷感。若需实拍感 B-roll 且无现成视频，优先用空闲的 `spark-ts` ComfyUI 本地免费 **MiniMax H3 4-step Turbo**（`127.0.0.1:8199`，`minimax_h3_fl2va_pruned_int8_convrot.safetensors`，只出无字氛围镜头，全部文字走 Pillow/Manim 确定性叠加）。
- **电影级字幕带**：底衬为极薄深墨矩形（`#1C1B18` 透明度 `0.86`）配暖米白字 `#F7F4EC`，位于 `y = -3.22`，同时兼容暖纸画面与全屏实拍。
- **白底论文图融纸**：原论文白底线稿必须先跑 `scripts/prep_paper_assets.py` 做乘法融纸（映射到 `#F6F2E9`）再嵌入，彻底消除白纸块边缘；若图版自身已带中文标题和图注，严禁在图外再叠重复图注。

### 严禁出现
- **严禁黑底荧光圆角卡片、固定深色 PPT 顶栏**；
- **严禁左竖彩条装饰杠**（`Line` 竖条配标题+小字是最典型的 AI 网页/PPT 模板味）；
- **严禁拿圆圈/折线/多边形当实物隐喻**（例如拿红圆+折线当番茄、拿矩形当设备）；关键物理隐喻一律生成同色板 19 世纪铜版蚀刻科学插画（Prompt 见 §2）。

## 2 · 19 世纪铜版科学插画 Prompt 规范

当论文含直观比喻或解剖场景（如「轻按/重按番茄」「前臂肌束与电极环」）且无现成高质量图版时，调用生图工具按以下模板生成，再用 `scripts/prep_paper_assets.py --calibrate` 校准底色到 `#F6F2E9` 并紧裁留白：

```text
19th-century archival copperplate engraving scientific illustration on a flat warm paper background (#F6F2E9), ink black fine cross-hatching lines (#1A1A18) with subtle muted vermilion (#A83226) and teal-green (#24594C) watercolor wash accents. <具体主体与动作描述>. No text, no labels, no frames, no borders, no neon glow, clean wide margins.
```

## 3 · 端到端 6 步工作流

1. **初始化工程**：调用 `manim-explainer/scripts/init_project.py <项目目录>`（放入 `.gitignore` 目录如 `data/video-<slug>/`），将 `templates/editorial_theme.py` 拷入项目根目录，将 `templates/build_video_template.py` 拷入 `scripts/build_video.py`。
2. **素材预处理**：
   - 提取论文 PDF 原图（`pdfimages -png <paper.pdf> source/pdf_figs/fig`）；
   - 运行 `uvx --with pillow --with numpy python scripts/prep_paper_assets.py` 将白底线稿融纸、将铜版插画校准紧裁至 `assets/`；
   - 若有 YouTube 官方演示原片且带 Chrome Cookie 报 `Only images are available`，按 `youtube` 技能在本机终端加 `--extractor-args 'youtube:player_client=tv,web_safari' -f 'bv*+ba/b' --merge-output-format mp4` 拉取，切出实拍段并在顶部用极简半透明墨色细顶带（`#1C1B18` 透明度 `0.80`，高 `0.86`）标明实拍出处。
3. **写分镜与口播稿**：写 `scenes.md` 与 `spec.json`。**口播稿默认按 `humanizer-zh`「活人感 2.0」来写**：先抛反差/痛点再拆原理（不按论文目录平铺）、讲真实试错与主动挑刺（如续航/局限）、把硬核参数一句译成人话、结尾留现实落差或开放悬念（严禁「三条启示」「不是 X 而是 Y」排比升华，也不硬堆「讲真/好家伙」套壳词）；字幕与口播逐字一致（仅允许数字/单位读法互写，子句控 ≤34 字防截断），全程避开违禁子串（`最大`/`绝对值`/`100% MVC`/`医疗`/`临床`/`第一名`/`圣经`）；若需宣传社区/论坛，结尾加一幕出版刊头页（大衬线域名 + 底部四栏细顶线站内资源目录），**所有站内链接必须先用 `curl` 实测 HTTP 200，严禁放 404 死链**。
4. **合成配音**：优先用 `spark-ts` 跑 `manim-explainer/scripts/synth_spark_clone.py` 批量离线克隆（复用缓存，修改单幕仅增量合成新增句）。
5. **门禁、封面与并行渲染**：
   - 跑 `manim-explainer/scripts/lint_scene.py scenes.py --spec spec.json`（0 FAIL / 0 WARN 放行）；
   - **平台分流封面（2026-12-16 实证纠偏）**：**B 站 / YouTube 16:9 横版**继续调用 `editorial-riso-cover`（`1920×1080`）；**小红书 `9:16` 竖版视频首图严禁用多栏密排参数 Riso 报纸卡或留上下灰边的横卡**（实测同日掉量 `3.3×`、掉赞 `14×`），必须单独生成 **`3:4` (`1080×1440`) 满幅单焦点巨物/第一人称实拍首图（主体占 `≥75%` + 全图 `≤10` 个超大粗字 + 0 参数表）**，时长严守双峰区间（爽感实测 Demo `15–55s` / 亲测泼冷水或稀缺资源拆解 `1m45s–2m45s`），并 `read_file` 目检；
   - 跑 `scripts/build_video.py` 4 路并行渲染 1080p30（支持跳过已完成单幕）、叠加实拍并连续跑两次 `finish.py`（B 站 `-16 LUFS` / 小红书 `-14 LUFS`）。
   - **只拼接已渲染的章节时**，按当前分镜顺序重新生成 FFmpeg 的 `concat` 清单。若要复用旧清单，逐项核对清单中的片段路径和次序，直到两份列表同时结束。这样也能发现多拼或漏拼的一章。验这项检查时，保留两章文件和缓存指纹，只把清单从 A、B 调成 B、A。OpenEMG `34dfa8155` 的主机对照中，旧版放行了互换顺序的清单，修复后只放行预期顺序。置信低，仅在一个工程复现。
6. **逐帧目检与文案交付**：按 `timeline.json` 抽出全幕 1080p 原分辨率 PNG 并逐张 `read_file` 目检（查页眉裁切、字幕压字、图版完整性），确认无误后输出 `PUBLISH_PACKAGE.md`（小红书正文禁放外链放置顶评论，**正文严禁写成 1/2/3/4 平行论文摘要 +「三条启示」AI 八股，须按 `humanizer-zh` / `xhs-viral-playbook` 的「活人感 2.0」写成倒装先炸体感、写实测损耗与真缺点、短句断行、参数译成人话、零排比升华收尾**；B 站附时间轴与素材出处；X 控 2m20s 内或配蓝标）。

## 4 · 随附可复用文件

- [templates/editorial_theme.py](templates/editorial_theme.py)：暖纸本 ManimCE 组件库与 `EditorialPaperScene` 基类
- [templates/build_video_template.py](templates/build_video_template.py)：多幕增量并行渲染 + 多源实拍叠加 + 双响度封装模板
- [scripts/cinema_master.py](scripts/cinema_master.py)：单遍紧裁 RGBA 字幕胶囊 + 全链 `BT.709` 色彩元数据锁死 + 字幕镜头切点硬对齐 + 静态 `-14.0 LUFS` 连续闪避与 `5ms` 前瞻峰值限幅母带引擎（含 `--self-test` 正反例自检）
- [scripts/film_gate.py](scripts/film_gate.py)：成片运动帧占比、最长静止段、空屏/白屏与 AI 蓝紫配色自动化量化体检门禁
- [scripts/splice_h3_cinema.py](scripts/splice_h3_cinema.py)：Spark 本地 MiniMax H3 16mm 胶片 × 3b1b 单幕混剪与 Pillow 透明底锐利字幕叠加器（含尾幕统一 16mm 封装）
- [scripts/fetch_ref_clip.py](scripts/fetch_ref_clip.py)：YouTube / B 站自动检索参考片、只切 12 秒片段并生成 4×3 拉片联系表与切镜节奏分析
- [scripts/prep_paper_assets.py](scripts/prep_paper_assets.py)：白底线稿乘法融纸 + 铜版插画底色校准与紧裁工具
- [scripts/make_cover_editorial_riso.py](scripts/make_cover_editorial_riso.py)：**默认推荐**暖纸出版 × 孔版像素（Editorial Riso）参数化 16:9 / 4:3 双封面生成器（含 4×4 Bayer 双色半调与像素字库）
- [scripts/make_cover_template.py](scripts/make_cover_template.py)：纯素雅暖纸出版风 16:9 / 4:3 备选封面生成器

---

## 5 · 2026-12 电影动效反 PPT 与视觉密度铁律（防单幕掉档）

1. **视觉密度对齐**：同片若使用原书彩图、铜版插画或实拍，纯代码绘制的抽象原理幕**严禁只画空心细线框**；必须补齐体积感（按深度排序的半透明矿物水彩面 + 前实后虚棱线 + 坐标轴与实体标签），避免精装画册中夹入草稿页。
2. **反 PPT 电影运镜与对比残影**：短视频**严禁每幕套固定页眉母版 + 静态方框 + 硬切**；每 2–3 秒须有摄影机动作（特写摇移、长卷俯冲、沿解剖路径追焦）与胶片烧灼转场；打破旧定律的幕必须保留旧模型的虚线残影对照，让新旧差异同屏可见。
3. **物理波形诚实与先抽最抽象帧**：动作电位/EMG 严禁用 `sin^n` 软拱门敷衍，须带陡峭主峰与负向超极化过冲并用实时卷动描记；全片渲染前先用 `remotion still` 抽最抽象那一幕单帧 `read_file` 过目，确认不掉档再跑全片。

---

## 6 · Spark 本地 MiniMax H3 16mm 复古胶片 × 3Blue1Brown 交替混剪工作流（1.2 实测沉淀）

经 `EEG Glasses v7-h3-cinema` 全片实测验收，这套「**16mm 实拍感 H3 胶片开场硬切全屏 3Blue1Brown 连续动效**」组合可彻底消除 PPT 味且零 API 费用：

1. **全片节奏配方**：
   - **片头（3.8s）**：古董教材/铜版科学插画经 H3 I2V 动效化 + 织纹黑边显微镜圆窗遮罩 + 居中极简白衬线标题；
   - **正文各幕（S01–S05）**：前 `3.6–4.2s` 为全屏 16mm 复古胶片 H3 动态镜头（保持原口播音轨不断），随后无缝硬切回**无页眉、无固定分栏、零静态死帧**的 3Blue1Brown 连续物理/数学推演；
   - **中场与收尾**：两段主题间插入 `2.4s` 教材/三联画无声呼吸过场；尾幕用 `splice_h3_cinema.py grade` 统一叠轻 16mm 颗粒与暗角收束。
2. **Spark 本地免费 H3 生成参数**：
   - **本地端口**：`spark-ts` 上 ComfyUI 本机地址为 `http://127.0.0.1:8199`（勿连 `8188` 反代端口）；
   - **模型与步数**：`minimax_h3_fl2va_pruned_int8_convrot.safetensors` + 4-step Turbo LoRA（`Euler` / `simple`，视频长度须满足 `17k + 5`，推荐 `107` 帧 @ 24fps ≈ `4.46s`）；
   - **首帧与 Prompt 铁律**：直接拿论文高清实物图、教材铜版画或微距图做 I2V 首帧，Prompt 只写慢推/微距光影/眼动/颗粒等纯镜头语言，**严禁让视频模型生成任何文字**。
3. **混剪与字幕 4 条实测避坑（已固化进 `scripts/splice_h3_cinema.py`）**：
   - **严禁对暖纸原片用 `colorkey` 抠底部字幕条**：暖纸底色 `#F6F2E9` 与原字幕暖白字 `#F7F4EC` 同色系，`colorkey` 会把文字同步抠空变成镂空黑边，还会带出底部 3b1b 图形残影；必须读取 `build/timings/*.json`，用 Pillow 渲染 `1920×1080` 纯透明底深墨条纯白字 PNG（`STHeiti Medium.ttc` `index=0`，`y=944`），再用 `overlay=0:0:enable='between(t,s,e)'` 精确叠在 H3 画面上；
   - **双档 16mm 颗粒配平**：H3 胶片段用 `eq=contrast=1.06:saturation=0.88:brightness=-0.02,noise=alls=10:allf=t+u,vignette=angle=PI/6.5`，3b1b 动效段与尾幕用 `noise=alls=5:allf=t+u,vignette=angle=PI/8`，画面质感连贯不跳戏；
   - **全幕统一编码防 `concat` 漂移**：所有参与 `concat -c copy` 的单幕（含未替换 H3 的尾幕）都必须统一输出 `1080p30 / yuv420p / aac 48000Hz stereo`；
   - **逐幕抽帧目检不可省**：合成后对每段 H3 开场 `t=1.8–2.0s` 抽帧并用 `read_file` 逐张验收（确认 H3 几何无畸变、字幕锐利无残影），再交付双响度成片。
4. **渲染与工具链 4 条高频避坑**：
   - **多进程 `uvx` 必加 `--offline`**：并行跑 `uvx --from manim` 易触发 PyPI TLS EOF 假失败，缓存就绪后固定加 `--offline`；
   - **Homebrew `ffmpeg` 无 `drawtext` 滤镜**：缺 `libfreetype` 时所有视频叠字一律用 Pillow 生成透明 RGBA PNG + `overlay`，不依赖 `drawtext`；
   - **Manim `DecimalNumber` 防撞字与遮挡**：数字从 1 位涨到 5 位（如 `1 → 40000`）时须在 updater 内按右锚点 `.next_to(anchor, LEFT)` 对齐；动态高亮柱/条须显式 `.set_z_index(5)` 防被灰底轨盖住；
   - **YouTube `yt-dlp` 遇 SABR / `IncompleteRead` 断链即止损**：不反复重试拉片，直接切本地免费 Spark H3 I2V + Wikimedia 公共档案 + 教材原版图。

---

## 7 · 竖屏 9:16（小红书）Remotion + MiniMax H3 8-step 深度长片实测补充（1.3 沉淀）

经《Thomas Reardon 无创肌电手环原理》3 分钟 10 幕竖屏精讲版（`1080×1920 @ 30fps`，`200.5s`）全流程实测验证：

1. **竖屏 MiniMax H3 8-step Turbo 配方**：
   - 复杂铜版手稿或黄铜/玻璃 3D 机构（易出几何畸变的画面），在 `spark-ts:8199` 上切到 8 步 LoRA（`minimax_h3_fl2v_turbo_8step_v1.0_comfyui_bf16.safetensors`），原生竖屏 `width=480, height=832, length=124`（`24fps` ≈ `5.1s`，单段约 `140–230s`）；
   - 拉回本机后务必 `ffmpeg -an -c:v libx264 -pix_fmt yuv420p -crf 18` 剥离音轨再进 Remotion；单幕超过 5 秒时用多段 `<Sequence>` 循环接续，防播完 5 秒后画面定格。
2. **教材白底插画 `multiply` 融纸严禁叠 `sepia()`**：
   - 在暖纸底（`#F6F1E4`）上用 `mixBlendMode: 'multiply'` 融合 Kandel 等纯白底原书插图时，**不要在 `<img>` 上叠加 `sepia(...)`**——`sepia` 会把纯白 `#FFFFFF` 染成微黄，导致画面露出淡色矩形贴片框；只保留 `contrast(1.06–1.10)` 即可完全隐去白底。
3. **小红书竖屏安全区与防换行压边**：
   - 固定安全区：右侧留 `132px`（避交互按钮列）、底部留 `290px`（字幕带锁 `subtitleY=1455`）；
   - 紧贴深色记纹鼓或底部字幕上方的单行标题，必须显式加 `whiteSpace: 'nowrap'` 并预留字号余量；成片渲染完成后务必抽关键帧 `read_file` 复核（实测曾拦截第 7 幕 `40px` 换行末字被下方记纹鼓顶边裁切，改 `34px nowrap` 彻底消除）。
4. **原理精讲的事实克制与工程边界幕**：
   - 凡涉及「实时在线自适应」等前沿机器学习能力，必须回查播客/论文原文确认现状——原讲者明确说明「仍是探索不充分的前沿难题」时，画面标注同步克制（标「解码模型」而非夸大标「自适应模型」），并在片尾单设一幕现实边界交代局限与硬件噪声，专业度与可信度远高于无脑吹捧。

---

## 8 · 实拍/图文短片 × H3 × v2bio 同步发布避坑（1.4 沉淀）

经《OpenEMG × OpenClaw Shenzhen Meetup》77 秒 16mm 导演分镜版 + `v2bio.org` 同步上线实测验证：

1. **Spark 显存共存（ComfyUI ↔ Qwen3-TTS 切换）**：跑完 MiniMax H3 后直接起 `Qwen3-TTS-1.7B` 会因 ComfyUI 缓存 ~40 GB 权重触发 CUDA OOM。**严禁杀 ComfyUI**，先调 `curl -s -X POST http://127.0.0.1:8199/free -H 'Content-Type: application/json' -d '{"unload_models": true, "free_memory": true}'` 礼貌释放缓存即可无缝跑 TTS。
2. **H3 禁喂带英文小字的教材原图 + 本地免费配乐**：原书小号标注（如 Kandel 图注）喂进 H3 会被揉成乱码（`Motor newon` / `Auslaic Nve`）；要动画化此类题材，必须先去净文字或改用纯文本无字 Prompt（结尾强写 `Strictly zero text, no letters, no words, no numbers, no labels`）。配乐可直接调同机 `ace_step_1.5_turbo_aio.safetensors`（8 步，~24 s 生成 75 s 暖毡钢琴/大提琴配乐），若成片略长于配乐用 `-stream_loop -1` + `atrim` + `afade` 平滑收尾。
3. **1.5 s 快切短字幕与重录必重锁时间戳**：单条字幕控在 `6–12` 字、`1.2–2.2 s`（禁止 3–4 s 长句跨多镜死挂，也禁止把专词拆成无意义孤词）；**凡单句重录 TTS 后，必须重跑 Spark Whisper 核对 `asr_text`（防「镀金干电极」连读成「镀金杆」等吞音，必要时加顿号拆音节重录）并同步更新该句时间戳与外挂 `.srt`**。
4. **`v2bio-plate-cover` 反色去底先裁黑边**：用 `cutout: "ivory"` 处理古籍扫描件（如 Wellcome Plate 18）前，必先裁掉外圈黑色扫描边，否则反色会变成刺眼的白色矩形框，违背「禁贴白底补丁」红线。
5. **`fetch_ref_clip.py` YouTube 边界**：YouTube 无 Cookie 偶发 `The page needs to be reloaded` 报错；遇到时切 B 站检索，或直接对己方成片抽前 12 s + 全片 12 帧两张 4×3 联系表逐格体检。

---

## 9 · 反 PPT 导演门禁、快览联系表与 `film_gate.py` 自动化体检（1.5 融合沉淀）

吸收自 `alchaincyf/huashu-art-motion` 与 `mattypark/Motion-graphics-skill` 并适配本管线的四条硬规范：

1. **防 PPT 与防 AI 味六条红线（开工前与交付前各核一遍）**：
   - 禁每镜千篇一律「匀速慢推」或连着 3 镜往里推：镜头必须有来有回（推 → 停 → 横移 / 拉远 / 硬切），画面自己在动或观众在读字时镜头停住，快推/砸入只留给揭晓与关键数字重音。
   - 禁「没有具体的物」和「离题装饰动画」：每个镜头必须有一个紧扣当前解说词的具象主物在运动；绝不放无关的 AI 装饰视频。
   - 禁「有真实素材却硬用代码画」：有实拍、论文原图、硬件实物时满幅用真实素材，代码只负责标注、遮罩高亮与机理动效。
   - 禁蓝紫渐变 / 深紫星空 AI slop 底色，全片锁死一套复古暖宣纸 / 熏烟纸色板管到最后一帧。
   - 含英文小字标注的教材插图严禁直喂图生视频：先抹去英文制无字底图 → `spark-ts` MiniMax H3 生无字动画 → Remotion 顶层叠清晰中文字体（`Songti SC`）标注；自带大幅运镜的镜头用中文结构铭牌防固定引线指偏。
2. **改完场景先看低分快览联系表（Contact Sheet），不盲目全渲**：
   - 每次修改场景动画后，优先用 Remotion 抽该场景起/中/末 3 帧或局部 8fps 拼成单张联系表检查遮挡、越界、闪烁与声画同步，确认零瑕疵后再全片/局部补渲。
3. **成片交付前必跑 `film_gate.py` 量化门禁（红灯不交付）**：
   ```bash
   uv run ~/.local/share/mstack/skills/editorial-paper-video/scripts/film_gate.py <成片.mp4> --no-template
   ```
   - 自动量化并拦截三道硬门：① **快速运动帧占比 `< 0.035` 红灯**（防整片 PPT 感）；② **中段连续 `≥ 0.3s` 空画面/白屏红灯并报精确时间码**（直接拦截 `Sequence` 偏移白屏）；③ **蓝紫 AI slop 画面占比 `≥ 30%` 红灯**；同时输出最差 30 秒窗口、死背景占比、推近频率等黄灯复查线索。
4. **关键节拍轻音效与响度标定**：
   - 章节切换、关键脉冲/阈值命中、落版展开可按需配低音量克制音效（`riser` 蓄力 / `tick` 脉冲 / `whoosh` 轻切），混音与母带统一走 §10 `scripts/cinema_master.py` 静态增益链路（`-14.0 LUFS / -2.0 dBFS`），禁用整轨动态 `loudnorm`。

---

## 10 · Design Hub 音画母带、单遍 BT.709 与固定机位引线规范（1.6 实测沉淀）

提炼自 imToken Design Hub 视频工程规范并在 25 镜《Meta 通用脑模型》竖屏成片端到端验证通过：

1. **严禁对整轨混音跑动态 `loudnorm`（改走 `cinema_master.py` 静态增益 + 连续闪避 + 前瞻限幅）**：
   - 原因：口播 + 配乐属于高波峰因数混音，整轨套动态 `loudnorm` 会变成自动增益控制（AGC），把安静前奏配乐暴提、把首句重音字头瞬态压扁约 `5 dB`。
   - 标准链路（`normalize_single_vo` → `mix_and_master_static`）：单条口播先按 `-23.2 LUFS` 做单句静态增益定标并加 `3ms/15ms` 微淡入淡出（若首帧能量过高自动前垫 `30ms` 静音防爆音）→ **口播精讲片配乐默认定标 `bgm_target_lufs=-34.5` 并在人声段全程连续压低 `duck_db=-7.5 dB`**（人声期配乐落至 `-42.0 LUFS`，即人声高出配乐 **`18.8 dB`**，避免 `-27.8 LUFS` 档位在外放时仍显吵；`12` 帧 dB 线性过渡，气口 `< 1.50s` 保持压低不呼吸回弹）→ 混音后测一次全片积分响度，施加**唯一一个静态增益**对齐 `-14.0 LUFS`，最后过 `5ms` 前瞻 / `60ms` 释放的 `-2.0 dBFS` 峰值限幅器消除采样间过冲。**只调配乐音量时直接重混母带 WAV 后对成片跑 `ffmpeg -c:v copy` 无损换音轨（`~12s` 完成，无需重压视频流）**。
2. **单遍紧裁 RGBA 胶囊叠字 + 全链 `BT.709` 双层锁死（告别多批全幅重编码掉色）**：
   - 严禁按 15 条一批分多轮叠 `1080×1920` 全画幅透明 PNG 串行重编码（5 轮 `yuv420p` 往返无 `accurate_rnd` 会累积变暗约 1.5 灰阶且多耗数分钟）。
   - 一律调用 `mux_single_pass_bt709`：只渲染紧包文字胶囊的小尺寸 RGBA PNG 按精确 `(x, y)` 落位，单次 `ffmpeg` 滤镜图内挂 `sws_flags=lanczos+accurate_rnd+full_chroma_int+full_chroma_inp` 一次叠完，**滤镜末尾必须同时串入 `setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709:range=tv` 并加 `-bsf:v h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0`**（因 PNG 解码帧自带 `iec61966-2-1` sRGB 标记，缺 `setparams` 会导致 MP4 容器 `colr` 盒残留 `iec61966-2-1`；交付前 `ffprobe` 核验三项均为 `bt709`）。
3. **字幕镜头切点硬对齐与去句末标点**：
   - 调用 `align_captions_to_cuts` 自动剥离字幕句末 `，。、；：`（仅保留 `？！`），默认提前 `6` 帧（`0.20s`）收尾给切镜留呼吸；凡横跨镜头切点（`cut`）的字幕，跨过尾段 `< 0.42s` 自动收束到 `cut - 2` 帧结束，提前抢入 `< 0.35s` 自动推迟到 `cut + 1` 帧入场，硬性收口跨镜死挂数 `cut_crossings == 0`（实测 25 镜片 `13 → 0`）。
4. **引线标注锁「固定机位 + 恒定发光」底片与局部 ECC 补丁阶梯**：
   - 凡需叠指引线（callout leader line）或精确锚点的 AI 视频底片，Prompt 必须写死 `static camera, locked tripod, constant steady glow`（禁模型自由运镜和呼吸闪烁），推拉摇移全部留到代码层同步变换底片与锚点坐标，保持引线漂移 `≤ 3 px`。
   - 底片局部小瑕疵优先走最小代价修补阶梯：① 静止背景用 `paste_region` 柔边羽化贴片；② 微动纹理用 OpenCV ECC 仿射跟踪贴片；③ 主体结构崩坏才整镜重抽。精密硬表面（芯片/外壳/接口）交 Blender/CAD 渲染，有机介质与胶片光影交 MiniMax H3，按材质分工混剪。
5. **TTS 前置发音词典、多音字防盲放与首尾 10ms 截断门禁（固化于 `manim-explainer/scripts/synth_spark_clone.py`）**：
   - 送入 `Qwen3-TTS` 前统一过 `apply_pronunciation_lexicon` 确定性替喂（`v2bio.org` → `v two bio 点 org`、`imToken` → `MToken`，并硬拦截错字 `以太芳`；低频工程多音词统一替喂同声调严格单音字，如 `重(戴|算|录|跑|训|测|渲|排|绘|连|贴|切|刷|播)` → `崇\1`、`校(准|验|正|对)` → `较\1`、`粘(连|贴|住)` → `沾\1`、`露铜` → `路铜`，画面字幕保持原字）；
   - **严禁依赖 Whisper `asr_text` 校验中文多音字**（Whisper 对 `zhòng`/`chóng` 均输出汉字「重」，字符覆盖率盲放）；合成前自动跑 `audit_polyphones` 扫描未规整低频多音字并输出 `[POLYPHONE_WARN]`（正式片建议加 `--strict-polyphone` 零告警放行）；生成后自动跑 `check_wav_edges` 审计首 `10ms < -50 dB`、尾 `10ms < -40 dB` 写入 `batch_metrics.json`，拦截句尾吞字与首帧爆音。
6. **Pillow 西文字体 `.notdef` 豆腐块硬门禁与跨字体基线混排（固化于 `scripts/cinema_master.py`）**：
   - 用 `Menlo.ttc` / `Courier` 等西文等宽字体直接绘制含中文的字符串会静默渲染为 `□□□` 豆腐块而不报错。所有叠字与卡片渲染一律走 `cinema_master.assert_no_tofu` 或 `draw_text_checked(..., fallback_font=...)`（基于 FreeType `.notdef` 位图指纹逐字拦截缺字，并按 `getmetrics()` 字形上沿自动对齐西文等宽与中文字体的基线）。

---

## 11 · 声画 1:1 逐镜全抽帧、合理复古边界、H3 空手防幻觉与视觉密度底线（1.6.6 实测升级）

经《Meta Nature 2025 通用神经运动接口》、《Thomas Reardon 3 分钟高密精讲》与《OpenStrap-22 专利拆解》对比实测验证：

1. **严禁只抽「每句台词中点帧」漏检前半句镜头，必走「逐镜（Every-Shot）中点全量抽帧 + 禁跨项目具象空镜顶替专名」**：
   - **情形**：单句口播拆为 2–3 个子镜头（如 `0.45 + 0.55`）并混入历史 H3 B-roll 素材池拼片。
   - **规则**：① **抽帧粒度必须到每一个独立镜头（`14–20` 镜全量出 `all_shots_sheet.jpg`）**，严禁按台词句中点 `(st+ed)*0.5` 抽帧（句中点 `0.50 > 0.45` 永远只落到后半镜，导致前半镜 100% 漏检）；② **具体专名禁配跨项目具象空镜**：凡口播点名具体专利（如 Meta 两代电极专利）、芯片规格书/引脚（如 `ADS1298`）、论文数据表（如 `Table 8`）或实测电路时，画面必须展示该专利原图、芯片手册页、原论文表或 1:1 物理动态场，严禁拿历史项目的具象装置空镜（如玻璃大脑陀螺架、神经元树突、古董铜线圈）充当氛围垫片。
   - **证据**：2026-12-11 `Meta Nature 2025` 均分拼片致声画错位；2026-12-17 `OpenStrap-22` 第 `01` 期 `v01_02` 前半镜（`0.45` 占比）误引旧脑模型项目的玻璃大脑陀螺架 `ubm_h3_05_gimbal.mp4` 配「拆解 Meta 两代电极专利」，因按句中点 `0.50` 抽帧只截到后半镜球冠动图而漏检，被 Mako 一眼抓出；改为 `14–17` 镜逐镜中点全抽帧并换入 `US 10,921,764 B2` 专利原页、`ADS1298` 手册与 `Table 8` 原表后彻底根除。置信：高。
2. **H3 空手/无道具动作必须写死显式否定 Prompt**：
   - **情形**：口播描述「桌面空手写字、无笔手势、微捏合」等无实体工具动作。
   - **规则**：Prompt 必须同时写正面材质动作与显式否定项（`strictly EMPTY BARE FINGERS, NO pen, NO pencil, NO brush, NO ink`），防视频模型按先验自动塞入毛笔/钢笔穿帮。
3. **视觉密度防掉档（禁 16mm H3 硬切稀疏 Manim 细线框或黑底赛博荧光色块）**：
   - **情形**：同片混用 16mm MiniMax H3 实拍感镜头与代码生成的原理动画或 3D 硬件渲染图。
   - **规则**：严禁从 16mm 胶片 H3 硬切进入空旷的 Manim 细线框幕、`#111417` 纯黑底荧光几何色块或带浅灰摄影棚矩形框的未抠底 3D 贴图；竖屏 `9:16` 一律走统一装裱管线（同源暗房柔焦胶片底 + 古铜细画框 + 顶导览栏 `y=148..292` + 无遮挡 16mm 主窗 + 中下独立宋体仪表卡 `y=1172..1328` + `cy=1468` 短字幕胶囊）。
4. **合理的复古 =「1970s 16mm 柯达媒介拍当代真实物件」，严禁伪蒸汽朋克奇幻道具与时空错位**：
   - **情形**：给现代硬件、芯片排障、专利拆解或机器学习论文做复古风科教短片。
   - **规则**：**复古的是「镜头媒介与暗房晒图质感」，被拍的「物理对象」必须 100% 符合工程与学科真实**——① 硬件/专利/论文曲线须先去净杂乱小字与灰白摄影棚底（含圆环闭合内圈孤岛），融进暗房亚麻工程羊皮纸后用 `spark-ts:8199` H3 拍出 1970s 16mm 钨丝灯侧光与金属微反光；② 实景隐喻只许用合乎电子/生物电逻辑的 1970s 科教实验室物件（戴腕带真手、琥珀 CRT 示波器、体视显微镜与烙铁、工程师木桌蓝图与游标卡尺）；③ **严禁**出现黄铜浑天仪夹水晶大脑等蒸汽朋克奇幻道具、剥皮红肉解剖手配报价/打鼓台词、或中世纪修道院空白古书配开源 Gerber 落版。
   - **证据**：2026-12-17 OpenEMG 6 期竖屏初版混拼了脑模型浑天仪水晶脑、剥皮解剖手、中世纪空白古书及黑底荧光 OpenCV 柱条，被 Mako 指出「要复古，但要合理的复古，现在的明显不合理」；全面重制为 12 张去底无字羊皮纸真图 I2V + 4 支 1970s 电子声学实验室 T2V 并统一走暗房古铜画框竖屏管线后，86 镜画风与工程逻辑完全自洽。置信：高。

---

## 12 · Code-as-Video 范式与自建混合媒材素材库（1.7.0 融合 Code2Video + CodeVideoModel + HarvardX MCB80x）

吸收 **NUS Show Lab `Code2Video`（ICML 2026）**、**`CodeVideoModel`（Three.js + Reference Image → MiniMax-H3）** 与 **HarvardX `MCB80.1x`** 课程动画逆向经验，升级「代码做视频」的工程骨架：

1. **三智能体可执行代码闭环（借鉴 `Code2Video`）**：
   - 凡涉及公式推演、物理机制、算法流程或数据图表，一律走 **Planner（教学分镜与空间布局）→ Coder（写可执行 Manim / HTML Canvas / SVG / Three.js 代码逐帧渲染）→ Critic（视觉抽帧三维度质检：Structure 遮挡越界 / Style 画风一致 / Quality 清晰度，自动改代码重渲）**，彻底消除纯扩散视频写错公式、乱改坐标轴的问题。
2. **代码几何代理 + 参考图定妆 → `MiniMax-H3` 物理升维（借鉴 `CodeVideoModel`）**：
   - 需要复杂 3D 运镜或精确空间轨迹（如手腕穿戴轨迹、神经元三维穿梭、机械装配）时，不再直接拿纯文字去抽视频卡：
     - **Stage 1（代码控结构）**：先用 Three.js / HTML Canvas / Blender 写出可编辑、可调参数的代码场景，导出低成本几何代理视频 `code_video.mp4`（100% 锁死空间位置、相机轨迹与节奏）；
     - **Stage 2（生图定材质）**：抽取首帧喂给 Codex `image_gen`（`codex exec -i`）或 Nano Banana，生成高审美、零文字的 `reference.png` 锁死画风与光影；
     - **Stage 3（本地 H3 升维）**：将 `reference.png`（或 `code_video.mp4 + reference.png` 走 `MiniMax-H3-ref2va`）送进本地 Spark `MiniMax-H3` 拍活出电影级材质与动态，文字与标注仍交代码层叠放。
3. **四层零版权「自有混合媒材素材库」建设规范（借鉴 `HarvardX MCB80.1x`）与人体防恐怖谷硬门禁**：
   - 不再局限于单一画风，按讲解内容从本地素材库按需混剪四类高辨识度原语，每 `3–5s` 推进一次视觉状态：
     1. **微观物体用桌面水彩剪纸定格**（暖白桌面 `#F3EFE7` + 纸片投影 + 紫/蓝功能编码）：**仅限细胞膜、离子通道、钠钾泵、RC 电路等微观/抽象结构**；
     2. **人体部位强制去写实化（严禁红肉剥皮解剖恐怖谷）**：凡画面含手臂、手掌、头部或躯干，**严禁把写实水彩肌肉或半透明剥皮套在人体上**；一律只许走「极简黑白/墨线轮廓手（学 HarvardX 00:54）」「低饱和扁平几何剪影」或「完整正常皮肤实拍」三选一。送生图/视频模型前必须通过代码级黑名单拦截 `anatomical forearm|muscle fibers|exposed muscle|translucent skin|peeled skin|flesh|tendon|blood`，命中直接阻断；
     3. **黑白高反差钢笔漫画**（深黑底 `#08090B` + 纯白木刻线稿）：讲神经元跳跃传导与突触脉冲；
     4. **扁平手绘水粉抽象动效**（深藏青 `#112445` vs 雾霾蓝 `#3D5F91` + 珊瑚门控）+ **白底 Guided Interactivity 交互仿真 + 公共领域 16mm 科普老片**。

---

## 13 · 双机 GPU 并发加速（Windows RTX 5070 Ti + DGX Spark GB10）

实测同款 MiniMax H3 4-step Turbo（`1024×576×124f`）两台主机已打通统一动态抢单队列 `scripts/multi_node_h3.py`：
- **`win`（`thursday-win` WSL2 · RTX 5070 Ti 16 GB GDDR7 + `comfyui-fp4`）**：实测冷启动 `135.4s`、热态 `134.5–134.6s`（方差 `<1s`，独立 systemd 单元 `comfyui-8199.service` 自动按需拉起，不碰 `8188`）。**1–3 条少量镜头直接 `--workers win` 最快**；同时配音（`Qwen3-TTS`）与 `faster-whisper` 也优先跑在 `thursday-win`。
- **`spark`（`spark-ts` · NVIDIA GB10 121 GB 统一内存）**：热态 `164–270s/条`（`/free` 卸载后冷启动重载 `40 GB` 模型约 `447s`），连续跑批时建议不中途卸载。
- **双机并发抢单（`--workers win,spark`）**：`4` 条以上大批量底片通过共享队列动态抢单（快机多吃、慢机吃余量，实测双机并行已跑通），跑完自动清理远端临时输出（保护 Spark 磁盘）并双向 `POST /free` 释放显存：
  ```bash
  python3 scripts/multi_node_h3.py --check
  python3 scripts/multi_node_h3.py --manifest jobs.json --workers win,spark
  ```
