# 04 产品与开源工具版图:AI 前端生成 × AI Web/UI 动效设计(截至 2026-12-04)

> 研究方法说明(写作者必读)
> - 检索日期:2026-12-04。所有数字均为该日检索所得;"GitHub 实时页"表示我直接抓取了 github.com 仓库页,其余均来自搜索引擎返回的摘要(未能打开原页)。
> - **环境限制**:本会话的网络白名单只放行了 github.com;fal.ai、webflow.com、higgsfield.ai、motion.dev 等官方站点 WebFetch 均失败(ENOTFOUND)。因此除 GitHub 仓库外,**官方定价/功能页均未能逐页核对**,凡出自搜索摘要的条目标注 `[摘要]`,单一二手来源标注 `[单一来源]`,未能证实的标注 `[未核实]`。
> - 搜索结果中出现的若干模型名(Claude Opus 5.5、MiniMax "H3 Max"、Veo 4 等)按来源原文转述,未独立核实。
> - 未检索到的产品不代表不存在,见各节 Gaps。

---

## Q1. AI 应用/前端生成器(v0、Lovable、Bolt、Replit、Figma Make、Framer、Webflow、Stitch、Claude Design 等):高级动效能力如何?是否接受视频输入?

### Takeaway
主流 builder 的动效仍停留在"入场淡入 + hover + 简单滚动显现"层级,评论普遍指向"同质化 / AI slop";2026 年真正的动效增量来自设计工具侧(Figma Motion、Webflow GSAP Interactions + MCP、Framer Shaders/Agents),而不是 prompt-to-app 侧。没有找到任何主流 builder 把"视频"作为一等输入的证据(Gemini 系除外,见 Q2)。

### Cited Findings

