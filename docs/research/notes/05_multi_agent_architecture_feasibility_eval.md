# 多智能体架构、人机共创、工程可行性与评测设计（视频→前端动效代码管线，截至 2026-12）

> **核验标记说明（请报告撰写者务必保留）**
> - **[原文已抓取]**：本次会话直接抓取并阅读了原始页面。
> - **[检索摘要]**：论文/页面经搜索引擎确认存在（标题、arXiv 编号、URL 均出现在结果中），但具体数字来自搜索摘要，未能打开原文核对（本会话的网络策略屏蔽了 arxiv.org、cognition.ai、ai.google.dev、*.github.io 等域名）。引用数字前建议对原文再核一次。
> - **[未复核]**：来自研究者的背景知识，URL 为惯用的规范地址，本次会话**没有**通过检索或抓取确认；存在性把握较高，但细节、日期请自行核对。
> - **[二手来源]**：博客/聚合站，数字之间相互矛盾，仅作量级参考。
> - 检索日期：2026-12-04。

---

## 1. 多智能体框架与模式：何时有益、何时有害；三智能体非线性创意管线该怎么搭

### Takeaway
2025–2026 的共识是"多智能体的收益主要来自多花 token 与上下文隔离，而不是来自角色扮演"，失败多数出在系统设计（规格、智能体间错位、验证缺失）而非模型本身。对本项目，推荐"单一编排者 + 共享工件（blackboard）+ 智能体作为工具 + 单线程写代码 + 独立的渲染验证器"，而不是三个对等智能体自由对话。

### Cited Findings

