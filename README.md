# Video-to-UI

扩散模型驱动的 AI 辅助高级前端动效制作：用参考素材和提示词让视频模型生成一段动效演示，把它量化成显式的“动效规格”，再实现为前端代码，并逐帧与视频比对验收。

第一阶段（复现开源基线 [motion2code](https://github.com/lovisdotio/motion2code)、搭好评测工具）已完成。第二阶段的前提实验（现成的视频模型能否画出可用的界面动效）已完成，“关键状态加视频 → 规格 → 代码”的主链路有了能跑通的第一版。

## 怎么用：一个给智能体的 skill

这个项目的使用方式是一个 skill：[`skills/video-to-ui/SKILL.md`](skills/video-to-ui/SKILL.md)。把它交给一个编码智能体（Claude Code，或接了别的模型的同类工具），智能体按其中的指令走完整个流程：和人确认需求，在页面上定出动效经过的几个关键状态，生成一段演示视频给人看，再用 `v2ui` 把“页面的关键状态”和“这段视频”合成一个会动的真网页。

项目的重心是用代码难以实现的复杂特效（粒子、流体、碎裂、形变）。skill 让智能体先判断走哪条路：画面里要出现页面上没有的东西，走**素材路线**，生成的视频本身就是特效，叠在真实页面上播放；动的是页面元素本身，走**代码路线**，写成 GSAP 代码和动效规格。skill 里另有两份参考文档，讲怎么把用户的话理解到位并写成具体的提示词，以及怎么判断需要哪些素材。

分工：

| 谁 | 做什么 |
|---|---|
| 智能体，按 skill 的指令 | 理解需求；在页面上定关键状态；写视频提示词；判断结果、决定是否重来；按人的意见改规格 |
| `v2ui` 命令 | 导出各状态的画面；提交视频生成；从视频里读出顺序和节奏；写出规格和页面；渲染 |
| 人 | 在三处确认：关键状态、花积分之前、交付之前；最终的时长和缓动由人定 |

skill 用到的命令：素材路线是 `v2ui frame`、`v2ui generate`、`v2ui effect`、`v2ui render`；代码路线是 `v2ui page`、`v2ui states`、`v2ui prompt`、`v2ui generate`、`v2ui build`、`v2ui render`、`v2ui compile`。用法都写在 skill 里。

`src/v2ui/intent.py` 里另有一条不经过智能体的路：直接调一次大模型（DeepSeek，环境变量 `DEEPSEEK_API_KEY`）由“页面加一句话需求”得到关键状态，供脚本化运行使用。

## 调研

| 文档 | 内容 |
|---|---|
| [背景调研](docs/research/扩散模型驱动前端动效调研.md) | 第一轮调研：假设检验、竞品、可行性、架构与评测方案 |
| [补充调研：核实与修订](docs/research/补充调研_核实与修订.md) | 对照原文核实第一轮的数字，列出更正；新增 fal 托管端点、oil-motion 等竞品；修订后的定位与下一步 |
| [ReFrameVideo 借鉴思路](docs/research/ReFrameVideo借鉴思路.md) | 生成与修改环节可借鉴的三条思路，只借鉴方法，不搬运代码 |
| [H3 接入与 LoRA 路线](docs/research/H3接入与LoRA路线.md) | MiniMax H3 的接口、价格、开放权重与许可，界面动效 LoRA 的训练途径 |
| [中文社区调研](docs/research/notes/10_中文社区调研.md) | 中文圈的相关产品、仓库、教程与痛点。只查成了掘金、必应中文和 GitHub；B 站、公众号、小红书、知乎没有查成 |

两轮调研结论冲突时，以补充调研为准。各轮的原始笔记在 [`docs/research/notes/`](docs/research/notes/)，01–05 属于第一轮，06–08 属于补充调研，09 是 H3 的接口与权重，10 是中文社区调研。

## 实验

| 实验 | 状态 |
|---|---|
| [实验一：分数的上限和灵敏度](docs/experiments/metric_ceiling.md) | 完成，并据此修了时序分数 |
| [实验二：现成视频模型能否画出可用的界面动效](docs/experiments/ui_motion.md) | 共 35 条片段：过渡的类型和顺序都对、没有硬切；首尾帧模式下画面贴得住；时长和缓动不可信，时刻的偏差里有模型固定的倾向 |
| [主链路](docs/experiments/chain.md) | 关键状态加一段视频 → 规格 → 页面。44 份输入全部建出内容正确的页面；输入真实录屏时时序相关平均 0.93，输入生成的视频时 0.39 |
| [时长与缓动的恢复](docs/experiments/durations.md) | 开始时刻、时长、缓动从视频里一起拟合：输入真实录屏时时序相关平均从 0.66 升到 0.92；输入生成的视频时从 0.12 升到 0.39，受限于视频自己的节奏 |
| [实验三：复杂特效（素材路线）](docs/experiments/effects.md) | 生成的视频本身作为特效层，两端锚定在真实页面上。十一种特效各一条，都得到了连贯、贴住页面的特效；材质、小元素的指认、越界和颜色上有偏差 |
| [实验四：生产模型能不能担任这个智能体](docs/experiments/agent_model.md) | 让 deepseek-flash 读 skill 的说明，对六句模糊的需求做理解、选风格、判断素材、写提示词。72 项可数的检查通过 70 项，六条理解读下来都对；取三条去生成，风格和动作都按它写的出来了。另加了自动比价（`v2ui quote`），因为优惠是限时的 |
| [实验五：把生成的特效复刻成代码](docs/experiments/recreate.md) | 把生成的视频当设计稿，用代码在真实页面上重写特效。线、光点、粒子这类屏幕原生的特效复刻得很像：几兆的画面帧变成 7 到 12 KB 的脚本，位置取自元素，强弱是可调的参数；全新的智能体只凭 skill 独立复刻了第二条。写实的液体只能近似到“形和动对、质感差一档”。已做成 skill 的一步（`v2ui strip`、`v2ui scaffold`） |

## 已定事项

- **架构**：以学界和一线经验支持的做法为准，目前是一个编排者按状态机推进，各角色作为工具被调用（见下文“架构”），不采用多个智能体自由对话的方式。“三个智能体”不是硬性要求，角色的数量和划分随证据调整。
- **视频只提供运动信息。** 视频模型不能逐像素复现给定的首帧，文字也不可靠。文字、字体、颜色和布局一律取自页面本身，在代码复刻时按页面还原，不从视频里读。
- **完整流程用一段较长的视频一次生成。** 因为片段的首帧对不上给定素材，多段短片拼不起来；一个包含多步的流程应当在同一段视频里连续呈现。
- **视频模型**：先用即梦上的 Seedance 2.5，通过即梦的命令行工具调用。MiniMax H3 的接口客户端保留，暂不使用。
- **界面动效 LoRA**：要做。先跑实验二，再按 [H3 接入与 LoRA 路线](docs/research/H3接入与LoRA路线.md)的顺序推进。
- **外部项目**：只借鉴思路和方法，不搬运代码。
- **许可证**：今后会开源，具体许可证暂未选定。

## 现状

| 部分 | 状态 |
|---|---|
| 视频分析、渲染、逐帧比对、页面契约检查（`v2ui` 命令行） | 可用，有测试 |
| motion2code 基线复现 | 完成，结果见 [`docs/baselines/motion2code.md`](docs/baselines/motion2code.md) |
| 主链路：页面快照、观察视频、生成规格、编译成页面、对照修正时刻 | 可用，有测试（`v2ui build`）。每一步的开始时刻、时长和缓动从视频里拟合。在一个五步流程和八个单步用例的 44 份输入上跑过 |
| 运行工作区、流程状态机 | 数据结构和校验可用，尚未接入主链路，也没有接入模型 |
| 视频生成后端：即梦（`src/v2ui/jimeng.py`） | 已用真实账号跑通一条，有不联网的测试 |
| 视频生成后端：MiniMax H3（`v2ui generate`） | 按接口文档写成，有不联网的测试，**尚未对真实接口调用过** |
| 给智能体的 skill（`skills/video-to-ui/`） | 已写成；各步的命令都单独跑通过，整套流程还没有由一个智能体从头到尾跑过 |
| `agents.py`、`pipeline.py` 里早期的三角色接口和状态机 | 未实现，已被 skill 的做法取代，保留待清理 |

## 安装

需要 Python 3.10+、Node.js（只用于下载 GSAP）、ffmpeg。

```bash
pip install -e ".[dev]"
```

```bash
python -m playwright install chromium
```

```bash
./scripts/setup_vendor.sh
```

最后一步把 GSAP 和 flubber 从 npm 下载到 `vendor/`。生成的页面按约定从公共 CDN 加载这两个库，渲染时 `v2ui` 用本地副本顶替，所以不依赖网络，结果可复现。

如果 Playwright 找不到浏览器，用环境变量 `V2UI_CHROMIUM` 指向 Chromium 可执行文件。

## 用法

```bash
v2ui study clip.mp4 -o out/study
```

把视频变成可以看的材料：每 0.25 秒一帧、硬切前后的帧、总览图、调色板、首尾帧是否衔接。

```bash
v2ui track clip.mp4 --color '#F3DE00' --stage-width 1920
```

逐帧输出某个纯色的包围盒。位置、尺寸和时间点靠它量出来，不靠目测。

```bash
v2ui check index.html --runtime
```

检查页面是否满足契约：`window.anim` 接口、脚本白名单、没有嵌入视频或位图、循环接缝、`seek` 是否确定、能否自动播放。

```bash
v2ui diff clip.mp4 index.html -o out/diff
```

逐帧比对源视频和代码。输出左右对照图、每个时间点的外观分数，以及整段的时序分数。

```bash
v2ui render index.html -o out/render.mp4
```

通过 `seek` 逐帧渲染成视频，不丢帧。

```bash
v2ui frame index.html --at 0 4 -o out/frames
```

导出页面在指定时刻的静帧，用来做视频模型的首帧和末帧。

```bash
v2ui build page.html --at 0 4 --clip clip.mp4 -o out/build
```

主链路：由“页面的各关键状态”和“一段视频”得到动效规格 `spec.json` 和可运行的页面 `index.html`。`--at` 是源页面处于各关键状态的时刻。内容取自页面，状态的顺序和每一步的开始时刻、时长、缓动取自视频。加 `--per-element` 会给每个元素单独定时序，能保住依次出现的顺序，但在生成的视频上不稳定。生成的视频里过渡通常偏长（已测片段的中位数约 1.4 倍），规格里写的是量到的值，是否缩短由人决定。

```bash
v2ui generate --first out/frames/frame_t000.000.png --last out/frames/frame_t004.000.png --prompt "..." --duration 4 --dry-run
```

用 MiniMax H3 从首末帧生成一段视频。**这一步按秒计费。** 带 `--dry-run` 只打印请求，不发送。需要环境变量 `MINIMAX_API_KEY`；默认用中国站，用国际站时设 `MINIMAX_API_BASE=https://api.minimax.io`。时长只能是 4 到 15 的整数秒。

## 页面契约

所有生成的动效页面都遵守同一个契约（沿用 motion2code），这样任何时刻都能确定地渲染、比对和测试：

```js
window.anim = { tl, duration, seek(t), play(from), pause() }   // seek(t) 是 t 的纯函数
```

- `index.html?t=6.5` 停在 6.5 秒，`?external=1` 不自动播放，不带参数则自动循环播放。
- 字体加载完并画出第 0 帧后，设置 `<html data-ready="1">`。
- `frame(duration)` 等于 `frame(0)`。
- 只加载 cdnjs 上的 GSAP 3、jsdelivr 上的 flubber 和 Google Fonts。

模板见 [`templates/index.html`](templates/index.html)。

## 两个分数

`v2ui diff` 把外观和时序分开打分，因为每一帧看起来都对的代码，仍然可能在错误的时刻运动。

- **外观**：在 192 像素宽的缩略图上算平均绝对差（0 到 255，越低越好，和 motion2code 的 `frame_diff.py` 口径一致）和分块 SSIM。
- **时序**：分别算源视频和代码“相邻两帧变化多少”的曲线，把硬切造成的尖峰削平，取两条曲线的皮尔逊相关系数，并报告对齐得最好的帧偏移。按源视频画面实际更新的帧率比对。

[实验一](docs/experiments/metric_ceiling.md)用已知误差的变体量过这两个分数的上限和灵敏度，并据此改了时序分数：

- 硬切被削平后再算相关。改之前，同样的运动错误在没有硬切时相关系数是 0.02，有硬切时仍是 0.999；改之后是 0.14。
- 源视频的画面每 2 到 4 帧才变一次时，按它的实际帧率比对，报告里的 `source_step` 是检测到的步长。改之前，12 fps 的源视频配上完全正确的代码只得 0.49–0.65；改之后是 0.998 以上。
- 旧算法的结果保留为 `raw_correlation`。

仍然存在的局限：

- 时序分数高于约 0.95 时，不能区分“完全正确”和“有小错”；小元素、短位移的场景尤其不灵敏。
- 平均差异的绝对值很小，缓动全错的版本也只有 2.74，不能拿它做合格线。
- “最佳偏移”会被没有出错的部分钉住，也会把缓动错误报成偏移。

## 架构

一个编排者按状态机逐阶段推进，三个角色作为工具被调用，结果都写进共享的、带版本的工作区，而不是在消息里互相传递。“非线性”体现为状态机里明确的回退边。只有 code 阶段写代码。

```text
intent → generate → study → spec → code → verify → deliver
                      │                      │
                      └→ asset → deliver     ├→ code      代码和规格不符
                                             ├→ spec      规格和视频不符
                                             ├→ generate  视频要求的效果代码做不到
                                             └→ intent    用户在检查点改了主意
```

| 模块 | 内容 |
|---|---|
| `src/v2ui/video.py`、`study.py` | 读视频、抽帧、检测硬切、调色板、颜色追踪 |
| `src/v2ui/browser.py` | 无头浏览器、CDN 本地替换、按契约驱动页面 |
| `src/v2ui/check.py`、`diff.py`、`render.py`、`metrics.py` | 契约检查、比对、渲染、指标 |
| `src/v2ui/spec.py` | `MotionSpec`：元素、镜头、关键帧轨道 |
| `src/v2ui/snapshot.py` | 页面在各关键状态下的快照：每个元素的位置、缩放、透明度、尺寸 |
| `src/v2ui/observe.py` | 把视频对齐到页面，读出它依次经过哪些状态、何时切换 |
| `src/v2ui/build.py` | 由快照和状态顺序生成规格，把规格编译成页面，按渲染结果修正时刻 |
| `src/v2ui/fit.py` | 把每一步的开始时刻、时长和缓动拟合到视频上 |
| `src/v2ui/chain.py` | 代码路线的主链路：取各关键状态、读视频、拟合、写出规格和页面 |
| `src/v2ui/asset.py` | 素材路线：把生成的片段做成两个页面状态之间的特效层 |
| `src/v2ui/intent.py`、`llm.py` | 关键状态的描述格式与校验、状态页面、视频提示词；可选的大模型直连 |
| `skills/video-to-ui/` | 给智能体的 skill：整套流程的指令 |
| `src/v2ui/workspace.py` | 一次运行的全部产物，带版本和来源 |
| `src/v2ui/jimeng.py`、`minimax.py` | 视频生成后端：即梦命令行、MiniMax H3 接口 |
| `src/v2ui/pipeline.py`、`agents.py` | 状态机、编排者、角色接口 |

## 测试

```bash
pytest
```

需要浏览器的测试在缺少 ffmpeg 或 `vendor/` 时自动跳过。

## 许可

本仓库今后会开源，许可证尚未选定。移植自 motion2code（MIT）的部分见 [`NOTICE`](NOTICE)。