**市场体量(说明"谁是巨头")**
- Lovable:2026-08 宣布 4 亿美元 C 轮,估值 133 亿美元;二手来源称 2026-09 年化收入 6 亿美元以上、约 800 万用户 `[摘要,二手聚合]` — [TechRepublic](https://www.techrepublic.com/article/news-lovable-400m-funding-13-3b-valuation/);[Inc](https://www.inc.com/moses-jeanfrancois/lovable-reached-13-billion-dollar-valuation-investors-betting-more-than-software-builder/91391805);[Sacra](https://www.sacra.com/c/lovable)
- Replit:2026-03 D 轮 4 亿美元、估值 90 亿美元;Sacra 估 2026-04 年化收入 5.25 亿美元 `[摘要]` — [tech-insider 对比文](https://tech-insider.org/replit-vs-lovable-vs-bolt-new-2026/)
- Bolt(StackBlitz):最近一次披露融资是 2025-01 B 轮 1.055 亿美元、估值 7 亿美元;约 4000 万美元 ARR 为 2025 年初旧数据 `[摘要]` — [tech-insider](https://tech-insider.org/replit-vs-lovable-vs-bolt-new-2026/)
- v0(Vercel):二手来源称 ARR 4200 万美元 `[摘要,单一来源]`;定价约 Free / $20–30/月,Lovable Free / $25–30/月,Replit Free / $25–40/月,Bolt 按 token 计费(均为第三方表格,未核对官方定价页) — [tech-insider](https://tech-insider.org/replit-vs-lovable-vs-bolt-new-2026/)

**动效能力与"AI slop"评价**
- 一篇 2026 对比文列出各家默认动画栈:v0 = Tailwind Animate,Bolt = CSS Transitions,Lovable = Framer Motion / GSAP `[摘要,无独立测试佐证]` — [DEV: v0 vs Bolt vs Lovable 2026](https://dev.to/bean_bean/v0dev-vs-boltnew-vs-lovable-the-complete-generative-ui-comparison-2026-klg)
- Vercel 社区帖抱怨 v0 输出"一贯地 generic,几乎没有动画或结构" — [Vercel Community](https://community.vercel.com/t/is-it-just-me-or-has-the-ui-quality-in-v0-gotten-worse/17893)
- UX 作者指出 Claude Design、Lovable、v0、Bolt 的产出"出自不同公司不同模型,却共享一种可识别的外观" — [UX Collective](https://uxdesign.cc/ai-design-isnt-ugly-it-s-fluent-and-thats-the-problem-131b2f4eb78c)
- Built In 将"AI design slop"定义为普遍依赖 AI 生成界面导致"通用、可互换"的体验 — [Built In](https://builtin.com/articles/ai-design-slop-era);UI 设计师的"slop = 没有作者的设计" — [Kosta Canatselis](https://world.hey.com/kostac/spot-the-slop-a-ui-designer-s-guide-to-fixing-ai-defaults-4c448c9c)
- 有作者明确把差距归因于动效:"AI 生成的网站与令人印象深刻的网站之间的差距不在于更好的 prompt 或框架,而在于 motion" `[摘要]` — [mejba.me](https://www.mejba.me/animated-hero-sections-ai-tools)
- Anthropic 官方文章承认模型会漂移到通用输出,形成用户所说的"AI slop 审美"(Inter/Roboto 字体、白底紫色渐变等),并以 frontend-design Skill 应对 — [Claude: Improving frontend design through Skills](https://claude.com/resources/articles/improving-frontend-design-through-skills)

**逐产品动效要点**
- **Figma Motion**(Config 2026,TechCrunch 报道日期 2026-06-24):画布内时间轴、关键帧、预设、easing/spring;Figma agent 可生成起点;Dev Mode 可将整条时间轴复制为 **CSS / JSON / React** 代码;同时发布 code layers 与 shaders — [Figma 博客](https://www.figma.com/blog/introducing-figma-motion/);[TechCrunch](https://techcrunch.com/2026/06/24/figma-adds-code-layers-support-for-animations-more-ai-features-in-new-update);[CMSWire](https://www.cmswire.com/digital-experience/figma-launches-code-layers-motion-at-config-2026/)
- **Figma Make 的短板**:论坛用户反馈让 Figma Make 复现 Figma Motion 里用 shader 做的动画"做不对",官方建议改走 Dev Mode / Figma MCP 导出规格 — [Figma Forum](https://forum.figma.com/suggest-a-feature-11/shaders-from-figma-motion-don-t-translate-to-figma-make-55432)
- **Webflow**:GSAP 驱动的 Interactions 已免费向所有用户开放并成为推荐版本;Webflow MCP 现在允许 agent "用原生 Webflow Interactions 给站点做动画";DevLink 导出支持 Interactions(2026-05-21 changelog) — [Webflow: Interactions/GSAP/MCP](https://webflow.com/blog/interactions-gsap-mcp);[Webflow help](https://help.webflow.com/hc/en-us/articles/46300264646803-Interactions-with-GSAP-vs-Classic-Interactions);[Webflow dev changelog](https://developers.webflow.com/home/changelog/2026/5/21)
- **Framer**:2025-05 发布 Wireframer / Workshop / Vector;Workshop 现已标注"被 Agents 取代而弃用";Shaders 可接受图片和视频输入(作为 shader 贴图,不是"视频→代码"),2026 年 Agent 增加 3D transform、模型选择器 `[摘要]` — [BusinessWire 2025-05-21](https://www.businesswire.com/news/home/20250521574932/en);[Framer Workshop 页](https://www.framer.com/updates/workshop)
- **Google Stitch**:2026-03-19 "Stitch 2.0"(无限画布、一次 5 屏、语音、可点击原型);有来源称 I/O 2026 后可"Animate"生成微交互式动效、且"更适合 web 而非 mobile" `[单一二手来源]`;导出路径各来源互相矛盾(HTML/Tailwind、Figma、React、Antigravity、Netlify) — [Google 博客](https://blog.google/innovation-and-ai/models-and-research/google-labs/stitch-ai-ui-design/);[SiliconANGLE](https://siliconangle.com/2026/03/19/google-upgrades-stitch-ai-interface-development-tool/);[Stitch updates](https://blog.google/innovation-and-ai/models-and-research/google-labs/stitch-updates/)
- **Claude Design(Anthropic Labs)**:2026-04-17 研究预览发布,生成设计系统/网站原型/幻灯片,可打包 handoff 给 Claude Code;含在 Pro/Max/Team/Enterprise 订阅内,无单独定价;检索结果未提及动效或视频输入 — [Anthropic](https://www.anthropic.com/news/claude-design-anthropic-labs);[VentureBeat](https://venturebeat.com/technology/anthropic-just-launched-claude-design-an-ai-tool-that-turns-prompts-into-prototypes-and-challenges-figma)
- **Replit "Animated Videos" artifact**:用 React + 网页动画库 + 自定义 Agent skills 生成程序化 motion graphics 并导出 MP4(720p/1080p,30/60fps);官方明确"不用 Remotion""不是 Runway/Sora 式 AI 生成视频";免费层可用 — [Replit Docs](https://docs.replit.com/references/artifact-types/animated-videos)
- **Magic Patterns**:YC 校友、a16z 参与的 400 万美元以上种子轮 `[第三方目录]`;评测称结果是"起点而非成品代码" — [tooldirectory.ai](https://tooldirectory.ai/tools/magic-patterns);[uxmagic 评测](https://uxmagic.ai/blog/magic-patterns-review)
- **Subframe**:评测给出约 $29/月/编辑者 Pro `[第三方,近似]` — [aisotools](https://aisotools.com/blog/subframe-review-2026);**Readdy**:评测称每次布局编辑耗 25 credits,设计师"花大量时间和聊天终端较劲只为修基础对齐" — [uxmagic Readdy 评测](https://uxmagic.ai/zh/blog/readdy-ai-review)

**中国产品**
- **百度秒哒**:截至 2026-07 累计服务 3500 万以上用户;2026-05-13 发布 3.0(原生 App 生成、企业版),WAIC 2026 发布 3.5;87% 创作者无代码背景。检索结果均未提动效能力 — [凤凰科技](https://tech.ifeng.com/c/8v6nRoqGe49);[同花顺](https://stock.10jqka.com.cn/20260911/c679828210.shtml)
- **字节 TRAE**:2025 年底年度报告称全球累计用户 600 万以上、月活约 160 万 — [腾讯新闻](https://news.qq.com/rain/a/20251229A065ZX00)
- **MasterGo**:提供 MCP Server 让 Cursor 读取画布数据生成代码;AI 生成页输出 TailwindCSS(React 项目用 Antd);"AI 快搭"支持 Vue/React + Element Plus/Ant Design;厂商宣称 D2C 还原度 85–90% 无独立来源 — [掘金:MasterGo + MCP](https://juejin.cn/post/7490407437071089683);[掘金:MasterGo AI](https://juejin.cn/post/7482801903589998633)
- **Pixso → Paico**:Paico 是原 Pixso AI 的升级,在 Pixso 内生成 UI,D2C 导出 HTML/Vue/React;评测指出 AI 生成的图层命名需人工整理 — [掘金:Claude Design/Stitch/Paico 实测](https://juejin.cn/post/7633719996837134377);[站酷](https://www.zcool.com.cn/article/ZMTc1MTc3Mg==.html)

### Inferences
- builder 巨头(Lovable/Replit/v0/Bolt)的竞争重心是全栈、部署、企业化,不是动效品质——动效是它们公认的弱项,也是"AI slop"观感的重要来源,团队定位的问题真实存在。
- 但"设计工具 → 代码"的动效通道在 2026 年被大厂补上了:Figma Motion(时间轴 → CSS/JSON/React)、Webflow(MCP 直接写 GSAP Interactions)。这些是"人工/agent 在时间轴上创作,再导出代码",与团队"视频扩散模型先出预览"是不同路径,但占据了同一批用户(设计师)的工作流入口。
- 没有主流 builder 把视频当作动效规格输入;这是空位,但 Q2 显示开源 skill 层已经有人在做。

### Gaps
- v0 / Lovable / Bolt 是否支持上传视频/录屏作为输入:专门检索无结果,**未能证实也未能证伪**。
- Onlook、Tempo、MGX、Cursor/Codex 浏览器工具、腾讯 CodeBuddy、蓝湖、即梦/可灵的网页动效相关功能:检索未返回可用资料。
- 各家官方定价页未能直接打开核对(网络限制),上文价格全部来自第三方。
- 没有找到针对"滚动驱动动画 / shader / 页面转场"的跨 builder 受控基准评测。

---

## Q2. 视频/录屏 → 代码工具:有哪些,怎么工作,效果如何?

### Takeaway
这是 2026 年下半年突然变热的一个开源小赛道,且**最接近团队方案的东西已经存在**:reanimate(3.2k★)、motion2code(375★,作者是 fal 的 Creative Engineer,示例源视频就是视频生成模型产出的)、motiscope(132★)、HyperFrames 的 `/reverse-any-video`(95.5k★ 仓库内的 skill)。共同范式是"抽帧/测量 → 规格 → agent 写代码 → 渲染回放 → 逐帧 diff → 迭代",而不是单次 VLM 看视频写代码。

### Cited Findings

**开源 skill / 插件(GitHub 实时页,2026-12-04)**
- **reanimate**(NiazMorshed2007,MIT,3.2k★ / 297 forks / 20 commits):Claude Code skill,输入"live site、录屏、mp4、gif 或 Lottie 文件";流程 Record(无头浏览器固定视口/帧率录制,同时抓取 CSS 与 Web Animations API 动画、逐帧元素位置,canvas/WebGL 则在虚拟时钟上抓 GPU 调用)→ Spec(每元素每属性一行:start、duration、from→to、easing、stagger)→ Build(按项目栈写 CSS / Framer Motion / GSAP / three.js)→ Verify(同法录制副本,对比 timing、easing、像素)→ Repeat(通常 2–5 轮)。保真度两档:"moves the same"(时序误差 80 ms 内、easing 族一致)与 "looks the same"(平均像素失配 ≤ 2%)。无需 API key;仅在 Claude Code 上测试过 — [GitHub](https://github.com/NiazMorshed2007/reanimate)
  - 自述局限:登录墙页面、YouTube、Loom 无法直接录制;"物理弹簧是从 overshoot 和 settle time 拟合的,不是从源读出的";它"克隆你指向的东西",字体/图片/代码版权归原所有者 — [GitHub](https://github.com/NiazMorshed2007/reanimate)
  - 第三方评测(GitTested):reanimate 与**不装 skill 的裸 Claude Code**在测试动画上都匹配了时序与外观;单人维护、尚无 release,不建议生产使用 `[摘要]` — [GitTested](https://gittested.com/reviews/reanimate/);传播来源 — [X @dr_cintas](https://x.com/dr_cintas/status/2119555538144911525);[Lockergnome](https://lockergnome.com/reanimate-claude-code-skill-clones-website-animations-frame-by-frame/)
- **motion2code**(lovisdotio / Lovis Odin,MIT,375★ / 35 forks,仅 2 commits):把 motion design 视频重建为"由一条 GSAP timeline 驱动的 inline SVG 形状";对网站/应用录屏则生成带 GSAP ScrollTrigger 的可交互站点。脚本链:`study_video.py`(每 0.25 s 抽帧、切点帧、contact sheet、调色板、loop 评分)→ agent 按契约 `window.anim = { tl, duration, seek(t), play, pause }` 写页面 → `frame_diff.py`(source|code 对比、逐时刻差异分、最差 5 个时刻)→ `check_anim.py`(契约、脚本白名单、禁止内嵌位图/视频、循环接缝、seek 确定性)→ `render_anim.py` → `side_by_side.py`。硬规则:"只用给定源视频:不得重新生成、不得内嵌、不得描摹其帧"。支持 Claude Code、Codex、Cursor、Copilot、Gemini CLI 等 — [GitHub](https://github.com/lovisdotio/motion2code)
  - **关键:源视频是 AI 视频模型生成的。** README:"The source videos were generated with MiniMax H3 Max on fal";二手列表称由 Claude Opus 5.5 重建 — [GitHub](https://github.com/lovisdotio/motion2code);[everydev.ai](https://www.everydev.ai/tools/motion2code)
  - 作者 2026-10-20 在 X 发布;被描述为 fal 的 Creative Engineer `[摘要]` — [X @OdinLovis](https://x.com/OdinLovis/status/2112536814745702788);[Codrops 演讲者介绍](https://tympanus.net/codrops/2026/09/03/more-three-js-speakers-more-ideas-from-paris/)
  - 搜索摘要显示 fal 上存在托管端点 **"Motion To Code (GSAP)"**:"把 prompt、图片或参考视频变成可编辑的 GSAP 动画,打包为单个自包含 HTML 页" `[摘要;fal.ai 无法打开,未核实定价与内部是否先生成视频]` — [fal llms.txt](https://fal.ai/models/fal-ai/motion-to-code/gsap/llms.txt)
- **motiscope**(KumarSashank,MIT,132★,二手来源称创建于 2026-07-08):输入仅限本地视频/GIF(不支持 URL);先用 ffmpeg 逐帧 motion-energy 曲线**测量**时长、拟合 cubic-bezier、分段、循环周期,再把按运动信号选出的关键帧交给模型识别元素,输出 GSAP / CSS / Framer Motion / Lottie;含 `/motiscope:rebuild-site` — [GitHub](https://github.com/KumarSashank/motiscope)
  - 自述"可可靠测量":时长、fps、分段边界、easing 形状、停顿、淡入淡出、stagger 方向、循环周期;"由帧估计":哪些元素在动、变换幅度、颜色、overshoot、弹簧刚度;"不可恢复":精确 bezier 控制点、亚像素/亚帧运动、真 3D 与 z-order、Lottie 矢量数据(建议生产级 Lottie 仍用 After Effects) — [GitHub](https://github.com/KumarSashank/motiscope)
- **HyperFrames**(HeyGen,Apache-2.0,95.5k★ / 9.0k forks):HTML/CSS/JS + 可 seek 动画 → 确定性 MP4;运行时支持 GSAP、CSS、Lottie、Three.js、Anime.js、WAAPI;`/reverse-any-video` skill 可"把任何视频文件重建为可编辑的 HyperFrames 项目"并逐帧对照原片,明确支持 motion graphics、口播、实拍和 **AI 生成素材** — [GitHub](https://github.com/heygen-com/hyperframes)
- **blueif16/ui-clone**:通过"系统化观察"捕获并重建网站 UI 与滚动动画 `[摘要,未打开]` — [GitHub](https://github.com/blueif16/ui-clone)
- **neoyngpt-video-to-code**(Claude 插件)`[仅见列表,未核实]` — [claudepluginhub](https://www.claudepluginhub.com/plugins/saurav-shakya-neoyngpt-video-to-code)

**截图/录屏转代码老牌项目**
- **abi/screenshot-to-code**:81.6k★ / 10.0k forks / 1,461 commits;输出 HTML+Tailwind、HTML+CSS、React+Tailwind、Vue+Tailwind、Bootstrap、Ionic+Tailwind;支持"对运行中的网站做录屏"生成原型,**视频模式要求 Gemini key**;托管版 screenshottocode.com 由 evolvAI LLC 运营(页面未列价格)。输出栈里没有任何动画库 — [GitHub](https://github.com/abi/screenshot-to-code)

**商业/托管产品**
- **Replay(replay.build)**:自称分析视频时间线理解用户流、交互、动画与状态变化,用 Gemini 从录屏重建 React/Next.js/Tailwind,"捕获 GSAP 动画";资料几乎全部是厂商自己在 dev.to 上的软文,未找到独立的动效保真度评测 — [dev.to(厂商账号)](https://dev.to/ma1orek/replay-vs-v0dev-2026-why-replay-is-the-best-ai-video-to-code-solution-for-complex-ui-4277);[Product Hunt](https://www.producthunt.com/products/replay-6/launches)
- **AnimSpec(animspec.ai)**:定位"面向 AI coding agent 的视频→动画代码/规格转换器",流程为 视频 → 结构化规格 → 多种代码格式;定价未检索到 `[来源是一份 SEO 规划文档与厂商博客,可信度低]` — [AnimSpec 博客](https://animspec.com/blog/video-to-prompt-for-coding-agents);[neura.market 文档](https://www.neura.market/directories/md-directory/evals-md-animspec-seo-monub26a)
- **Same.new / same.dev**:URL 输入的网站克隆 agent,不接受视频;目录评价"适合静态或简单站点,复杂动态界面吃力",2025 Q1 一篇评测称其对复杂站点的克隆不令人满意 — [everydev.ai](https://www.everydev.ai/tools/same-new);[Peerlist](https://peerlist.io/aristides/articles/how-to-clone-websites-q1-25)
- **"Flixly Motion to Code"**:GitTested 评测中被提到是宣称把短片重建为可编辑 Web 动画代码的托管产品 `[未核实:专门检索查无此产品]` — [GitTested](https://gittested.com/reviews/reanimate/)

**模型层约束(决定了为什么大家都做"抽帧+测量")**
- Claude 接受图片和 PDF,不接受视频文件,GIF 只读首帧;Gemini 原生收视频但默认每秒采样 1 帧,短 hover 过渡会被漏掉 `[摘要,来源为 AnimSpec 厂商博客]` — [AnimSpec 博客](https://animspec.com/blog/video-to-prompt-for-coding-agents)
- 教程范式一:录制整页滚动 → 上传 Gemini 3 Pro(thinking)产出设计规格 → 生成页面 → 导出到 Cursor/Bolt/Replit — [The Rundown](https://app.therundown.ai/guides/use-gemini-3-pro-to-turn-any-ui-you-love-into-a-working-landing-page)
- 教程范式二:"Gemini 视频 API 把识别变成描述,Claude Code 把描述变成代码" — [MindStudio](https://www.mindstudio.ai/blog/obsidian-3d-agent-memory-graph-gemini-video-api-claude-code)

### Inferences
- "视频 → 前端动效代码"的后半段(团队方案的 VLM 逆向环节)在开源层已有 4 个以上实现,且工程范式已收敛:**确定性 `seek(t)` 契约 + 抽帧测量 + 渲染回放逐帧 diff 闭环**。团队若只做"VLM 看视频写代码",没有闭环验证,将落后于现有开源基线。
- 这些工具的共同弱点(由其自述推出):弹簧/物理只能拟合、真 3D 与 z-order 不可恢复、精确缓动曲线不可恢复、仅适合"扁平 motion design / DOM 动画"——shader、粒子、WebGL 仍是硬骨头(reanimate 对 WebGL 的处理依赖抓取**活页面**的 GPU 调用,对纯视频输入无效)。
- GitTested "裸 Claude Code 也能做到"的结论意味着护城河不在 skill 本身,而在模型能力;纯 skill 形态难以商业化。
- 现有工具全部是 CLI/agent skill 形态,面向开发者;没有面向设计师的 GUI 产品(Replay/AnimSpec 证据太弱)。

### Gaps
- Google AI Studio 是否有官方"video to app"功能:检索只找到 Build mode 与标注功能,未找到官方视频→应用功能说明。
- 提取线上站点动画/CSS 的浏览器扩展:未检索到具体产品。
- fal Motion-to-Code 端点的定价、上线日期、内部管线(是否先调视频模型)未能核实。
- reanimate / motion2code 的创建日期、最近提交日期 GitHub 页未显示;各工具无独立的量化保真度基准。
- Firecrawl 系克隆器未检索。

---

## Q3. AI 动效设计工具(Rive、LottieFiles、Jitter、Spline、Unicorn Studio、Remotion、Higgsfield、shader、组件库…)

### Takeaway
动效工具厂商在 2026 年普遍走"LLM 直接写结构化动画表示"的路线(Lottie 专用语言+编译器、Rive Markup Language、Remotion/HyperFrames 的代码即视频、Higgsfield 的 code-to-video),**没有一家用视频扩散模型作为中间表示**;唯一的"视频→矢量动画"直接模型是学术界的 OmniLottie(CVPR 2026)。

### Cited Findings

**Lottie 生态**
- LottieFiles **Motion Copilot 2.0**(据搜索摘要于 2026-07-22 发布):在 Lottie Creator 内把自然语言想法变成完整、可编辑的动画 — [LottieFiles 博客](https://lottiefiles.com/blog/working-with-lottie-animations/introducing-motion-copilot-on-lottie-creator)
- **Lottie AI**:厂商称它"用我们自己的动画语言写代码,由我们的编译器把代码变成 Lottie";Lottie Creator MCP 可连接 Claude、Cursor、Windsurf `[摘要]` — [LottieFiles AI](https://lottiefiles.com/ai);Prompt to Lottie — [工具页](https://lottiefiles.com/tools/prompt-to-lottie)
- AI credits 覆盖 Lottie AI、Motion Copilot、Prompt to Keyframe、Prompt to Theming;单次消耗如 Motion Copilot 3、Prompt to Vector 2;AI 附加包各地区缓存页不一致(+$4.99/月 300 credits、+$9.99/月 600 credits 等),需以官方美区定价页为准 — [LottieFiles help](https://help.lottiefiles.com/lottiefiles-ai-credit);[定价页](https://lottiefiles.com/pricing)
- **视频 → Lottie(描摹式)**:Universal File Importer 接受 MP4/WebM/MOV(≤20MB)直接转 Lottie;AE 插件可本地把视频/GIF 转 Lottie — [LottieFiles 博客](https://lottiefiles.com/blog/working-with-lottie-animations/universal-file-importer-bring-any-file-into-lottie-creator);开源 **mp4tolottie**(ffmpeg 抽帧 → potrace 矢量化 → Lottie JSON,逐帧描摹) — [PyPI](https://pypi.org/project/mp4tolottie/0.1.0/)
- **OmniLottie**(CVPR 2026,arXiv 2603.02138,2026-03-02 提交):基于 Qwen2.5-VL 扩展 Lottie tokenizer,支持 Text-to-Lottie、Text-Image-to-Lottie、**Video-to-Lottie**;失败率随输入复杂度上升:2.7% < 8.0% < 9.3%(视频);代码与权重据镜像页于 2026-03-03 发布,数据集 MMLottie-2M;第三方称 Apache-2.0、约 15.2GB VRAM `[许可证未对仓库核实]` — [arXiv](https://arxiv.org/abs/2603.02138);[CVPR OpenAccess](https://openaccess.thecvf.com/content/CVPR2026/html/Yang_OmniLottie_Generating_Vector_Animations_via_Parameterized_Lottie_Tokens_CVPR_2026_paper.html);[项目页](https://openvglab.github.io/OmniLottie)
- LottieFiles/motion-design-skill(MIT,1.8k★):教 agent 动效原则以输出 Lottie/dotLottie — [awesome-motion-design-agent-skills](https://github.com/frankxai/awesome-motion-design-agent-skills)

**Rive**
- 编辑器内 **AI Agent**:可写脚本、做响应式布局、数据模型"甚至动画";文档称 Cadet/Voyager/Enterprise 可用,而 Rive 博客称已向包括 Free 在内所有人开放(两者冲突,博客可能更新);features 页仍标 EARLY ACCESS;文档警告 agent "可能偶尔生成不正确或次优的代码" — [Rive Docs](https://rive.app/docs/editor/ai-agent/ai-agent);[Rive 博客](https://rive.app/blog/free-rive-ai-agent)
- **Rive for agents / CLI**:CLI 从 **Rive Markup Language**(agent 可读写的纯文本格式)构建 .riv 文件,任何能跑 shell 的 agent 可用 — [rive.app/agents](https://rive.app/agents);[Rive CLI docs](https://rive.app/docs/cli/agents)

**Jitter**
- 2026-05-13 发布 **Jitter AI**("只用 prompt 就能自建的无限创意工具"+ AI 制作的模板);2026-07-09 changelog "Jitter AI: Superagents"(内容未打开);并发布 AI manifesto — [Jitter changelog 05-13](https://jitter.video/changelog/2026-05-13-animate-with-ai/);[changelog 07-09](https://jitter.video/changelog/2026-07-09-ai-agents);[AI manifesto](https://jitter.video/ai-manifesto/)

**程序化视频(代码即视频)**
- **Remotion**:官方 Agent Skills(`npx remotion skills add` / `npx skills add remotion-dev/skills`),面向 Claude Code、Codex、Kimi Code、Cursor;"Skills 2.0"重写为模块化子技能并剔除设计主张 `[二手]`;Studio WebMCP 目前仅 Codex 支持;仓库 60.9k★、skills 4.8k★(二手列表快照) — [Remotion Docs](https://www.remotion.dev/docs/ai/skills);[AlphaSignal](https://alphasignal.ai/news/remotion-ships-skills-2-0-so-ai-agents-write-video-code-smarter);[awesome 列表](https://github.com/frankxai/awesome-motion-design-agent-skills)
- **HyperFrames**(HeyGen):见 Q2;95.5k★ — [GitHub](https://github.com/heygen-com/hyperframes)
- **Higgsfield Vibe Motion**(2026-02-05 发布):无代码"vibe"式 motion graphics 生成器,让非技术用户产出动画**及其底层代码**;产品页标题"The Code-to-Video Engine"(信息图、动态排版、logo reveal,最高 4K 导出);Professional 起价 $17.40/月 `[二手]` — [SiliconANGLE](https://siliconangle.com/2026/02/05/higgsfield-launches-vibe-editor-creating-motion-graphics/);[GamesBeat](https://gamesbeat.com/higgsfield-introduces-vibe-editing-for-ai-automated-motion-graphics/);[产品页](https://higgsfield.ai/ai-motion-design)
- Cassie Evans(GSAP)在 Webflow 博客解释这类"视频"的本质:"Claude 其实不能生成视频。无头浏览器逐帧步进动画,ffmpeg 把帧拼成 MP4"——视频底下就是网页;并指出 Claude 不被要求时常自己手写动画引擎而不用库 `[摘要,原文未能打开]` — [Webflow 博客](https://webflow.com/blog/animating-with-claude-and-gsap)
- HackerNoon 文章《The missing interface in AI-generated animation is seek(t)》(仅见标题) — [HackerNoon](https://hackernoon.com/the-missing-interface-in-ai-generated-animation-is-seekt)

**Shader / WebGL**
- **Unicorn Studio**:浏览器内无代码 WebGL 图层式设计工具;**Unicorn Agent**(open beta)按描述在当前项目里搭建效果,新建一个 shader 效果耗 10 credits,Legend 订阅每月 200 AI credits(Legend 价格未检索到) — [Unicorn docs: AI](https://www.unicorn.studio/docs/ai/);[pricing docs](https://www.unicorn.studio/docs/pricing/);[Codrops 2026-03-04](https://tympanus.net/codrops/2026/03/04/webgl-for-designers-creating-interactive-shader-driven-graphics-directly-in-the-browser/)
- **Paper Shaders**:Apache-2.0 开源;Framer 插件免费提供 29 个 GPU shader;未见 AI 生成器 — [Framer Marketplace](https://www.framer.com/marketplace/plugins/shaders-by-paper/)
- **shaders.com**:付费 shader 库(1,000+),$10/月(年付 $120)或终身 $299;不是 AI 生成器 — [shaders.com/pricing](https://shaders.com/pricing)

**作为 LLM 上下文的动效库 / 组件库**
- **GSAP**:Webflow 收购后全部免费;官方 **greensock/gsap-skills**(MIT,15.8k★,二手快照)教 agent 核心 API、timeline、ScrollTrigger、插件、React/Vue/Svelte 与性能;**没有官方 MCP**,MCP 均为社区项目(glorynguyen/gsap-mcp、bruzethegreat、vinhnguyen、itzd-dev) — [gsap-skills](https://github.com/greensock/gsap-skills);[Webflow: GSAP free](https://webflow.com/blog/gsap-becomes-free);[社区 MCP](https://github.com/glorynguyen/gsap-mcp/)
  - 中文评测归纳 gsap-skills 针对的典型 AI 错误:用多个 delay 拼接而不用 Timeline、用 top/left 做位移引发重排 — [CSDN](https://blog.csdn.net/m0_52059290/article/details/163593002)
- **Motion(原 Framer Motion)**:AI Kit 免费层 = 最佳实践 + 文档搜索,Motion+ 解锁其余并提供 MCP;**Motion Studio** 为独立订阅(可视化编辑免费,Motion+ 增加 "Apply to code" 与自带 coding agent,Motion Cloud 增加 "Ultramotion",免费层每月 5 次 Ultramotion prompt),支持 cursor/codex/claude 作为 provider;具体美元价格未检索到 `[摘要]` — [motion.dev/ai-kit](https://motion.dev/ai-kit);[motion.dev/studio](https://motion.dev/studio);[pricing](https://motion.dev/pricing)
- **React Bits / Aceternity UI / Magic UI**:星数各来源差异大——React Bits 约 24K–37K(称 JS Rising Stars 2025 第 2),Aceternity 约 19K–28K,Magic UI 约 20K、150+ 动画组件 `[第三方博客,互相矛盾,需以 GitHub 为准]` — [pkgpulse](https://www.pkgpulse.com/guides/react-bits-vs-aceternity-magic-ui-2026)
- **21st.dev**:YC 支持的组件社区市场 `[二手]`;其 Magic MCP 未检索到细节 — [21st.dev](https://21st.dev/blog/magic-ui-alternatives)
- 二手列表中的库星数快照:Motion 33.8k★、GSAP 28.7k★、Anime.js 73.2k★、React Three Fiber 32.6k★ — [awesome 列表](https://github.com/frankxai/awesome-motion-design-agent-skills)

### Inferences
- 行业共识路线是"**LLM → 结构化/可编辑动画表示**"(DSL、Markup、timeline 代码),因为可编辑、确定性、可验证。团队"扩散视频做中间规格"是逆共识路线,价值必须落在共识路线做不到的地方:**LLM 想象不出来、但视频模型画得出来的视觉动态**(流体、有机形变、光影、相机运动),而不是按钮/卡片类 UI 动效(后者 LLM+skills 直接写更快更准)。
- "直接嵌入扩散输出"这条支线(视频背景、scroll-scrub)已经是成熟的公开玩法(见 Q5),不构成差异化。
- OmniLottie 证明"视频→矢量动画"可端到端学习,且有 200 万级数据集;团队可将其作为 Lottie 输出支线的基线或组件。

### Gaps
- Spline AI、Recraft 动画、Adobe Firefly/After Effects AI、Canva Magic Animate、Midjourney video、Krea motion、Hera、Motion Canvas:检索未返回可用的一手资料(仅 Dreamina 自家营销文泛泛提及 Canva/Firefly),**全部未覆盖**。
- ShaderGPT 类 AI shader 生成器未检索到确切产品。
- Motion+/Motion Studio、Unicorn Legend、Rive 各档、Jitter 的具体价格未核实。
- Motion Copilot 2.0 的发布日期只来自搜索摘要。

---

## Q4. 管线相关的 agent 基础设施(MCP、skills、设计系统感知生成)

### Takeaway
"agent skill"已成为动效知识注入的事实标准(官方 GSAP、Remotion、LottieFiles、Motion、Anthropic frontend-design 均已发布),浏览器回放类 MCP(Chrome DevTools、Playwright)是闭环验证的通用底座;团队无需自建这一层,应直接复用。

### Cited Findings
- **Agent Skills 标准**(SKILL.md,Apache-2.0,25.8k★)与跨 agent 安装器 **skills CLI**(`npx skills add`,MIT,32.7k★) `[二手快照]` — [awesome-motion-design-agent-skills](https://github.com/frankxai/awesome-motion-design-agent-skills)
- **Anthropic frontend-design skill**:官方文章说明其目的就是对抗"AI slop 审美"(点名 Inter/Roboto/Arial/系统字体、白底紫渐变);第三方称 Anthropic 于 6 月 18 日重写该 skill 且新版在核心论点上与旧版相反 `[单一第三方,未核对仓库]` — [Claude 文章](https://claude.com/resources/articles/improving-frontend-design-through-skills);[DEV](https://dev.to/kenimo49/anthropic-rewrote-frontend-design-skill-3-ai-design-cliches-named-with-hex-codes-22m4)
- **Chrome DevTools MCP vs Playwright MCP**:各聚合站星数不一,Chrome DevTools MCP 约 48.4k–52.4k★,Playwright MCP 约 29k–36.8k★(日期不同);所有来源中 Chrome DevTools MCP 均领先 `[聚合站,未对 GitHub 核实]` — [star-history](https://www.star-history.com/chromedevtools/chrome-devtools-mcp);[skillselion 对比](https://skillselion.com/compare/mcp/ship/io.github.ChromeDevTools/chrome-devtools-mcp/vs/io.github.microsoft/playwright-mcp)
- **Figma MCP / Dev Mode**:Figma 官方对"Motion 的 shader 动画无法被 Make 复现"的建议就是通过 Dev Mode 或 Figma MCP server 导出规格;Cursor marketplace 上有 `figma-implement-motion` skill — [Figma Forum](https://forum.figma.com/suggest-a-feature-11/shaders-from-figma-motion-don-t-translate-to-figma-make-55432);[Cursor marketplace](https://cursor.com/marketplace/skills/figma-implement-motion)
- **Webflow MCP**:agent 可直接创建原生 GSAP Interactions — [Webflow](https://webflow.com/blog/interactions-gsap-mcp);**MasterGo MCP**:Cursor 读取画布数据 — [掘金](https://juejin.cn/post/7490407437071089683);**Lottie Creator MCP** — [LottieFiles AI](https://lottiefiles.com/ai);**Motion+ MCP** — [motion.dev/ai-kit](https://motion.dev/ai-kit);**Kling 官方 Claude 插件**(klingai-tech/claude-plugin,motion-control 与视频 MCP,8★) — [awesome 列表](https://github.com/frankxai/awesome-motion-design-agent-skills)
- **视频生成进 agent**:多个 skill/MCP 让 Claude Code 直接调 Seedance/Kling/Veo/Wan(如 0xadvait/ai-video-skill 带"自我改进的质检闭环") — [GitHub](https://github.com/0xadvait/ai-video-skill);[DEV](https://dev.to/turbogen_app/generate-seedance-kling-and-veo-clips-from-claude-code-with-one-mcp-server-3d82)
- **动效 QA / 聚合**:awesome-motion-design-agent-skills 收录 web-motion-auditor、gstack(134k★,含 design/motion QA)、nexu-io/open-design(98k★)、Elementum Motion(带"anti-slop 检查"的 CLI/MCP)、Effect Atlas(50+ 带 agent 可读注释的纯 HTML/CSS/JS 动效)、Launchscene MCP(按场景检索 1,100+ 科技发布视频并导出 Remotion/HyperFrames 起始代码)、Motion Agent(从 Claude Code/Codex 驱动 After Effects,"从链接复现动效并逐帧检查") — [GitHub](https://github.com/frankxai/awesome-motion-design-agent-skills)
- 中文社区对这一层的整理:《7 個 AI 動畫 Skills 怎麼選?從網頁動效到產品短片》 — [rain.tips 2026-08-29](https://rain.tips/2026/08/29/ai-animation-skills-hyperframes-remotion-gsap/)

### Inferences
- 团队管线的"代码生成 + 浏览器回放 + 逐帧比对"环节可完全由现成部件拼装(gsap-skills + Playwright/Chrome DevTools MCP + ffmpeg diff,参考 motion2code/reanimate 的脚本)。真正需要自研的只有:① 视频模型生成"可被代码复现"的动效预览(可控性/可分解性);② 复现失败时的降级策略(哪些层走代码、哪些层直接嵌视频/序列帧)。

### Gaps
- 多 agent 前端框架、设计系统感知生成(除 Claude Design/MasterGo 外)未专门检索。
- 各 MCP 星数均来自聚合站,未在 GitHub 逐一核对。

---

## Q5. 野生设计师工作流 & 是否已有人做出"扩散视频作为动效中间规格 → 代码"的同款管线?

### Takeaway
**有,但目前是开源 skill / 个人工作流形态,不是成型的商业产品。** 最直接的先例是 fal 的 Lovis Odin 2026-10 发布的 motion2code(视频模型出 motion design → Claude 重建为 SVG+GSAP → 逐帧验证),以及可能存在的 fal 托管端点"Motion To Code"。另一条"AI 视频直接嵌入 + GSAP scroll-scrub"的工作流在 2026 年已高度普及并模板化。未发现 YC/Product Hunt 上以此为主打的创业公司。

### Cited Findings

**A. "视频模型 → 代码复现"(团队主线)的先例**
- motion2code:示例库的源视频"由 MiniMax H3 Max 在 fal 上生成",再由 coding agent 重建为 SVG + GSAP 并逐帧校验;硬规则禁止把源视频嵌入或描摹 — [GitHub](https://github.com/lovisdotio/motion2code)
- Odin 的 X 发布帖(2026-10-20)被描述为:设计步骤跑在 fal 的视频模型上,然后 "fal-agent(Claude Opus 5.5)把设计重建为单个 HTML 文件(SVG + GSAP),无缝循环" `[搜索摘要转述,X 原帖未打开]` — [X @OdinLovis](https://x.com/OdinLovis/status/2112536814745702788)
- fal "Motion To Code (GSAP)" 端点:输入 prompt / 图片 / 参考视频 → 可编辑 GSAP 动画的单页 HTML `[摘要,未核实]` — [fal](https://fal.ai/models/fal-ai/motion-to-code/gsap/llms.txt)
- HyperFrames `/reverse-any-video` 明确把"AI 生成素材"列为可重建输入 — [GitHub](https://github.com/heygen-com/hyperframes)

**B. "AI 视频直接嵌入网页"(团队支线)已成模板化玩法**
- sergeyramas/scroll-scrub-hero-skill:"2 张 AI 图 → 7 秒视频(Luma 或 Kling 3.0)→ Next.js 中的 GSAP scroll-scrub hero" — [GitHub](https://github.com/sergeyramas/scroll-scrub-hero-skill);同作者 3d-website-builder-skill:现成 MP4 → 原生 HTML/CSS/JS 滚动驱动 hero(GSAP 控 `video.currentTime`) — [GitHub](https://github.com/sergeyramas/3d-website-builder-skill)
- narimanyadollahi-design/scroll-video-hero:写静帧与链式视频 prompt(Veo、Kling 等),再搭 Next.js + GSAP 页面 — [GitHub](https://github.com/narimanyadollahi-design/scroll-video-hero)
- 繁体中文教程:用 Claude Code 做滚动视频/3D 动态网站并接 Higgsfield MCP 生成视频;300vh pinned 区段随滚动逐帧 scrub — [Tenten skills](https://skills.tenten.co/docs/claude-code-scroll-video-higgsfield-tutorial)
- "Claude Code + Nano Banana 2:Build 3D Scroll Websites" — [Chase AI](https://chaseai.io/blog/claude-code-nano-banana-2-3d-scroll-websites);MindStudio 同类教程 — [MindStudio](https://www.mindstudio.ai/blog/animated-3d-websites-claude-code-ai-video-generation)
- 首尾帧输入是关键能力;时长上限 Veo 3.1 为 8 秒,Seedance 2.0 与 Kling 3.0 为 15 秒 `[教程转述]` — [ryandoser.com](https://ryandoser.com/claude-code-ai-video/)
- builder 内置:Playcode changelog 称可按"把 hero 做成视频"的请求用 Veo 3 生成 8 秒循环 — [Playcode](https://playcode.io/changelog/v2026-7-45);Veo 背景循环用于 Webflow hero(2026-06 博文) — [pravinkumar.co](https://www.pravinkumar.co/blog/veo-4-background-loops-webflow-hero-june-2026)
- 已知代价:移动端自动播放背景视频被浏览器拦截或耗电,通常降级为静态图;建议 6–12 秒循环、自托管 HTML5 + poster 帧 — [krock.io](https://krock.io/blog/hero-video-trends/);[TechBuzz Ireland 2026-09-16](https://techbuzzireland.com/2026/09/16/building-a-video-first-landing-page-with-ai-the-complete-production-and-performance-playbook/)

**C. "录屏/参考视频 → VLM 描述 → 代码"的个人工作流**
- Gemini 看录屏出规格、再交给 Cursor/Bolt/Replit 或 Claude Code — [The Rundown](https://app.therundown.ai/guides/use-gemini-3-pro-to-turn-any-ui-you-love-into-a-working-landing-page);[MindStudio](https://www.mindstudio.ai/blog/obsidian-3d-agent-memory-graph-gemini-video-api-claude-code)
- UX Planet《Complex animated effects design in Claude Code》(仅见标题) — [UX Planet](https://uxplanet.org/complex-animated-effects-design-in-claude-code-b5cae7010b20)

**D. 中文圈**
- 专门检索"即梦/可灵生成视频 → Claude/Gemini 复刻网页动画 GSAP 教程"**未找到**对应教程;中文内容集中在 gsap-skills 评测与通用 AI 视频制作教程 — [CSDN gsap-skills](https://blog.csdn.net/2301_79472735/article/details/161886352);[techgogogo 2026-09-01](https://www.techgogogo.com/2026/09/01/gsap-skills-easy-explosive-animation-effects/)

### Inferences
- **直接竞品判断**:团队方案的完整管线("prompt/参考 → 视频扩散预览 → 逆向为前端代码")已被 motion2code(+疑似 fal 托管端点)公开实现,时间为 2026-10,比团队早。但它:① 仅覆盖"扁平 motion design → SVG+GSAP 循环动画",不含 Framer Motion/WebGL/shader/Lottie/Rive;② 是开发者 CLI skill,不是设计师产品;③ 仓库只有 2 个 commit,成熟度低;④ 视频生成与代码重建是两个松耦合步骤,没有"为可复现性而约束视频生成"的设计。
- **可主张的空白(由上述证据推出,非来源直接陈述)**:
  1. 面向设计师的 GUI 产品:预览视频 ↔ 代码时间轴双向编辑(现有全是 CLI)。
  2. 非扁平动效:shader/粒子/3D/页面转场——现有工具自述"不可恢复"的部分,可用"代码层 + 视频/序列帧层混合输出"解决。
  3. 交互态与滚动态:视频是线性时间,UI 动效是状态机(hover/scroll/gesture);现有工具只有 motion2code 对录屏做 ScrollTrigger,没有人从生成视频推断交互状态机(Rive 状态机输出为空白)。
  4. 中文市场:未见同类中文产品或教程。
  5. 接入设计系统/现有代码库的动效生成(reanimate 做了"按项目栈写",但它的输入是已有动画而非生成视频)。
- **主要风险**:① 模型进步侵蚀——GitTested 发现裸 Claude Code 即可复现;若 VLM 原生读视频能力继续提升,"逆向"环节价值下降;② 大平台(fal、HeyGen、Figma、Webflow)都已在相邻位置,且 fal 同时握有视频模型分发与 agent;③ "直接嵌入视频"支线无壁垒。

### Gaps
- 未能在 Product Hunt、YC 目录内做站内检索(搜索引擎检索未返回任何以"AI 视频 → Web 动效代码"为主打的公司);**"未发现"≠"不存在"**。
- Hacker News / Reddit 讨论串未检索到。
- 设计师用 Midjourney video 作动效参考再让 LLM 写代码的具体帖文未找到。
- motion2code 的实际保真度、失败率,以及 fal 端点的真实存在与规格,均需在可访问 fal.ai / x.com 的环境中复核。

---

## 附:竞品速查表(仅列已检索到来源的条目;星数为 2026-12-04 GitHub 实时页,标 * 者为二手快照)

| 名称 | 类型 | 输入 | 输出 | 动效处理方式 | 规模/价格 | 来源 |
|---|---|---|---|---|---|---|
| motion2code | OSS skill (MIT) | 视频(含 AI 生成);录屏 | SVG+GSAP 单页;ScrollTrigger 站点 | 抽帧研究 → seek(t) 契约 → 逐帧 diff | 375★ | [GitHub](https://github.com/lovisdotio/motion2code) |
| reanimate | OSS skill (MIT) | URL/录屏/mp4/gif/Lottie | CSS/Framer Motion/GSAP/three.js | 录制+抓 WAAPI/GPU → spec → 2–5 轮比对 | 3.2k★ | [GitHub](https://github.com/NiazMorshed2007/reanimate) |
| motiscope | OSS plugin (MIT) | 本地视频/GIF | GSAP/CSS/Framer Motion/Lottie | ffmpeg 运动能量测量 + 关键帧识别 | 132★ | [GitHub](https://github.com/KumarSashank/motiscope) |
| HyperFrames | OSS (Apache-2.0) | prompt;任意视频(reverse) | HTML 合成 → MP4 | GSAP/CSS/Lottie/Three.js 等可 seek 运行时 | 95.5k★ | [GitHub](https://github.com/heygen-com/hyperframes) |
| screenshot-to-code | OSS | 截图;录屏(需 Gemini) | HTML/React/Vue + Tailwind 等 | 无动画库输出 | 81.6k★ | [GitHub](https://github.com/abi/screenshot-to-code) |
| OmniLottie | 学术模型 | 文本/图/视频 | Lottie JSON | Lottie token 自回归 | 视频失败率 9.3% | [arXiv](https://arxiv.org/abs/2603.02138) |
| gsap-skills | 官方 skill (MIT) | — | GSAP 代码规范 | 知识注入 | 15.8k★* | [GitHub](https://github.com/greensock/gsap-skills) |
| Remotion skills | 官方 skill | prompt | React 视频代码 → MP4 | 代码即视频 | 4.8k★* | [Docs](https://www.remotion.dev/docs/ai/skills) |
| Figma Motion | 商业 | 画布/agent | CSS/JSON/React | 时间轴 → Dev Mode 导出 | 2026-06 发布 | [Figma](https://www.figma.com/blog/introducing-figma-motion/) |
| Webflow Interactions + MCP | 商业 | 可视化/agent | 原生 GSAP Interactions | agent 经 MCP 写动效 | 免费含 GSAP | [Webflow](https://webflow.com/blog/interactions-gsap-mcp) |
| LottieFiles (Motion Copilot 2.0 / Lottie AI) | 商业 | prompt;视频导入 | Lottie | DSL+编译器;视频为描摹 | AI credits 附加包 | [LottieFiles](https://lottiefiles.com/ai) |
| Rive AI Agent / CLI | 商业 | prompt / Rive Markup | .riv | agent 写脚本/布局/动画 | Early access | [Rive](https://rive.app/agents) |
| Jitter AI | 商业 | prompt | 视频/动效模板 | prompt 自建效果工具 | 2026-05 发布 | [Jitter](https://jitter.video/changelog/2026-05-13-animate-with-ai/) |
| Higgsfield Vibe Motion | 商业 | prompt | 视频(4K)+ 底层代码 | code-to-video | $17.40/月起(二手) | [SiliconANGLE](https://siliconangle.com/2026/02/05/higgsfield-launches-vibe-editor-creating-motion-graphics/) |
| Unicorn Studio (Agent) | 商业 | prompt/图层 | WebGL embed | agent 搭 shader 效果 | 10 credits/效果 | [Docs](https://www.unicorn.studio/docs/ai/) |
| Replit Animated Videos | 商业 | prompt | MP4 | React+动画库+skills | 免费层可用 | [Docs](https://docs.replit.com/references/artifact-types/animated-videos) |
| Replay | 商业 | 录屏 | React/Next/Tailwind | 自称捕获 GSAP 动画(无独立验证) | — | [PH](https://www.producthunt.com/products/replay-6/launches) |
| AnimSpec | 商业 | 视频 | 结构化规格/代码 | 视频→规格→agent | 可信度低 | [Blog](https://animspec.com/blog/video-to-prompt-for-coding-agents) |