**何时有益 / 有害（实证与一线经验）**
- Anthropic《How we built our multi-agent research system》（2025-06-13）：智能体约消耗聊天 4 倍 token，多智能体约 15 倍；在 BrowseComp 分析中 token 用量单独解释约 80% 的性能方差；Opus 4 主控 + Sonnet 4 子智能体在内部研究评测上比单智能体 Opus 4 高 90.2%。**[原文已抓取]** — [Anthropic Engineering](https://www.anthropic.com/engineering/multi-agent-research-system)
- 同文：多智能体适合"高价值、可大量并行、信息量超出单一上下文窗口、工具繁多"的任务；需要共享上下文或智能体间依赖很多的任务（多数编码工作）不适合。**[原文已抓取]** — [Anthropic Engineering](https://www.anthropic.com/engineering/multi-agent-research-system)
- 同文的委派教训：指令含糊会让子智能体重复劳动或留下空白；每个子智能体需要明确的目标、输出格式、工具/来源指引、任务边界。子智能体可把结果写入外部工件，只向主控回传轻量引用，以减少信息损失和 token 开销。**[原文已抓取]** — [Anthropic Engineering](https://www.anthropic.com/engineering/multi-agent-research-system)
- MAST（Cemri 等，UC Berkeley，arXiv:2503.13657，2025-03；NeurIPS 2025 poster）：归纳出 14 种失败模式、3 大类——(i) 规格问题、(ii) 智能体间错位、(iii) 任务验证；标注一致性 Cohen's κ = 0.88；结论是失败往往源于系统设计而非仅是 LLM 局限，需要结构性重设计。注意版本差异：arXiv 列表页写"7 个框架、200+ 任务、6 名标注者"，v3 写"150 条 trace"。**[检索摘要]** — [arXiv 2503.13657](https://arxiv.org/abs/2503.13657v3)；[NeurIPS 2025](https://neurips.cc/virtual/2025/loc/san-diego/poster/121528)；[项目页](https://sky.cs.berkeley.edu/project/mast/)
- Cognition《Don't Build Multi-Agents》（Walden Yan，2025-06-12）：提出上下文工程原则，第一条是"共享上下文"；作者认为前两条原则几乎不该违背，违背它们的架构默认应排除。经典反例：Flappy Bird 被拆给两个子智能体，一个做出马里奥风格背景，另一个做出风格不搭的鸟。二手总结称核心问题是并行智能体做出相互冲突的隐含决策。**[检索摘要；原文域名被屏蔽，措辞未逐字核对]** — [Cognition](https://cognition.ai/blog/dont-build-multi-agents)；[jxnl 解读](https://jxnl.co/writing/2025/09/11/why-cognition-does-not-use-multi-agent-systems/)
- Cognition 后续《Multi-Agents: What's Actually Working》（2026-04-22）：原观察对"并行写入者群"依然成立；可行的是较窄的一类——多个智能体贡献智力（调研、评审），而"写"保持单线程。**[检索摘要；日期与要点来自搜索摘要和二手评论]** — [Cognition](https://cognition.ai/blog/multi-agents-working)
- 《Towards a Science of Scaling Agent Systems》（arXiv:2512.08296，2025-12）：5 种架构 × 3 个模型家族、共 180 种配置，匹配总推理 token 预算；单智能体基线准确率超过约 45% 后协作收益递减；固定预算下工具密集型任务受多智能体开销影响更大。v1 与 v2 报告的系数不同（β=-0.236 vs -0.404），引用时需指明版本。**[检索摘要]** — [arXiv 2512.08296](https://arxiv.org/html/2512.08296v2)
- LangChain 的调和性解读：Cognition 做的是耦合紧密的编码，Anthropic 做的是可分离的检索型研究；任务形态决定是否适合多智能体。**[检索摘要]** — [LangChain blog](https://blog.langchain.com/how-and-when-to-build-multi-agent-systems)

**框架与协议（事实性定位）**
- Claude Agent SDK：子智能体是主智能体可派生、处理聚焦子任务的独立实例，用 `agents` 参数在代码中定义，通过 `Agent` 工具调用；Skills 是文件系统工件（`.claude/skills/<name>/SKILL.md`），通过 `skills` 列表控制可用项。**[检索摘要]** — [subagents 文档](https://platform.claude.com/docs/en/agent-sdk/subagents)；[skills 文档](https://code.claude.com/docs/en/agent-sdk/skills)
- "子智能体不能再派生子智能体"的说法只在第三方教程中出现，未在官方页面确认。**[未确认]** — [tech-insider 教程](https://tech-insider.org/claude-agent-sdk-subagents-multi-agent-2026/)
- Anthropic《Building effective agents》（2024-12-19）：区分 workflow 与 agent，列出 prompt chaining、routing、parallelization、orchestrator-workers、evaluator-optimizer 等模式，主张从最简单方案起步。**[未复核]** — [Anthropic Engineering](https://www.anthropic.com/engineering/building-effective-agents)
- Anthropic《Effective context engineering for AI agents》（2025-09）。**[未复核]** — [Anthropic Engineering](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)
- OpenAI Agents SDK：两种多智能体组合方式——handoffs（控制权移交）与 agents-as-tools（主控保留控制权）。**[未复核]** — [OpenAI Agents SDK 文档](https://openai.github.io/openai-agents-python/multi_agent/)
- LangGraph（图状态机，显式共享 state、检查点、human-in-the-loop interrupt）。**[未复核]** — [LangGraph 文档](https://langchain-ai.github.io/langgraph/)
- AutoGen / AG2（对话式多智能体）。**[未复核]** — [AG2 文档](https://docs.ag2.ai/)
- CrewAI（角色 + 任务 + 流程）。**[未复核]** — [CrewAI 文档](https://docs.crewai.com/)
- MetaGPT（SOP 驱动、以结构化文档而非自由对话在角色间传递，arXiv:2308.00352）。**[未复核]** — [arXiv 2308.00352](https://arxiv.org/abs/2308.00352)
- Google ADK（Agent Development Kit）。**[未复核]** — [ADK 文档](https://google.github.io/adk-docs/)
- A2A（Agent2Agent 协议，跨厂商智能体互操作）与 MCP（Model Context Protocol，智能体到工具/数据）。**[未复核]** — [A2A](https://a2a-protocol.org/)；[MCP](https://modelcontextprotocol.io/)

### Inferences
- **本项目的三个"智能体"之间依赖很强**（意图 → 提示词 → 视频 → 运动规格 → 代码，且可回跳），按 Anthropic 与 Cognition 的标准都不属于"可并行的独立子任务"。因此多智能体的合理理由只有两个：(a) **上下文隔离**——长视频帧、追踪数据、渲染对比结果会淹没主上下文；(b) **独立验证**——MAST 第三类失败正是验证缺失。
- **推荐架构**：一个编排者持有与用户的完整对话；"生成"和"精修"作为 agents-as-tools 被调用（不用 handoff，因为 handoff 会把用户对话移交出去，破坏"非线性来回"）；所有阶段读写同一组带版本号的工件——`intent_brief.json`、`prompt + 参考资产`、`video_vN.mp4`、`motion_spec.json`、`code_vN/`、`diff_report_vN.json`。这等价于 blackboard，也对应 Anthropic 文中"结果写入外部工件、回传引用"。
- **"非线性"应实现为显式状态机上的回边**（如：用户看视频不满意 → 回到意图；精修发现视频中某运动 DOM 无法实现 → 回到生成并附带约束），而不是智能体之间自由聊天。LangGraph 类图框架或 Claude Agent SDK 的编排者循环都能表达；对学生团队，框架选型的重要性低于工件 schema 的设计。
- **写代码保持单线程**（Cognition 2026 的结论）；评审/critic 只读代码与渲染结果、输出结构化差异，不直接改代码。
- **预算预期**：若按 Anthropic 的 4×/15× 量级，再叠加视频帧输入，token 成本会明显高于单次对话式代码生成；评测时必须做"等 token 预算的单智能体基线"（见第 7 节），否则无法区分"架构收益"与"多花钱的收益"。
- A2A 对本项目基本不需要（三个智能体同进程、同团队）；MCP 适合把"提交视频任务""无头浏览器录制""点追踪"封装成工具。

### Gaps
- Cognition 两篇文章的原文未能打开，原则的逐字表述和 2026 文中的生产案例未核对。
- 各框架文档（OpenAI Agents SDK、LangGraph、AG2、CrewAI、ADK、A2A、MCP）在 2026-12 的最新版本号与 API 变化本次未检索，以上仅是定位性描述。
- 没有找到针对"创意类、带人类检查点的多阶段管线"的多智能体 vs 单智能体对照实验；现有对照研究集中在问答、编码与工具使用任务。

---

## 2. 面向设计 / 前端 / 视觉内容的多智能体与智能体系统：什么有效、什么失败

### Takeaway
在 UI-to-code 上，"grounding → planning → generation (+ judge)"的模块化分工和"渲染后比对再修"是主流且有效的套路；在视频/动画制作上，director–generator–critic 闭环被消融实验支持，且优于单纯"多抽几次选最好"。但与本项目完全同构的"扩散视频作为中间物 → LLM 写前端动效代码"的已发表系统，本次未检索到。

### Cited Findings

**UI / 前端生成的多智能体**
- ScreenCoder（arXiv:2507.22827，2025-07）：把 UI-to-code 拆成 grounding、planning、generation 三个可解释阶段的模块化多智能体框架。**[检索摘要]** — [arXiv 2507.22827](https://arxiv.org/pdf/2507.22827)
- UIOrchestra（Findings of EMNLP 2025）：布局描述、代码生成、差异分析三类智能体协作，含"差异分析"式的评审环节。**[检索摘要]** — [ACL Anthology](https://aclanthology.org/2025.findings-emnlp.150.pdf)
- MulFCoder（arXiv:2610.34418，2026-10）：Grounder / Planner / Writer / Judger 四角色，带 FastGate 验证步骤；评测时用无头浏览器把代码渲染成截图与真值截图比较。**[检索摘要]** — [arXiv 2610.34418](https://arxiv.org/html/2610.34418)
- MESCoder（arXiv:2611.01383，2026-11）：面向 React / Vue / Angular 的树状自纠正生成框架，针对只做 HTML 的方法忽略的编译与跨文件一致性问题。**[检索摘要]** — [arXiv 2611.01383](https://arxiv.org/abs/2611.01383)
- 《Bridging Design and Implementation: A Study of Multi-Agent LLM Architectures for Automated Front-End Generation》（ACM，DOI 10.1145/3793302.3793371）：存在性已确认，内容未读。**[仅确认存在]** — [ACM DL](https://dl.acm.org/doi/10.1145/3793302.3793371)
- 《Rubrics as Visual-Repair Context for Self-Evolving UI-to-Code Generation》（arXiv:2608.24138，2026-08）：以评分细则作为视觉修复上下文。**[仅确认存在]** — [arXiv 2608.24138](https://arxiv.org/pdf/2608.24138)
- VF-Coder《Coding with Eyes: Visual Feedback Unlocks Reliable GUI Code Generating and Debugging》（arXiv:2604.19750，2026-04）：视觉反馈在 Design2Code-Hard 上提升布局精度与视觉风格保真，但在文本类指标上略低于带文本增强的 Self-Revision。**[检索摘要]** — [arXiv 2604.19750](https://arxiv.org/pdf/2604.19750)

**动画 / 动效代码生成系统**
- Keyframer（Tseng、Cheng、Nichols，Apple，arXiv:2402.06071，2024-02）：自然语言 → GPT-4 生成 CSS 动画代码，使静态 SVG 动起来；先访谈 9 名专业设计师/工程师，再做 13 人、每人约 90 分钟的探索性研究；贡献了提示类型分类与"分解式"提示风格（用户持续调整提示）。发表会议本次未确认。**[检索摘要]** — [arXiv 2402.06071](https://arxiv.org/abs/2402.06071)；[Apple ML Research](https://machinelearning.apple.com/research/keyframer)
- LogoMotion（Liu、Kazi、Wei、Fisher、Langlois、Walker、Chilton，Columbia + Adobe，arXiv:2405.07065，2024-05）：视觉落地的代码合成给分层文档中的 logo 做动画；自调试步骤把目标布局与动画最后一帧对比，VLM 接收图像对 + bug 描述 + 原代码后给出修复；16 人用户评测。**[检索摘要]** — [arXiv 2405.07065](https://arxiv.org/abs/2405.07065v2)
- LogoMotion 的"程序修复修掉约 32% 动画错误、尝试次数 k 取 1–4"出自 HackerNoon 的转述，属二手数字，未对原文核实。**[二手来源]** — [HackerNoon](https://www.hackernoon.com/can-ai-fix-its-own-bugs-a-look-at-logomotions-self-refinement)
- AnyAni（Tianrun Qiu、Yuxin Ma，南方科技大学，arXiv:2506.21962，2025-06）：面向前端开发者的人机协作系统，用于创建动画效果并理解生成的代码；形成性研究 N=6，用户研究 9 人、两个任务对比基线并做半结构化访谈。样本小，结论为初步可用性。**[检索摘要]** — [arXiv 2506.21962](https://arxiv.org/pdf/2506.21962)
- MG-Gen（arXiv:2504.02361，2025-04）：单张栅格图像 → 动态图形；指出 LogoMotion、Keyframer 这类方法为静态 PDF/SVG 生成 JS/CSS 动画代码，但不能接受栅格图像。**[检索摘要]** — [arXiv 2504.02361](https://arxiv.org/pdf/2504.02361)

**"视频扩散作为中间物"的相邻工作**
- LiveSVG（arXiv:2605.30174，2026-05）：用视频扩散模型做零样本 SVG 动画；明确批评"LLM 代码合成无法表达精细的非刚性 Bézier 形变"，做法是把矢量几何直接拟合到显式生成的目标视频上（优化，而非写代码）。**[检索摘要]** — [arXiv 2605.30174](https://arxiv.org/abs/2605.30174)
- LiveSVG 的相关工作中提到 Vector Prism（Yun & Choo, 2025）：用 LLM/VLM 规划器决定各组如何运动，再生成 CSS/HTML 动画代码；是否用到视频扩散未确认。**[检索摘要，原论文未单独核实]** — [arXiv 2605.30174](https://arxiv.org/pdf/2605.30174)
- LINR Bridge（arXiv:2509.07484，2025-09）：通过 VSDS 利用 T2V 扩散先验给 SVG 做动画，非代码生成。**[检索摘要]** — [arXiv 2509.07484](https://arxiv.org/pdf/2509.07484)
- OmniLottie（CVPR 2026，arXiv:2603.02138）：参数化 Lottie token 的自回归模型，支持 Text-、Text-Image-、**Video-to-Lottie**；视频在这里是输入而非扩散生成的中间物。**[检索摘要]** — [CVPR 2026 Open Access](https://openaccess.thecvf.com/content/CVPR2026/papers/Yang_OmniLottie_Generating_Vector_Animations_via_Parameterized_Lottie_Tokens_CVPR_2026_paper.pdf)
- 实践者工具：diffusionstudio/lottie（用 Claude Code 或 Codex 生成可用于生产的 Lottie 动画的 GitHub 仓库）。**[仅确认存在]** — [GitHub](https://github.com/diffusionstudio/lottie)

**视频制作类 director–generator–critic**
- VOL-Agent（arXiv:2611.23950，2026-11）：critic VLM 审看输出视频并反馈给负责撰写的 VLM；消融显示去掉 critic 平均分从 4.149 降到 3.957；**best-of-N（放大到 N=6）仍不如反馈精修策略**。**[检索摘要]** — [arXiv 2611.23950](https://arxiv.org/html/2611.23950)
- Kubrick（arXiv:2408.10453，2024-08）：Director / Programmer / Reviewer 协作，中间截图和视频由 VLM-Reviewer 审查视觉质量与提示遵循度。**[检索摘要]** — [arXiv 2408.10453](https://arxiv.org/html/2408.10453)
- VQQA（arXiv:2603.12310，2026-03）：提问生成 → 问答 → 提示精修的智能体闭环，把 VLM 批评当作提示更新的"梯度"；设有 Global Selection，把每一轮生成的视频都拿回原始提示打分，而不是默认信任最后一轮。**[检索摘要]** — [arXiv 2603.12310](https://arxiv.org/pdf/2603.12310)
- Google Research 博文《Automating coherent long-form video generation》。**[仅确认存在]** — [Google Research](https://research.google/blog/coherent-long-form-video-generation/)

### Inferences
- 与本项目最接近的学术参照是 **LogoMotion（VLM 看渲染结果自修复）+ LiveSVG（扩散视频作为运动目标）+ AnimWeb-Bench 的 render-feedback 设定（见第 4 节）** 三者的组合。本次检索**没有发现**有人把"生成视频 → VLM/追踪分析 → DOM/CSS/GSAP 代码"完整串起来并发表，这对学生团队是一个可主张的新颖点；但"未检索到"不等于"不存在"，尤其 2026 下半年的 arXiv 更新很快。
- LiveSVG 的批评对本项目是直接警示：**非刚性形变类动效不该走"LLM 写代码"路线**，要么拟合/导出为资产（Lottie、视频、sprite），要么在意图阶段就排除。这支持题目里"或直接可嵌入资产"的双出口设计。
- VQQA 的 Global Selection 值得照抄：迭代精修会漂移，**每一轮都对照原始意图/参考视频打分并保留全局最优**，而不是交付最后一轮。
- VOL-Agent 的 best-of-N 结论提示：生成智能体不应只靠"多抽几条视频让人挑"，带批评的提示改写更有效；但对人类检查点而言，多候选仍有价值（见第 3 节）。

### Gaps
- UICopilot、DesignCoder 只在其他论文的引用里出现，未找到其原始论文；"Frontend Diffusion"未检索到任何结果，**不要引用**。
- 上述 UI 多智能体论文的具体分数、失败案例未读到原文。
- 商业"智能体式设计工具"（Figma、v0、Lovable、Framer 等在 2026 年的智能体/动效功能）本次未检索，没有可引用的事实。

---

## 3. 人机共创研究：意图引出、引导，以及视觉中间物的价值；动效交付痛点

### Takeaway
HCI 文献支持"生成前先引出意图（澄清问题、计划、草图）+ 生成中提供可比较的候选与可直接编辑的中间物"，且视频生成工具的用户明确想要在昂贵的视频生成前有一个便宜的可视预览。但"动效设计→工程交付"的痛点目前只找到从业者博客级证据，没有找到正式的访谈或实证研究。

### Cited Findings

**意图引出与表达**
- 《Elicitive User Interfaces: Designing How Users Shape Generative Interfaces》（arXiv:2609.23642，2026-09，预印本）：设计空间区分"生成之前"的技术（澄清问题、文本计划、低保真草图）与"嵌入生成结果之中"的技术（问号、空槽、备选项、可编辑面板）。**[检索摘要]** — [arXiv 2609.23642](https://arxiv.org/pdf/2609.23642)
- Intent Tagging（ACM DOI 10.1145/3706598.3713861，DOI 格式提示为 CHI 2025，会议未直接确认）：把意图标签作为 GUI 微提示；归纳三项核心挑战——AI 产出与用户意图错位、用户不知如何向 AI 表达意图、系统对多样创作流程支持不足。**[检索摘要]** — [ACM DL](https://dl.acm.org/doi/10.1145/3706598.3713861)
- Patchwork（CEUR workshop 论文）：LLM 以开放式问题引出意图；警告"Clippy 效应"——用户会反感过度主动的助手，因此需要某种模型来决定何时、就什么话题发问。**[检索摘要]** — [CEUR-WS Vol-3660](https://ceur-ws.org/Vol-3660/paper6.pdf)
- 《Imagining a Future of Designing with AI》（arXiv:2402.07342，2024-02）：用户意图是高层目标，往往含糊、只能部分观察，并在项目过程中演变。**[检索摘要]** — [arXiv 2402.07342](https://arxiv.org/pdf/2402.07342)
- 《How Systems Treat Intent: A Faceted Taxonomy of Intent for Human-AI Co-Creation》（arXiv:2611.30793，2026-11）：描述"对话式引出"——系统提开放式问题，答案累积成对用户需求的表示。**[检索摘要]** — [arXiv 2611.30793](https://arxiv.org/pdf/2611.30793)
- 《Feedforward in Generative AI: Opportunities for a Design Space》（arXiv:2502.14229，2025-02）与《Bridging Gulfs in UI Generation through Semantic Guidance》（arXiv:2601.19171，2026-01）。**[仅确认存在]** — [arXiv 2502.14229](https://arxiv.org/html/2502.14229v2)；[arXiv 2601.19171](https://arxiv.org/pdf/2601.19171)
- 《"If we misunderstand the client, we misspend 100 hours"》（arXiv:2506.11610，2025-06）：探讨对话式 AI 与回应类型用于信息引出。**[仅确认存在]** — [arXiv 2506.11610](https://arxiv.org/pdf/2506.11610)

**视觉中间物（关键帧 / 分镜 / 预览）**
- 《Rewriting Video: Text-Driven Reauthoring of Video Footage》（arXiv:2601.08565，2026-01）：12 名参与者中 8 人使用首帧编辑，因为它提供更可靠的控制；有参与者希望有分镜来**在昂贵的视频生成步骤之前预览关键帧**。**[检索摘要]** — [arXiv 2601.08565](https://arxiv.org/pdf/2601.08565)
- 《Designing with Cinematic Language: An Intent-Driven Approach to Human-AI Video Clip Co-Creation》（arXiv:2611.07377，2026-11）：工作流中用户先生成并比较关键帧，再选一个去生成视频；设计师表示缺乏把情绪意图映射到镜头选择的词汇。**[检索摘要]** — [arXiv 2611.07377](https://arxiv.org/pdf/2611.07377)
- Vidmento（CHI '26，arXiv:2601.22013）：按上下文生成关键帧，10 名创作者认为其视觉建议有助于扩展故事。**[检索摘要]** — [arXiv 2601.22013](https://arxiv.org/pdf/2601.22013)
- 《Narrative Keyframing for Generative Creative Writing》（UIST '26，arXiv:2608.10337）：以关键帧作为控制手段，12 名写作者的被试内实验对比角色表 + 聊天机器人基线。**[检索摘要]** — [arXiv 2608.10337](https://arxiv.org/pdf/2608.10337)
- CANVAS（arXiv:2604.13452，2026-04）：分镜关键帧质量强烈影响生成长视频的连贯性。**[检索摘要]** — [arXiv 2604.13452](https://arxiv.org/pdf/2604.13452)
- Keyframer 的研究发现用户采用"分解式"提示并持续迭代调整。**[检索摘要]** — [arXiv 2402.06071](https://arxiv.org/html/2402.06071v2)
- LogoMotion 的 16 人评测对比了"与代码相连的控件"与"纯提示"基线。**[检索摘要]** — [arXiv 2405.07065](https://arxiv.org/abs/2405.07065v2)

**动效交付痛点（仅从业者证据，属轶事级）**
- 静态交付工具难以传达动效，团队常以含糊备注代替规格；Figma 原型里的动画设置不会被 CSS / Framer Motion 读取；"快""中"这类描述主观且因开发者而异。**[二手来源]** — [Lenka Studio](https://lenkastudio.com/blog/how-to-build-figma-handoff-spec-complex-interactions)
- 常见规格字段：受影响属性、起止时间、缓动曲线；表格常含 duration / easing / delay，弹簧动画另加 stiffness / damping。**[二手来源]** — [knowledge-base 笔记](https://github.com/adamforrester/knowledge-base/blob/main/21-motion-spec-and-handoff.md)；[Medium: Motion design handovers made easy](https://medium.com/@paulvano/motion-design-handovers-made-easy-83cad5f2e12a)

### Inferences
- 用户想要"昂贵生成之前的便宜预览"这一发现，对本项目是**双刃**的：项目把视频本身当作"便宜的检查点"（相对于写代码再调试），但视频生成本身并不便宜也不快（见第 6 节）。更稳妥的检查点阶梯是：**文本运动简报 → 静态关键帧/首末帧 → 短视频 → 代码**，每升一级成本更高，允许用户在任一级回退。
- "缺乏词汇"的发现（镜头语言论文）对动效同样可能成立：设计师难以用 easing、stagger、overshoot 等术语描述意图，意图智能体应提供**示例库/参考片段选择**而非只问文字问题；同时遵循 Patchwork 的警告，限制澄清问题数量。
- 首帧编辑被多数用户用作可靠控制手段，提示生成智能体应优先走 **image-to-video（以真实 UI 截图为首帧）** 而不是纯 text-to-video，这也同时缓解文字乱码与布局漂移（见第 6 节）。
- 第 1 节的 `motion_spec.json` 可直接采用从业者规格表字段（property / start / end / easing / delay / spring 参数），同时作为人可读的检查点和交付物。

### Gaps
- **未找到**关于动效设计—工程交付痛点的同行评审访谈/问卷研究，也未找到"motion design tokens"的学术研究；这是全篇证据最弱的部分，报告中应如实表述为"从业者共识"。
- Luminate、DesignWeaver、Misty、GenQuery 等"多候选/设计空间探索"系统未在检索结果中出现，本次无法引用其结论；"展示多个变体能提升满意度"在本笔记中**没有直接的引用证据**。
- 上述多篇 HCI 论文的量化结果（量表得分、显著性）未读到；"视觉中间物提升控制感与满意度"目前是多篇定性发现的汇聚，不是单一对照实验的结论。
- moodboard / 参考图驱动提示的专门研究未检索。

---

## 4. 核心假设的证据：视觉目标是否让 LLM 写出更好的代码？LLM 在动效代码上是否特别弱？

### Takeaway
"LLM/VLM 在动效上明显弱于静态外观"已有 2026 年的两个专门基准直接支持；但同一批证据也对假设的后半段不利——**把视频直接喂给 VLM 并不能解决问题**（时间相似度最高仅 0.32，加帧率/原生视频只带来边际提升），真正有效的是"渲染后与参考视频比对"的反馈闭环。假设需要改写为：视频的价值主要在于充当**可度量的验证目标和人类检查点**，而非让模型"看一眼就写对"。

### Cited Findings

**动效是明确短板**
- Animation2Code（arXiv:2606.28593，2026-06）：1,069 对网页动画视频—HTML/CSS/JS 实现；SOTA VLM 代码可执行率近乎完美（最高 100.0%）、外观重建较强（相似度最高 0.84），但**时间相似度在所有模型和设定下都低（最高 0.32）**。**[检索摘要]** — [arXiv 2606.28593](https://arxiv.org/abs/2606.28593)；[HF 数据集](https://huggingface.co/datasets/anim2code/dataset)；[项目页](https://anya-ji.github.io/animation2code-website/)
- 同文：更丰富的时间信号（原生视频输入、更高 FPS）只带来边际提升；零样本、微调、迭代精修三种设定下失败都持续存在；作者认为模型依赖学到的代码模式而非仔细读取视频中的运动。**[检索摘要]** — [arXiv 2606.28593](https://arxiv.org/html/2606.28593v1)
- 同文：微调后的模型更常"在代码里声明了动画、但渲染结果中不可见"——静态渲染比例从零样本 4.4% 升到 LoRA 9.0%、全量 SFT 11.8%。**[检索摘要]** — [arXiv 2606.28593](https://arxiv.org/pdf/2606.28593)
- AnimWeb-Bench（arXiv:2611.09769，2026-11）：124 个真实网页、7 个应用领域、33 种动画类型，各带参考视频；评测 14 个 MLLM 和 3 个编码智能体；静态外观与动画分开计分，Animation Fidelity 通过跨帧追踪 UI 组件，比较其位置、尺寸、速度、外观。**[检索摘要]** — [arXiv 2611.09769](https://arxiv.org/abs/2611.09769)；[项目页](https://starry1001.github.io/AnimWeb-Bench-website/)
- 同文主要发现：复现动画远难于匹配静态外观；动画保真度普遍偏低，且随运动量增大而下降；**显式逐帧检查和渲染反馈能提升重建质量，渲染反馈主要惠及动画**——因为把渲染输出与参考视频比较能暴露只读代码看不出的运动错误。**[检索摘要]** — [arXiv 2611.09769](https://arxiv.org/html/2611.09769v1)
- CodingDINO（arXiv:2611.40817，2026-11）在 AnimWeb-Bench 上报告：静态 CLIP 分 0.915，速度分经修订从 0.241 升到 0.371。数字来自后续论文而非基准原文。**[检索摘要]** — [arXiv 2611.40817](https://arxiv.org/pdf/2611.40817)
- PRISM（arXiv:2605.19382，2026-05）：七个 LLM 从"执行成功"到"空间正确"平均下降约 41%——能跑的代码不等于视觉上正确。**[检索摘要]** — [arXiv 2605.19382](https://arxiv.org/pdf/2605.19382)
- Interaction2Code（arXiv:2411.03292，2024-11，后被 ASE 2025 接收）：127 个网页、374 个交互、15 类网页、31 类交互；MLLM 生成交互的表现逊于生成整页，易犯十类失败，对视觉上细微的交互表现差，仅给单模态视觉描述时对交互理解弱；提出失败感知提示、视觉显著性增强等四种改进策略。**[检索摘要]** — [arXiv 2411.03292](https://arxiv.org/abs/2411.03292v3)；[GitHub](https://github.com/WebPAI/Interaction2Code)

**视觉输入 / 视觉反馈 vs 文本**
- Design2Code（arXiv:2403.03163，2024-03）：模型主要短板是召回输入网页中的视觉元素与生成正确布局；文本增强提示（把页面文字元素抽出随截图一起给）在多数模型上显著提升，而很少有模型能有效自我修订。**[检索摘要]** — [arXiv 2403.03163](https://arxiv.org/abs/2403.03163)
- 但在更难的 Design2Code-Hard 子集（80 例）上，2026 年一篇论文的表格显示直接提示反而高于文本增强（Block 76.04 vs 73.47，Text 96.43 vs 93.70），即文本增强的收益并不普适。**[检索摘要]** — [arXiv 2604.19750](https://arxiv.org/pdf/2604.19750)
- DesignBench（arXiv:2506.06251，2025-06）在编辑与修复任务上得到相反方向的结论：**仅代码输入一致优于仅图像输入，多模态组合带来的额外提升很小**。**[检索摘要]** — [arXiv 2506.06251](https://arxiv.org/pdf/2506.06251v3)
- VF-Coder（2026-04）：视觉反馈提升布局精度与风格保真。**[检索摘要]** — [arXiv 2604.19750](https://arxiv.org/pdf/2604.19750)
- LiveSVG（2026-05）称 LLM 代码合成无法表达精细非刚性 Bézier 形变。**[检索摘要]** — [arXiv 2605.30174](https://arxiv.org/abs/2605.30174)

### Inferences
- **假设前半（LLM 强于布局、弱于高级动效）得到直接支持**：Animation2Code 的 0.84（外观）对 0.32（时间）和 AnimWeb-Bench 的"动画远难于静态"是目前最硬的证据，可作为项目立项依据直接引用。
- **假设后半（给一个视频目标，LLM 就能专注于忠实复现）只得到部分支持，且有反证**：
  - 反证：即便参考视频是**真实、干净、由代码渲染出来的**，VLM 的时间相似度仍然很低，加帧/原生视频几乎无用。扩散视频比这更脏（见第 6 节），直接"看视频写代码"只会更差。
  - 支持：渲染反馈闭环确实提高动画保真度（AnimWeb-Bench），视觉反馈提高布局保真（VF-Coder）。
  - 因此视频的价值要通过**(i) 把视频先转成显式结构化运动规格（追踪 + 曲线拟合，见第 5 节），绕开 VLM 的时间感知短板；(ii) 渲染—录制—比对闭环**来兑现。
- DesignBench 的结论提示精修阶段的输入设计：**修复时应同时给当前代码和结构化差异（"元素 A 在 t=0.3s 时 x 偏差 40px、缓动过快"），而不是只丢一张对比图**。
- 仍然没有任何研究直接回答项目最核心的对照问题："文本描述 → 代码" vs "文本 → 扩散视频 → 代码"哪个最终更符合人的意图。Animation2Code / AnimWeb-Bench 测的是"给定真值视频的复现保真度"，不是"意图满足度"。这是项目必须自己做的实验（第 7 节）。
- 还需警惕一个替代解释：模型在动效上弱，部分原因可能是文本提示本身对运动欠规格（Keyframer 观察到用户需要反复分解提示）。若是这样，一个结构化的文本运动规格可能拿到视频路线的大部分收益——应把"LLM + 结构化文本 motion spec（无视频）"列为基线。

### Gaps
- Animation2Code 与 AnimWeb-Bench 的逐模型分数表、帧采样设置、时间相似度的确切定义、是否含"纯文本描述输入"的消融，均未读到原文。
- 未找到 Sketch2Code 的检索结果（背景知识中其为 arXiv:2410.16232，**未复核**），"草图/视觉提示提升代码质量"的直接量化证据本次缺失。
- 没有找到关于 LLM 写 GSAP / Framer Motion / WAAPI 等具体库时错误率的基准或系统性的从业者报告。
- 0.32 这类指标的人类一致性上限未知（即"人写的复现能得多少分"），因此不能简单解读为"只达到 32%"。

---

## 5. 视频 → 代码的实用技术：分析、运动规格、渲染比对闭环与中间表示

### Takeaway
现有证据指向"不要让 VLM 直接从像素估计时间参数"，而应先用追踪/分割把视频变成显式轨迹，再拟合成结构化运动规格，最后由 LLM 把规格翻译成代码，并用无头浏览器录制后做逐帧与轨迹级比对。各个零件都有成熟开源实现，但把它们组合用于 UI 动效的端到端方案本次未找到公开先例。

### Cited Findings
- CoTracker3（Meta AI + Oxford，arXiv:2410.11831，2024-10；ICCV 2025）：基于 Transformer 的点追踪器，可追踪视频中任意点，对遮挡鲁棒；有离线模式（整段视频一次处理）与在线模式（16 帧滑窗、每步 8 新帧）；官方仓库支持 `torch.hub` 加载 `cotracker3_offline` / `cotracker3_online`，输出 `pred_tracks`（B×T×N×2）与 `pred_visibility`（B×T×N×1），可用 `grid_size` 做规则网格采样。**[检索摘要]** — [GitHub facebookresearch/co-tracker](https://github.com/facebookresearch/co-tracker)；[ICCV 2025 论文](https://openaccess.thecvf.com/content/ICCV2025/papers/Karaev_CoTracker3_Simpler_and_Better_Point_Tracking_by_Pseudo-Labelling_Real_Videos_ICCV_2025_paper.pdf)；[HF 模型](https://huggingface.co/facebook/cotracker3)
- AnimWeb-Bench 的 Animation Fidelity 就是"跨帧追踪 UI 组件，比较位置、尺寸、速度、外观"——即追踪式度量已被用于评测动效代码。**[检索摘要]** — [arXiv 2611.09769](https://arxiv.org/abs/2611.09769)
- AnimWeb-Bench：显式逐帧检查与渲染反馈（智能体把自己的输出渲染成视频并与参考比较）提高重建质量。**[检索摘要]** — [arXiv 2611.09769](https://arxiv.org/html/2611.09769v1)
- LogoMotion：把目标布局与动画最后一帧配对交给 VLM 找 bug 并修复——"末帧一致性检查"是一个便宜且有效的校验点。**[检索摘要]** — [arXiv 2405.07065](https://arxiv.org/pdf/2405.07065)
- Playwright 视频录制：`recordVideo` 选项接受 `dir` 与可选 `size`；未指定 size 时按视口缩放到 800×800 以内，未配置视口时默认 800×450；文档建议按需把视口设成与期望视频尺寸一致；Playwright Test 中可在 `use.video` 设置。**[检索摘要]** — [Playwright 文档](https://playwright.dev/docs/videos)
- Playwright 内置录像的编码器是硬编码的 VP8，有实践者为此改用 `page.screencast` 类方案。**[检索摘要，仅标题级信息]** — [DEV Community](https://dev.to/mutsuntsai/replacing-playwrights-hardcoded-vp8-encoder-a-deep-dive-into-pagescreencast-43ee)
- MulFCoder 等 UI-to-code 工作的标准评测做法：无头浏览器渲染成截图再与真值截图比较。**[检索摘要]** — [arXiv 2610.34418](https://arxiv.org/html/2610.34418)
- OmniLottie（CVPR 2026）提供 Video-to-Lottie 的学习式路线，可作为"直接可嵌入资产"出口的候选或对照。**[检索摘要]** — [arXiv 2603.02138](https://arxiv.org/pdf/2603.02138)
- 其他零件（均为背景知识，**[未复核]**）：SAM 2 视频分割 — [arXiv 2408.00714](https://arxiv.org/abs/2408.00714)；RAFT 光流 — [arXiv 2003.12039](https://arxiv.org/abs/2003.12039)；TAPIR 点追踪 — [arXiv 2306.08637](https://arxiv.org/abs/2306.08637)；LPIPS 感知距离 — [arXiv 1801.03924](https://arxiv.org/abs/1801.03924)；DINOv2 特征 — [arXiv 2304.07193](https://arxiv.org/abs/2304.07193)；Web Animations API — [MDN](https://developer.mozilla.org/en-US/docs/Web/API/Web_Animations_API)；GSAP — [gsap.com/docs](https://gsap.com/docs/v3/)；Lottie — [lottie.github.io](https://lottie.github.io/)；Theatre.js — [theatrejs.com](https://www.theatrejs.com/)；Rive — [rive.app/docs](https://rive.app/docs)

### Inferences（以下为工程建议，属推断，非已发表方案）
- **建议的分析流水线**：
  1. 解码并均匀密采样（动效通常 0.3–2 s，需要接近原生帧率才能辨别缓动；1 FPS 级的 VLM 默认采样对缓动拟合无意义）。
  2. 首帧用 VLM / 已知 DOM 结构标出"会动的元素"；若首帧就是自家 UI 截图（image-to-video），元素包围盒可直接从 DOM 拿到，这是相对通用视频理解的巨大优势。
  3. 用 SAM 类分割得到每个元素的 mask 序列，用 CoTracker3 在每个元素内撒点追踪；由点集拟合每帧的相似/仿射变换 → 得到 translate / scale / rotate 曲线；mask 内平均不透明度或颜色 → opacity / color 曲线。
  4. 对每条曲线做分段，拟合 cubic-bezier 或弹簧参数（最小二乘），并由各元素起始时刻的规律差推出 stagger。
  5. 输出 `motion_spec.json`：elements[] × tracks[]（property、keyframes、duration、delay、easing、拟合残差）。**残差大的轨道显式标记为"无法用变换解释"**，交给 VLM 做定性描述，或转入资产出口。
- **代码中间表示的选择**：WAAPI / CSS keyframes 与规格几乎一一对应，且可被程序化检视（`document.getAnimations()`）和确定性拖动时间轴（设置 `currentTime` 逐帧截图），**比录视频更适合做比对**——可避开录像帧率抖动和 VP8 压缩噪声。GSAP timeline 适合 stagger 与序列编排。Lottie / Rive 更适合作为"非 DOM 可实现"的资产出口。
- **比对闭环的度量分层**：(a) 末帧/首帧静态一致（最便宜，沿用 LogoMotion）；(b) 逐元素轨迹误差——对渲染结果跑同一套追踪，或直接从 DOM 读取 `getBoundingClientRect` 序列与规格比较（后者无需视觉模型）；(c) 时间对齐后的逐帧 SSIM / LPIPS / DINO；(d) VLM 裁判只用于定性项。Animation2Code 的结果提示**不要把 (d) 作为时间保真度的主判据**。
- 比对的对象应区分两层：**代码 vs 规格**（可精确、确定性）与**规格 vs 视频**（有拟合误差）。把两层误差分开报告，才能知道问题出在分析还是出在编码。
- 结构化差异报告应以文字/数值形式回灌给写代码的智能体（呼应 DesignBench"代码输入优于图像输入"的发现）。

### Gaps
- 未找到把 CoTracker / SAM 用于 **UI 动效** 轨迹抽取并拟合缓动曲线的公开论文或仓库；上述流水线的精度（尤其在扩散视频的抖动、形变、运动模糊下）完全未经验证，是项目最大的技术不确定性之一。
- SAM 3、TAPIR、RAFT 在 2026 年的最新版本与许可条款未检索。
- SSIM / LPIPS / DINO 对动效质量的人类相关性没有找到针对 UI 动效的验证研究。
- Gemini 等 VLM 的视频输入 token 计费（每帧 token 数、默认采样率）本次检索未取到官方数字，无法估算长视频分析的 token 成本。
- Theatre.js、Rive 状态机作为 LLM 输出目标的可行性没有检索到证据。

---

## 6. 已知失败模式与风险：不可实现的运动、时间不一致与文字乱码、成本与时延、性能与可访问性、版权

### Takeaway
最需要正视的三项风险是：(1) 扩散视频里的文字和细节在时间上不稳定，且可能包含 DOM 无法低成本实现的形变；(2) 视频生成按秒计费，各家价格差一个数量级，且二手价格信息相互矛盾、API 存续也不稳定（Sora API 据报已退役）；(3) 生成的动效默认既不保证走合成器线程，也不保证尊重 `prefers-reduced-motion`，必须作为精修阶段的硬约束。

### Cited Findings

**视频模型本身的缺陷**
- T2VTextBench（ICLR 2026 投稿）：评测屏上文字保真与时间一致性，所有模型在"准确生成屏上文字"上得分低于 0.43；文字渲染在时间变化（尤其几何变化）下崩坏。**[检索摘要]** — [OpenReview](https://openreview.net/pdf/0e7a714c94545b19996cc51e96d84a4f01f0cc4d.pdf)
- VidScribe（arXiv:2609.36598，2026-09）：覆盖文生视频、参考生视频、图生视频、视频编辑；现有系统常能保持内容可识别但**字形正确性失败**。**[检索摘要]** — [arXiv 2609.36598](https://arxiv.org/pdf/2609.36598)
- VTR-Bench（arXiv:2610.01499，2026-10）：视频生成模型视觉文字渲染的系统基准（面向一般场景文字而非界面）。**[检索摘要]** — [arXiv 2610.01499](https://arxiv.org/pdf/2610.01499)
- 《Faithful Where You Look: Anchor-Based Evaluation Hides Text Fabrication in Image-Conditioned Video Generation》（arXiv:2611.00079，2026-11）：标题直指图生视频中的文字捏造被基于锚点的评测掩盖。**[仅确认存在，内容未读]** — [arXiv 2611.00079](https://arxiv.org/pdf/2611.00079)
- LiveSVG：精细非刚性 Bézier 形变是 LLM 代码合成表达不了的一类运动。**[检索摘要]** — [arXiv 2605.30174](https://arxiv.org/abs/2605.30174)
- AnimWeb-Bench：动画保真度随运动量增加而下降。**[检索摘要]** — [项目页](https://starry1001.github.io/AnimWeb-Bench-website/)

**成本与时延（全部为二手来源，相互矛盾，务必对官方价目表复核）**
- Veo 3.1（Gemini API）：标准档含音频常见报价 $0.40/秒（720p/1080p）、$0.60/秒（4K）；Fast 档有 $0.15/秒 与 $0.10（720p）/$0.12（1080p）/$0.30（4K）两种说法；Lite 档 $0.05（720p）/$0.08（1080p）。**[二手来源，数字冲突]** — [apiframe](https://apiframe.ai/blog/ai-video-api-pricing-2026)；[devtk.ai](https://devtk.ai/en/blog/ai-video-generation-pricing-2026/)；[buildmvpfast](https://www.buildmvpfast.com/blog/ai-video-generation-api-sora-veo-runway-developer-2026)
- Gemini API 文档把 Veo 3.1 描述为生成 8 秒、720p/1080p/4K、带原生音频视频的模型；示例代码每 10 秒轮询一次操作（那是示例的 sleep 间隔，**不是**实测时延）。**[检索摘要]** — [Gemini API Veo 文档](https://ai.google.dev/gemini-api/docs/veo)
- Runway：按 credit 计费、$0.01/credit；Gen-4 Turbo 5 credits/秒（$0.05/秒），Gen-4.5 12 credits/秒（$0.12/秒）；Runway API 也转售 Veo 3.1，含音频 40 credits/秒（$0.40/秒）。**[二手来源]** — [buildmvpfast](https://www.buildmvpfast.com/blog/ai-video-generation-api-sora-veo-runway-developer-2026)
- Kling：报价分歧最大——Kling 3.0 无原生音频 $0.084（720p）/$0.112（1080p）/$0.42（4K）每秒，另有来源称 fal.ai 上约 $0.029/秒；Kling 2.5 Turbo $0.042（720p）/$0.07（1080p）。**[二手来源，数字冲突]** — [devtk.ai](https://devtk.ai/en/blog/ai-video-generation-pricing-2026/)；[hypeart](https://hypeart.ai/api-guides/ai-video-api-pricing-guide/)
- Sora 2：有来源称 Sora API 于 2026-09-24 退役；另一来源称截至 2026-11-30 微软 Azure OpenAI 页面仍列 Sora 2 为 $0.10/秒（720p）。退役前标准档 $0.10/秒（720p）、批处理 $0.05/秒，Sora 2 Pro $0.30–$0.70/秒。**[二手来源，未经 OpenAI 官方页面核实]** — [aibusinessweekly](https://aibusinessweekly.net/p/sora-pricing)
- 多智能体本身的 token 成本：约为聊天的 15 倍。**[原文已抓取]** — [Anthropic Engineering](https://www.anthropic.com/engineering/multi-agent-research-system)

**性能与可访问性**
- web.dev：用 transform 以外的属性移动元素的动画很可能慢；CSS 动画以及原生支持的 Web Animations 通常由合成器线程处理。**[检索摘要]** — [web.dev: High-performance CSS animations](https://web.dev/articles/animations-guide)；[web.dev: Animations and performance](https://web.dev/articles/animations-and-performance)
- Chrome 的 motion 指南：建议动画 opacity 与 transform（含独立变换属性）以留在合成器线程，优先 translate 而非 left/right/top/bottom；`prefers-reduced-motion` 的两种写法——策略是"完全不做动画"时用 `no-preference`，"仍运行但更温和（如更长时长）"时用 `reduce`。**[检索摘要]** — [developer.chrome.com motion guidance](https://developer.chrome.com/docs/modern-web-guidance/guides/ui-behaviors/motion)
- web.dev：`prefers-reduced-motion` 媒体查询用于检测用户是否请求减少动效，可据此构建减少动效的站点变体。**[检索摘要]** — [web.dev: prefers-reduced-motion](https://web.dev/prefers-reduced-motion)
- "transform/opacity 不触发 layout/paint，故 CLS 为 0 并利于 INP"是 Shopify 文档的厂商说法，非 web.dev 官方表述。**[二手来源]** — [Shopify dev docs](https://shopify.dev/docs/storefronts/themes/best-practices/performance/use-transform-for-animations)
- WCAG 2.2.2 Pause, Stop, Hide（A 级：自动开始、持续超过 5 秒、与其他内容并列呈现的运动内容须可暂停/停止/隐藏）与 2.3.3 Animation from Interactions（AAA 级：交互触发的运动动画可被禁用，除非必要）。**[未复核，来自背景知识，请对照 W3C 原文]** — [W3C Understanding 2.2.2](https://www.w3.org/WAI/WCAG22/Understanding/pause-stop-hide.html)；[W3C Understanding 2.3.3](https://www.w3.org/WAI/WCAG22/Understanding/animation-from-interactions.html)

**版权与许可**
- 美国版权局《Copyright and Artificial Intelligence》第二部分（可版权性），2025-01-29 发布：处理生成式 AI 产出的可版权性。**[检索摘要]** — [U.S. Copyright Office 公告](https://www.copyright.gov/newsnet/2025/1060.html)；[版权局 AI 专题页](https://www.copyright.gov/ai/)
- 律所解读：仅凭提示词不足以使用户成为产出的作者；人类创作的、在 AI 产出中可感知的部分，或对产出的创造性编排/修改可获保护；AI 仅作辅助时不影响可版权性；纯 AI 生成内容不受保护。**[检索摘要，律所二手解读]** — [Reed Smith](https://www.reedsmith.com/en/perspectives/2025/02/copyright-office-anticipated-part-two-report-ai-addressing-copyrightability)；[Crowell](https://www.crowell.com/en/insights/client-alerts/us-copyright-office-releases-part-2-of-artificial-intelligence-report-clarifying-copyrightability-of-generative-ai-outputs)

### Inferences
- **单次迭代成本的量级估算（基于上述二手单价的算术，非官方报价）**：一条 8 秒片段按 $0.40/秒约 $3.2，按 $0.05/秒约 $0.4。动效通常只需 2–4 秒，若 API 允许更短时长，成本可进一步降低；但每个用户任务往往要多候选 × 多轮，视频费用很容易超过 LLM token 费用。学生项目建议默认用最低档/Fast 档做探索，仅在用户确认方向后再用高档。
- **供应商锁定风险是真实的**：Sora API 据报在 2026 年内退役，生成智能体必须做成提供方无关的适配层（统一的 submit / poll / fetch 接口），并把模型名与版本写入每个工件的元数据以保证可复现。
- **文字乱码的缓解**：既然视频里的文字不可信，管线应规定——**文本内容、字体、颜色、布局一律取自原始 DOM/设计稿，视频只提供"运动"信息**。这与第 5 节"只从视频抽取变换轨迹"一致，也让文字乱码从致命问题降级为可忽略噪声。
- **"可实现性闸门"** 应放在人类检查点之前或同时：对每条候选视频先跑追踪拟合，报告"变换可解释比例"（低残差轨道占比）。低分视频提示用户"这个效果只能以视频/Lottie 资产形式嵌入，或需重新生成"，避免用户选中一个做不出来的效果后才失望。还可以把约束前置到生成提示中（"仅刚体平移/缩放/旋转/淡入淡出，镜头固定，无运动模糊"）。
- **性能与可访问性应作为精修智能体的自动检查项**而非事后建议：(a) lint 动画属性白名单（transform / opacity 优先）；(b) 必须生成 `prefers-reduced-motion` 分支；(c) 自动循环或超过 5 秒的效果必须带暂停控制；(d) 用 Playwright 采集性能 trace 检查掉帧/长任务。扩散视频倾向于产出华丽、大位移、长时长的运动，恰好与这些准则冲突。
- **版权**：用户上传的参考视频/Awwwards 录屏可能受版权保护；项目应区分"参考他人作品的运动风格"（风险较低但非零）与"复刻具体视觉资产"。按版权局立场，纯提示生成的视频本身可能不受保护，而最终由人参与修改的代码更可能含可保护的人类创作成分——这是合理推断，不是法律意见。

### Gaps
- **没有任何一个视频 API 的官方价目表在本次会话中被直接核实**（ai.google.dev 被屏蔽）；所有价格均为二手且相互矛盾。报告中若给出价格，必须注明"据第三方汇总、截至 2026-12 初、需以官方页面为准"。
- 各 API 的**实际生成时延**（每条片段多少秒/分钟）没有找到可靠数字。
- 没有找到专门评测"视频模型生成 UI/屏幕录制类内容"的基准；文字渲染基准针对的是一般场景文字，UI 小字号、细线条、控件稳定性的失败率未知。
- Veo / Runway / Kling 等在 2026 年的商用条款、产出归属、训练数据使用条款未检索到。
- 中国、欧盟对 AI 生成内容的版权与标识要求（如生成内容标识义务）本次未检索，若项目在国内落地需单独补查。
- Core Web Vitals（INP / CLS）与动画关系的 web.dev 官方表述未直接取到，只有厂商文档的说法。

---

## 7. 评测设计：基准/数据集、自动指标、用户研究、基线

### Takeaway
不必从零造基准：Animation2Code（1,069 对）与 AnimWeb-Bench（124 页，追踪式动画保真度）可直接复用来评测"视频→代码"这一半；项目自己必须补的是它们都不覆盖的另一半——"意图→最终效果"的满足度，以及"扩散视频中间物是否真的比纯文本路线好"的等预算对照。

### Cited Findings
- Animation2Code：1,069 对视频—HTML/CSS/JS；指标包含代码执行率、外观相似度、时间相似度；数据集已公开在 Hugging Face。**[检索摘要]** — [arXiv 2606.28593](https://arxiv.org/abs/2606.28593)；[HF 数据集](https://huggingface.co/datasets/anim2code/dataset)
- AnimWeb-Bench：124 个真实网页、33 种动画类型；静态外观与动画保真度分开计分，后者追踪 UI 组件的位置、尺寸、速度、外观；评测了 14 个 MLLM 与 3 个编码智能体，并含渲染反馈设定；代码与数据经 arXiv 页面链接公开。**[检索摘要]** — [arXiv 2611.09769](https://arxiv.org/abs/2611.09769)
- Animation2Code 作者指出 WebVR 是最接近的既有基准，但其针对网页上的用户交互而非动画。**[检索摘要]** — [arXiv 2606.28593](https://arxiv.org/html/2606.28593)
- Interaction2Code：127 页、374 个交互，并带 MLLM 生成网页的失败标注。**[检索摘要]** — [arXiv 2411.03292](https://arxiv.org/abs/2411.03292v3)
- Design2Code 及其 Hard 子集（80 例）使用 Block、Text 等细粒度视觉指标。**[检索摘要]** — [arXiv 2403.03163](https://arxiv.org/abs/2403.03163)
- Anthropic：评测可从约 20 个查询的小集合起步，因为早期效应量大、少量样本就能看出差异；用单一裁判提示输出 0.0–1.0 分加通过/不通过，与人工判断最一致；人工测试仍能发现自动评测漏掉的边界情况。**[原文已抓取]** — [Anthropic Engineering](https://www.anthropic.com/engineering/multi-agent-research-system)
- MAST 提供与分类法配套、经验证的 LLM-as-a-Judge 标注流水线，可用于给多智能体 trace 标失败模式。**[检索摘要]** — [arXiv 2503.13657](https://arxiv.org/abs/2503.13657v3)
- 《Towards a Science of Scaling Agent Systems》的方法学：单/多智能体配置匹配总推理 token 预算与工具访问，以隔离协作效应。**[检索摘要]** — [arXiv 2512.08296](https://arxiv.org/html/2512.08296v2)
- VOL-Agent 的对照方式：反馈精修 vs best-of-N（N 至 6）。**[检索摘要]** — [arXiv 2611.23950](https://arxiv.org/html/2611.23950)
- VQQA：每轮产出都对照原始提示打分并做全局选择。**[检索摘要]** — [arXiv 2603.12310](https://arxiv.org/pdf/2603.12310)
- HCI 研究的常见规模与设计可作参照：Keyframer 13 人 × 90 分钟探索性研究；LogoMotion 16 人对比控件 vs 纯提示；AnyAni 9 人两任务对比基线 + 半结构化访谈；Narrative Keyframing 12 人被试内对比。**[检索摘要]** — [Keyframer](https://arxiv.org/abs/2402.06071)；[LogoMotion](https://arxiv.org/abs/2405.07065v2)；[AnyAni](https://arxiv.org/pdf/2506.21962)；[Narrative Keyframing](https://arxiv.org/pdf/2608.10337)
- Animation2Code 报告"代码声明了动画但渲染中不可见"的静态渲染比例（4.4%–11.8%），说明"可执行率"不足以作为指标，需要单独统计"无可见运动"的比例。**[检索摘要]** — [arXiv 2606.28593](https://arxiv.org/pdf/2606.28593)

### Inferences（评测方案建议）
- **两段式评测，分开回答两个问题**：
  - **E1 复现保真度（视频→代码）**：直接在 Animation2Code / AnimWeb-Bench 的子集上跑精修智能体，与论文报告的模型结果对比。优点是有真值代码、有现成指标、可与文献对齐。应报告：可执行率、无可见运动率、静态外观分、动画/时间分、每任务 token 与耗时、迭代轮数—得分曲线。
  - **E2 意图满足度（文本意图→最终效果）**：自建 30–60 条动效意图描述（由真值效果反向撰写，覆盖入场、悬停、滚动触发、stagger 列表、页面转场、加载等类别，分刚体可实现/含形变两档），由人评判最终效果与意图的匹配。
- **基线矩阵（E2，全部匹配总 token + 视频费用预算，并报告成本）**：
  - B0 纯文本 → LLM 一次生成；
  - B1 纯文本 → LLM + 渲染自检循环（无视频目标）；
  - B2 纯文本 → LLM 先写结构化文本 motion spec → 代码（无视频）——检验"收益是否只是来自显式规格"；
  - B3 真实参考视频（真值录屏）→ 代码——上界，隔离扩散视频噪声的影响；
  - B4 扩散视频 → VLM 直接看帧写代码；
  - B5 扩散视频 → 追踪拟合 motion spec → 代码 + 渲染比对闭环（完整系统）；
  - B6 完整系统的单智能体版（同工具、同预算、无角色拆分）——检验多智能体架构本身的贡献。
  - B3 − B5 的差距 = 扩散视频质量的代价；B5 − B2 的差距 = 视频中间物的净收益；B5 − B6 = 架构收益。
- **自动指标**：除沿用基准指标外，增加 (a) 追踪轨迹误差与时间对齐误差（先做首动帧对齐）；(b) 缓动/时长参数误差（当有真值代码时可直接比较参数）；(c) "变换可解释比例"（第 6 节的可实现性分数）；(d) 性能与可访问性合规率（属性白名单、reduced-motion 分支、掉帧）；(e) 生成视频的可用率（多少条候选通过可实现性闸门）。自动指标需用一小批人工评分做相关性校验，尤其是时间类指标。
- **用户研究**：被试内设计，N≈12–16（与上列 HCI 论文同量级），条件为"纯文本对话生成代码"对"完整系统（含视频检查点）"，任务顺序与条件拉丁方平衡。测量：完成时间、迭代次数、主观控制感/满意度/工作负荷量表、结果与自述意图的匹配评分、第三方盲评保真度；访谈关注"视频检查点是否改变了你对想要什么的认识""何时想跳过视频"。要区分设计师与前端工程师两类被试，因为交付痛点来自两者之间。
- **过程评测**：用 MAST 类别给系统 trace 标失败模式，统计规格/错位/验证三类占比，作为架构迭代依据；并记录每次"回边"（回退到上游阶段）的触发原因与频次，量化"非线性"是否真的被用到。
- **自建数据的来源**：CodePen / Awwwards 类效果可作为真值，但需逐条确认许可（CodePen 公开 pen 默认许可、Awwwards 作品多为受版权保护的商业站点）——许可条款本次未核实，属待办。优先复用已公开的两个基准可规避这一问题。
- 起步阶段按 Anthropic 的建议用约 20 条用例即可发现大效应，不必一开始就追求规模。

### Gaps
- Animation2Code / AnimWeb-Bench 的数据许可、动画来源（是否来自 CodePen 等）、指标实现细节未读到，复用前需确认。
- 没有找到任何既有研究做过"扩散视频中间物 vs 纯文本"的对照，因此无法预估效应量与所需样本量。
- CodePen、Awwwards 的内容许可条款本次未检索。
- 时间相似度等自动指标与人类感知（"这个缓动感觉对不对"）的相关性没有找到 UI 动效领域的验证研究，自动指标的效度需项目自行验证。
- 适用于创意工具的标准化量表（如创造力支持类量表）的具体选择与文献出处本次未检索，报告中引用前需补查。
