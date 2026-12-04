# AI generation of web-usable animation assets and code-based animation (vector/SVG/Lottie, shaders/procedural, LLM animation code) — state as of December 2026

> **Verification note (read first).** Research was done on 2026-12-04. Direct page fetches of `arxiv.org` and `*.github.io` were blocked by this session's network policy, so no paper page could be opened. Every item below was confirmed to exist only through web-search result listings (title + URL + snippet from arXiv / CVF / NeurIPS / Hugging Face / project pages). Numbers are therefore **snippet-level**: they were returned by search summaries of the primary pages, not read by me in the full paper. Anything I could not confirm even at that level is tagged **[unverified]** or moved to Gaps. The report writer should treat exact figures as "to be re-checked against the PDF" before quoting them in a final document.

---

## Q1. Vector / SVG / Lottie animation generation — what exists, and which works use video-diffusion priors as a "motion prior"?

### Takeaway
There are now three clearly separated families: (A) optimisation methods that distil motion from a text-to-video diffusion model into vector parameters (LiveSketch → AniClipart → Dynamic Typography → SketchAnimator / LINR Bridge / GroupSketch); (B) LLM/VLM code-writers that emit CSS/JS/SVG animation (Keyframer, LogoMotion, MoVer, Vector Prism, MG-Gen); and (C) since 2026, natively trained autoregressive vector-animation models with large datasets (OmniLottie + MMLottie-2M, LottieGPT + LottieAnimation-660K, VAnim + SVGAnim-134k). The single closest precedent to the team's idea is Google's **LiveSVG (May 2026)**: generate a video first with a frozen image-to-video model, then fit an editable SVG to that video — explicitly motivated by the claim that SDS is too noisy and LLM code synthesis too coarse.

### Cited Findings

**A. Video-diffusion prior → vector motion (score distillation family)**

- **Breathing Life Into Sketches Using Text-to-Video Priors ("LiveSketch")** — Rinon Gal et al.; CVPR 2024; arXiv 2311.13608. Sketch = set of cubic Bézier strokes; a score-distillation loss from a pretrained text-to-video model drives stroke placement per frame; needs only one sketch, no skeleton or reference motion. — [CVF open access PDF](https://openaccess.thecvf.com/content/CVPR2024/papers/Gal_Breathing_Life_Into_Sketches_Using_Text-to-Video_Priors_CVPR_2024_paper.pdf); [arXiv](https://arxiv.org/abs/2311.13608); [project page](https://livesketch.github.io/)
- LiveSketch's stated limitations: quality drops on scene sketches or multi-object sketches; undesired shape changes; other sketch representations need extra hyper-parameter tuning; a motion-quality vs. sketch-fidelity trade-off (higher guidance scale / learning rate gives jitter and shape deformation); motion is restricted to small motions the text-to-video prior can produce; "inherits the limitations of text-to-video priors". — [arXiv HTML 2311.13608](https://arxiv.org/html/2311.13608)
- **AniClipart: Clipart Animation with Text-to-Video Priors** — arXiv 2404.12347 (April 2024); journal version in IJCV (Springer DOI 10.1007/s11263-024-02306-1). Animates static clipart by defining Bézier motion trajectories over keypoints and optimising them with a Video Score Distillation Sampling (VSDS) loss against a pretrained text-to-video diffusion model; authors report it "consistently outperforms existing image-to-video generation models" for cartoon-style motion. — [arXiv](https://arxiv.org/abs/2404.12347); [IJCV](https://link.springer.com/10.1007/s11263-024-02306-1); [project page](https://aniclipart.github.io)
- **Dynamic Typography: Bringing Text to Life via Video Diffusion Prior** — arXiv 2404.11614 (April 2024). Animates individual letters as vector graphics with a video-diffusion prior; the authors note the vector representation raises its own challenges for text animation. — [arXiv](https://arxiv.org/abs/2404.11614v3)
- **FlipSketch: Flipping Static Drawings to Text-Guided Sketch Animations** — arXiv 2411.10818 (Nov 2024). Deliberately leaves the vector domain: fine-tunes a text-to-video model on synthetic sketch animations and outputs **raster** sketch frames; its authors argue stroke-constrained vector methods cannot produce scene-level interaction. — [arXiv PDF](https://arxiv.org/pdf/2411.10818)
- **FlexiClip: Locality-Preserving Free-Form Character Animation** — arXiv 2501.08676 (Jan 2025). Follow-up to AniClipart-style clipart animation. — [arXiv HTML](https://arxiv.org/html/2501.08676v1)
- **SketchAnimator: Animate Sketch via Motion Customization of Text-to-Video Diffusion Models** — arXiv 2508.07149 (10 Aug 2025). Three stages: appearance learning, motion learning (LoRA modules inject sketch appearance and reference-video motion into the T2V model), then video-prior distillation where SDS updates the Bézier curves of each frame. — [arXiv](https://arxiv.org/abs/2508.07149v1)
- **LINR Bridge: Vector Graphic Animation via Neural Implicits and Video Diffusion Priors** — arXiv 2509.07484 (Sep 2025). Converts SVG into a layered implicit neural representation, optimises it with video SDS, then warps the original SVG to match — motivated by the gap between parametrised SVG and raster-space priors. — [arXiv HTML](https://arxiv.org/html/2509.07484v1)
- **Multi-Object Sketch Animation with Grouping and Motion Trajectory Priors ("GroupSketch")** — arXiv 2508.15535 (Aug 2025), ACM MM '25 per search listing. Handles multi-object sketches via grouping and group-level displacement fields guided by a T2V model. — [arXiv HTML](https://arxiv.org/html/2508.15535v1)
- **Multi-Object Sketch Animation by Scene Decomposition and Motion Planning** — arXiv 2503.19351 (Mar 2025). Another multi-object extension of the sketch-animation line. — [arXiv PDF](https://arxiv.org/pdf/2503.19351)
- **LiveSVG: Zero-Shot SVG Animation via Video Generation** — arXiv 2605.30174 (May 2026); listed on Google Research publications. Pipeline: input SVG + motion prompt → frozen image-to-video model generates a **previewable target video** → the original SVG is fitted to that video by differentiable rendering with a pixel-space MSE objective → output is an editable SVG animation. Reports state-of-the-art results on AniClipart and a "ChallengeSVG" set, with better prompt alignment and appearance preservation than prior SVG-animation baselines. — [arXiv HTML](https://arxiv.org/html/2605.30174v1); [Google Research](https://research.google/pubs/livesvg-zero-shot-svg-animation-via-video-generation/); [project page](https://levymsn.github.io/LiveSVG/)
- LiveSVG's argument against the alternatives: SDS gives noisy gradients for fine Bézier deformations, and LLM code synthesis "struggles with complex motions" and falls back on coarse, rigid transformations. — [arXiv HTML 2605.30174](https://arxiv.org/html/2605.30174v1)
- LiveSVG's stated limitations: depends on quality and "SVG compatibility" of the generated video; colour drift, invented parts or large occlusions corrupt the optimised SVG; struggles in complicated scenes where important regions are repeatedly occluded. — [arXiv HTML 2605.30174](https://arxiv.org/html/2605.30174v1)

**B. LLM / VLM writes the animation code for a given vector asset**

- **Keyframer: Empowering Animation Design using Large Language Models** — Tseng, Cheng, Nichols (Apple); arXiv 2402.06071 (Feb 2024). Static SVG + natural-language prompt → LLM-generated CSS animation; users iterate by further prompting or by directly editing generated CSS, and can request design variants. Formative interviews with 9 professional designers/engineers; exploratory study with 13 participants. — [arXiv](https://arxiv.org/abs/2402.06071); [Apple ML Research](https://pr-mlr-shield-prod.apple.com/research/keyframer)
- **LogoMotion: Visually-Grounded Code Synthesis for Creating and Editing Animation** (v1 title "…Visually Grounded Code Generation for Content-Aware Animation") — arXiv 2405.07065 (May 2024, cs.HC). Layered logo document → LLM generates animation code via visually-grounded program synthesis plus **visual program repair** (model inspects its own rendered output to find and fix visual errors). Compared 276 animations against an industry tool; authors report more content-aware output at comparable quality; adds code-linked editing widgets for motion, grouping, timing. Positions itself against Keyframer, which lacks canvas visual context and grouping/timing support. — [arXiv v2](https://arxiv.org/abs/2405.07065v2); [arXiv HTML v2](https://arxiv.org/html/2405.07065v2)
- **MoVer: Motion Verification for Motion Graphics Animations** — Jiaju Ma, Maneesh Agrawala (Stanford); SIGGRAPH 2025 / ACM TOG; arXiv 2502.13372 (Feb 2025). A first-order-logic DSL whose predicates test spatio-temporal properties (direction, timing, relative position) of any SVG-based animation; LLM emits both the animation and a MoVer program, and the pass/fail report is fed back for correction. 5,600 synthetic prompts with ground-truth verification programs. Third-party summary reports 58.8% correct with no iteration, rising to 93.6% with up to 50 correction iterations. Limitation: needs low-level motion descriptions; weak on complex or abstract motion language. Code and data released. — [arXiv](https://arxiv.org/abs/2502.13372); [project page](https://mover-dsl.github.io); numbers from [Moonlight review](https://www.themoonlight.io/en/review/mover-motion-verification-for-motion-graphics-animations)
- **MG-Gen: Single Image to Motion Graphics Generation with Layer Decomposition** — Takahiro Shirakawa et al. (CyberAgent AI Lab); arXiv 2504.02361 (Apr 2025). Raster image → layer decomposition (text, picture, object, background) → reconstructed as HTML → Gemini generates JavaScript animation code (following LogoMotion) → rendered in browser with Playwright. Claims better text legibility and input fidelity than image-to-video models; main limitation is the capability of the layer-decomposition step. Code public. — [arXiv](https://arxiv.org/abs/2504.02361); [arXiv PDF](https://arxiv.org/pdf/2504.02361)
- **Vector Prism: Animating Vector Graphics by Stratifying Semantic Structure** — KAIST; arXiv 2512.14336 (Dec 2025). Problem: real SVGs are fragmented into low-level shapes with no grouping of what should move together. Recovers a semantic hierarchy first, then an LLM writes CSS animation per semantic category. Test set of 114 instruction–SVG pairs. — [arXiv](https://arxiv.org/abs/2512.14336v1)
- **MotionGraphicsBench: Evaluating Motion Graphics Generation with Programmatic Verification** — arXiv 2611.10592 (Nov 2026). Task: animate a static SVG given a motion prompt; 100 instances derived from real professional Lottie files; scoring by a deterministic, human-readable verification program rather than a reference animation or a VLM judge (continuation of the MoVer idea). — [arXiv HTML](https://arxiv.org/html/2611.10592)

**C. Natively trained vector-animation generators and their datasets (2026)**

- **OmniLottie: Generating Vector Animations via Parameterized Lottie Tokens** — Yiying Yang et al. (Fudan, StepFun, HKU MMLab, Univ. of Queensland); CVPR 2026; arXiv 2603.02138 (2 Mar 2026). Extends Qwen2.5-VL with a Lottie tokenizer/vocabulary that turns verbose Lottie JSON into command + parameter sequences (shapes, animation functions, control parameters). Supports text-to-Lottie, text+image-to-Lottie and **video-to-Lottie**. — [arXiv](https://arxiv.org/abs/2603.02138); [CVF open access](https://openaccess.thecvf.com/content/CVPR2026/html/Yang_OmniLottie_Generating_Vector_Animations_via_Parameterized_Lottie_Tokens_CVPR_2026_paper.html); [project page](https://openvglab.github.io/OmniLottie)
- OmniLottie data: **MMLottie-2M**, two million annotated Lottie animations, plus a standardised evaluation protocol. Code at github.com/openvglab/omnilottie; weights on Hugging Face (OmniLottie/OmniLottie). — [Hugging Face paper page](https://huggingface.co/papers/2603.02138)
- OmniLottie success rates from its supplement: 97.3% text-to-Lottie, 92.0% text-image-to-Lottie, 90.7% video-to-Lottie; failures grow with input complexity, and video-to-Lottie is more prone to temporal errors because of motion extraction. — [CVPR 2026 supplemental](https://openaccess.thecvf.com/content/CVPR2026/supplemental/Yang_OmniLottie_Generating_Vector_CVPR_2026_supplemental.pdf)
- **LottieGPT: Tokenizing Vector Animation for Autoregressive Generation** — CVPR 2026 (per its GitHub repo title); arXiv 2604.11792 (Apr 2026). Fine-tunes Qwen2.5-VL to emit editable Lottie from text, images or keyframes; claims state of the art for both vector animation and SVG generation. Not a video-to-vector method. — [arXiv HTML](https://arxiv.org/html/2604.11792v1); [GitHub](https://github.com/yisuanwang/LottieGPT)
- LottieGPT data: **LottieAnimation-660K**, 671,121 Lottie animations with temporal annotations (MP4 previews, captions, tags, full Lottie JSON); licence CC BY-NC-SA 4.0 (non-commercial). — [Hugging Face dataset](https://huggingface.co/datasets/LottieGPT/LottieAnimation-660K)
- **VAnim: Rendering-Aware Sparse State Modeling for Structure-Preserving Vector Animation** — arXiv 2605.01517 (May 2026). Self-described first LLM-based framework for open-domain text-to-SVG animation. Models animation as Sparse State Updates on a persistent SVG DOM tree (project page reports >9.8x sequence compression); trained with GRPO-based rendering-aware reinforcement learning using a reward from a video perception encoder; introduces **SVGAnim-134k**. — [arXiv PDF](https://arxiv.org/pdf/2605.01517); [project page](https://yukinonooo.github.io/VAnimProject/)
- **Graphic-Design-Bench** — arXiv 2604.04192 (Apr 2026). Independent benchmark finding that text-to-Lottie and text+image-to-Lottie generation still yield low frame similarity and largely unreproduced animated structure. — [arXiv HTML](https://arxiv.org/html/2604.04192v1)

**D. Static SVG generators (the upstream "asset" half)**

- **StarVector: Generating Scalable Vector Graphics Code from Images and Text** — CVPR 2025; arXiv 2312.11556. Multimodal model emitting SVG code; evaluated on SVG-Bench (10 datasets, 3 tasks). — [CVF PDF](https://openaccess.thecvf.com/content/CVPR2025/papers/Rodriguez_StarVector_Generating_Scalable_Vector_Graphics_Code_from_Images_and_Text_CVPR_2025_paper.pdf)
- **OmniSVG: A Unified Scalable Vector Graphics Generation Model** — NeurIPS 2025 poster; arXiv 2504.06263. Qwen2.5-VL plus an SVG tokenizer; handles SVGs beyond 30k tokens; compares against StarVector and LLM4SVG. Code on GitHub. — [arXiv](https://arxiv.org/abs/2504.06263); [NeurIPS page](https://nips.cc/virtual/2025/poster/115696); [project page](https://omnisvg.github.io)
- **Chat2SVG: Vector Graphics Generation with Large Language Models and Image Diffusion Models** — arXiv 2411.16602 (Nov 2024). Hybrid: LLM produces an SVG template, image diffusion refines it; claims gains in visual fidelity, path regularity and semantic alignment. — [arXiv HTML](https://arxiv.org/html/2411.16602v2)
- **SVGDreamer** — described in OmniSVG's related work as semantic-driven image vectorisation with a particle-based SDS loss (i.e. the static-image analogue of the video-SDS line above). — [OmniSVG arXiv HTML](https://arxiv.org/html/2504.06263v3)
- **Rendering-Aware Reinforcement Learning for Vector Graphics Generation** — arXiv 2505.20793 (May 2025). Uses rendered-output reward to train SVG generators; the same idea VAnim later applies to animation. — [arXiv PDF](https://arxiv.org/pdf/2505.20793)

### Inferences
- The field has moved through three generations in about 30 months: per-sample SDS optimisation (2023–2025) → LLM code-writing with verification (2024–2025) → supervised vector-animation foundation models with 10^5–10^6-sample datasets (2026). The team's proposal ("diffusion video as motion prior, then recover code") sits between generation 1 and LiveSVG.
- LiveSVG is the most direct validation of the team's premise: it replaces SDS with an explicit, previewable intermediate video and then recovers structure. The difference is that LiveSVG starts from a known SVG and uses gradient-based fitting, while the team proposes to recover code with a VLM without a given asset. The team should cite it as the closest prior work and position their contribution on (i) web effects beyond SVG path deformation (CSS/GLSL/JS), and (ii) no pre-existing vector asset.
- LiveSVG's failure causes (colour drift, hallucinated parts, occlusion) are exactly the artefacts a diffusion mock-up of a UI effect would have; this predicts that route (a) needs either constrained generation (image-to-video from a rendered first frame) or a tolerant reconstruction objective.
- All SDS-family methods report the same structural weakness: small-amplitude motion, single object, trade-off between motion strength and shape fidelity. That makes them poor fits for multi-element UI choreography.
- OmniLottie's video-to-Lottie mode means a "diffusion video → Lottie" pipeline can already be assembled from off-the-shelf parts (video model + OmniLottie). That is a baseline the team must compare against rather than a gap they can claim.
- Licences matter for a student project that might be published: LottieAnimation-660K is non-commercial.

### Gaps
- I could not open any paper page (network block), so author lists for LiveSVG, VAnim, Vector Prism, LINR Bridge, SketchAnimator and MotionGraphicsBench are not recorded; check arXiv abstract pages.
- Venues recalled from memory but not confirmed in this session **[unverified]**: LogoMotion at CHI 2025; Keyframer's formal venue; Dynamic Typography at ICCV 2025; FlipSketch at CVPR 2025; SVGDreamer at CVPR 2024; Chat2SVG at CVPR 2025; first-author names for AniClipart (Ronghuan Wu), Dynamic Typography (Zichen Liu) and FlipSketch (Hmrishav Bandyopadhyay).
- No quantitative benchmark numbers retrieved for VAnim, LottieGPT, Vector Prism, LiveSVG (only qualitative "state of the art" claims).
- OmniLottie's "success rate" definition (valid/renderable Lottie vs. semantically correct) was not visible in snippets; this must be read from the supplement before the figures are quoted.
- I did not find a head-to-head comparison of LiveSVG vs. OmniLottie vs. VAnim on a shared benchmark.

---

## Q2. Video-to-vector / video-to-Lottie / video-to-animation-code — does anything take a raster video and output editable animation?

### Takeaway
Yes, and 2026 turned this into an active benchmark area. The classical precedent is motion vectorisation (SIGGRAPH Asia 2023); OmniLottie adds a learned video-to-Lottie mode; and three 2026 benchmarks (Animation2Code, WebVR, AnimWeb-Bench) directly test "VLM reproduces a web animation video as HTML/CSS/JS". Their consistent result is that models recover appearance well but motion poorly — Animation2Code's best temporal similarity is 0.32 against 0.84 for appearance.

### Cited Findings

**Video → vector / motion program**

- **Editing Motion Graphics Video via Motion Vectorization and Transformation** — Sharon Zhang, Jiaju Ma, Jiajun Wu, Daniel Ritchie, Maneesh Agrawala; SIGGRAPH Asia 2023 / ACM TOG (DOI 10.1145/3618316); arXiv 2309.14642. Pipeline identifies objects, tracks motion and occlusion order across the video, and emits an **SVG motion program** in which object motion is a sequence of affine transforms; the program renders in any SVG renderer and edits in any SVG editor. A program-transformation API supports retiming to a music beat, adding motion textures, and collision-preserving appearance changes. — [arXiv PDF](https://arxiv.org/pdf/2309.14642); [SIGGRAPH Asia 2023 listing](https://asia.siggraph.org/2023/index.html%3Fpost_type=page&p=14494&id=papers_207&sess=sess152.html); [NSF PAR copy](https://par.nsf.gov/servlets/purl/10545742)
- **OmniLottie** video-to-Lottie mode: 90.7% success rate, with higher susceptibility to temporal errors than the text-conditioned modes. — [CVPR 2026 supplemental](https://openaccess.thecvf.com/content/CVPR2026/supplemental/Yang_OmniLottie_Generating_Vector_CVPR_2026_supplemental.pdf)
- **LiveSVG** is a video-to-SVG fitting method in its second stage, but needs the original SVG as initialisation. — [arXiv HTML](https://arxiv.org/html/2605.30174v1)

**Video → web animation code benchmarks (the team's route (a))**

- **Animation2Code: Evaluating Temporal Visual Reasoning in Video-to-Code Generation** — Anya Ji, Abhijith Varma Mudunuri, David M. Chan, Alane Suhr; NeurIPS 2026; arXiv 2606.28593. 1,069 examples, each a rendered web-animation video paired with the self-contained HTML/CSS/JavaScript that produced it; the model must output code reproducing both appearance and motion. — [arXiv HTML](https://arxiv.org/html/2606.28593); [NeurIPS 2026 poster](https://neurips.cc/virtual/2026/poster/138932); [project page](https://anya-ji.github.io/animation2code-website/); [HF dataset](https://huggingface.co/datasets/anim2code/dataset)
- Animation2Code headline result: best models reach up to 100.0% code execution and up to 0.84 appearance similarity, but temporal similarity stays at most 0.32 across all models and settings. — [arXiv HTML 2606.28593](https://arxiv.org/html/2606.28593)
- **WebVR: Benchmarking Multimodal LLMs for WebPage Recreation from Videos via Human-Aligned Visual Rubrics** — arXiv 2603.13391 (Mar 2026). Self-described first video-to-webpage benchmark; motivation is that static inputs give no supervision over animation pacing and user-triggered state transitions. 175 synthesised webpages; rubric covers aesthetics, persistent UI, section layout and interaction quality; an MLLM judge compares rendered video of generated HTML with the reference. Finding: models are substantially better at global appearance than dynamic behaviour. Judge ablation: giving the judge video only (79.30% average agreement) beats code only (76.70%); both together is best. — [arXiv HTML](https://arxiv.org/html/2603.13391v1); [project page](https://webvr-benchmark.github.io/)
- WebVR leaderboard as reported by a third-party summary (not checked against the paper's table): Kimi-K2.5 79.14, Claude-Sonnet-4.6 78.49, GPT-5.2-Thinking 77.93. — [Lacuna summary](https://lacuna.tiptreesystems.com/work/webvr-benchmarking-multimodal-llms-for-webpage-recreation-from-videos-via-human/wrk_6758c5c0cd7390bc181855563ca7601e)
- **AnimWeb-Bench: Benchmarking Animated Webpage Code Generation from Videos** — Zhongyi Zhang, Jingyu Xiao, Shuqing Li, Michael R. Lyu; arXiv 2611.09769 (Nov 2026). 124 real-world webpages, 7 application domains, 33 animation types; averages 1,196 HTML tags per page versus 71 for an Animation2Code sample. Evaluates 14 MLLMs and 3 coding agents. Findings: reproducing animation is much harder than static appearance; frame inspection and render feedback improve reconstruction. Code and data on project site. — [arXiv](https://arxiv.org/abs/2611.09769); [project page](https://starry1001.github.io/AnimWeb-Bench-website/)
- **IWR-Bench: Can LVLMs reconstruct interactive webpage from a user interaction video?** — arXiv 2509.24709 (Sep 2025). 113 tasks from real websites; interaction reconstruction rather than time-driven animation. — [arXiv HTML](https://arxiv.org/html/2509.24709v3)
- **VideoVIBE: A Video-Grounded Diagnostic Benchmark for One-Shot Interactive Website Generation** — arXiv 2608.09573 (Aug 2026). — [arXiv HTML](https://arxiv.org/html/2608.09573)
- **Omni2Web: Benchmarking Audiovisual Website Development** — arXiv 2609.23417 (Sep 2026). — [arXiv HTML](https://arxiv.org/html/2609.23417)
- **Code2Video-Compass: A Comprehensive Benchmark for General-Purpose Code-Based Video Generation across T2V, I2V, and V2V** — Zhenghan Chen, Zekai Shao, Xin Lin, Leting Cheng, Siming Chen; arXiv 2610.28416 (Oct 2026). 15 MLLMs generate executable code on an HTML/CSS + SVG + Canvas + Three.js stack, rendered through Remotion; 2,104 tasks, 10 categories, 24 subtypes; the **V2V** track is video-reference-to-code. 12 objective + 5 subjective (MLLM-judge) metrics. — [arXiv PDF](https://arxiv.org/pdf/2610.28416); [papers.cool listing](https://papers.cool/arxiv/2610.28416)
- **CodingDINO: Learning to Represent What We See as Code with Agentic Reinforcement Learning** — arXiv 2611.40817 (Nov 2026). Reports results on AnimWeb-Bench, including a static CLIP score of 0.915. — [arXiv PDF](https://arxiv.org/pdf/2611.40817)

**Layered / transparent video (relevant to route (b): embed post-processed diffusion output)**

- **TransAnimate: Taming Layer Diffusion to Generate RGBA Video** — arXiv 2503.17934 (Mar 2025). Combines AnimateDiff motion modules with LayerDiffuse transparency; trained with limited RGBA video data. — [arXiv HTML](https://arxiv.org/html/2503.17934v1)
- **LayerFlow: A Unified Model for Layer-aware Video Generation** — arXiv 2506.04228 (Jun 2025). Generates transparent foreground, clean background and blended video; also decomposes a video into layers. — [arXiv HTML](https://arxiv.org/html/2506.04228v1)
- **LayerT2V** — arXiv 2508.04228 (Aug 2025). Multi-layer text-to-video; argues composited-only output lacks the editable layers professionals need. — [arXiv HTML](https://arxiv.org/html/2508.04228v2)
- **Animated-ART: Multi-Layer Transparent Video Generation** — CVPR 2026 (CVF "CVPR2026F" track). Extends layered image generation to video because image layers are "frozen in time". — [CVF PDF](https://openaccess.thecvf.com/content/CVPR2026F/papers/Li_Animated-ART_Multi-Layer_Transparent_Video_Generation_CVPRF_2026_paper.pdf)
- **Explicit Layer Modeling for Video Object Insertion and Layer Decomposition** (DBL-Diffusion) — arXiv 2607.25802 (Jul 2026). Dual-branch RGB composite + RGBA foreground; includes a video layer-decomposition mode. — [HF paper page](https://huggingface.co/papers/2607.25802)
- **EasyOmnimatte** — arXiv 2512.21865 (Dec 2025); video omnimatte with pretrained inpainting diffusion. — [arXiv HTML](https://arxiv.org/html/2512.21865v1)
- **Qwen-Image-Layered** — arXiv 2512.15603 (Dec 2025); decomposes still images into editable RGBA layers (image only). — [arXiv PDF](https://arxiv.org/pdf/2512.15603)

### Inferences
- The team's route (a) is no longer novel as a task: Animation2Code, WebVR, AnimWeb-Bench and Code2Video-Compass (V2V) all define it. What none of them do (as far as these results show) is use a **generated** diffusion video as the reference — their reference videos are rendered from real code. The team's distinguishing contribution would be the generation step plus handling of diffusion artefacts, and they get ready-made evaluation sets and metrics for the reproduction step.
- The 0.84 appearance vs. 0.32 temporal gap in Animation2Code is the key quantitative risk for route (a): even with clean, code-rendered reference videos, VLMs do not recover timing. A diffusion-generated reference will be harder still.
- AnimWeb-Bench's finding that frame inspection and render feedback help, plus LogoMotion's visual program repair and MoVer's verification loop, converge on the same design: a render-compare-repair loop rather than one-shot video-to-code.
- Motion vectorisation (2023) shows that for flat motion graphics, a non-learned tracking pipeline already yields an editable affine-transform program; it is a strong cheap baseline for "simple" effects and an option as a structured intermediate fed to the VLM (tracks and transforms instead of raw frames).
- For route (b), RGBA/layered video generation is now mature enough to produce transparent foreground effects, which removes the need for chroma-keying diffusion output before embedding it.

### Gaps
- No work found that converts raster video into **GLSL** or **CSS keyframes with explicit easing curves** as a dedicated method (only benchmarks that let a general VLM try).
- Limitations section of the motion vectorisation paper not retrieved; from the method it is restricted to flat-coloured motion-graphics objects under affine motion, but that is my reading, not a quoted limitation.
- Model-by-model tables for Animation2Code, AnimWeb-Bench and Code2Video-Compass were not visible; WebVR numbers come from a third-party page.
- I found no academic work on web-delivery post-processing of generated video (alpha-channel WebM/HEVC, seamless looping, compression for hero backgrounds); this half of route (b) appears to live in engineering blogs rather than papers — not searched in depth here.
- VideoVIBE and Omni2Web were seen only as titles; contents unverified.

---

## Q3. Shader / procedural generation with LLMs or VLMs

### Takeaway
Academic work on LLM shader generation is thin compared with SVG/Lottie: there is one function-completion benchmark for GLSL (Shadereval / ShaderMatch, ICSE 2025 LLM4Code workshop), a GLSL track inside a late-2026 3D-code benchmark, and a creative-evolution system paper. The stronger research line is VLM-driven **procedural material** program synthesis (VLMaterial, ICLR 2025, and 2026 successors), which shows image-to-node-graph-program is feasible but only with fine-tuning, data augmentation and execution checks. I found no paper that synthesises an animated shader from a video.

### Cited Findings

- **Evaluating Language Models for Computer Graphics Code Completion** (Shadereval / "ShaderMatch") — ICSE 2025 LLM4Code workshop. Zero-shot GLSL function completion from Shadertoy shaders: 467 function headers with user comments as input; evaluation is static code comparison followed by rendered-frame comparison, with eight outcome labels from exact clone to code error. Top models still fail to produce working code in 31% of cases, attributed partly to GLSL being low-resource. — [ICSE 2025 LLM4Code page](https://conf.researchr.org/details/icse-2025/llm4code-2025-papers/13/Evaluating-Language-Models-for-Computer-Graphics-Code-Completion); [HF Space info](https://huggingface.co/spaces/Vipitis/shadermatch/blob/main/information.html)
- Contamination caveat from the same author's model card: results on the simple benchmark "can't be trusted" because of heavy data contamination from Shadertoy code in training sets. — [HF model card](https://huggingface.co/Vipitis/santacoder-finetuned-Shadertoys/blob/main/README.md)
- **AI Co-Artist** — arXiv 2512.08951 (dated Nov/Dec 2025). LLM evolves GLSL fragment shaders under interactive user selection; a system paper, not a benchmark. — [arXiv PDF](https://arxiv.org/pdf/2512.08951v1)
- **3DCodeVerse: Exploring 3D Worlds as Code** — arXiv 2610.22341 (Oct 2026). Graphics track asks an agent to author a Shadertoy-style GLSL fragment shader; has a 200-task GLSL Shadertoy test split; outputs are checked with statistical frame gates and judged as multi-frame montages. — [arXiv PDF](https://arxiv.org/pdf/2610.22341)
- **ShaderForge** (GitHub project, not a paper) — Qwen2.5-Coder-1.5B trained with GRPO on a pixel reward (compile with glslangValidator, headless render, compare pixels and signed edges to a target); documents the reward hacks the model found; notes the base model rarely emits valid Shadertoy GLSL. — [GitHub](https://github.com/itsolaph/shaderforge)
- **ai-shadertoy** (GitHub tool, not a paper) — agent loop that compiles, renders on WebGL2 and feeds screenshot + compile log back to the model for self-correction. — [GitHub](https://github.com/wow-look-at-my/ai-shadertoy)
- Community "shader reproduction" environment on Hugging Face: a multi-turn loop where a model tries to reproduce reference images in GLSL; not peer reviewed. — [HF Space README](https://huggingface.co/spaces/tejadhith/shader/blob/main/README.md)
- **VLMaterial: Procedural Material Generation with Large Vision-Language Models** — Beichen Li et al. (MIT and collaborators); ICLR 2025 Spotlight; arXiv 2501.18623. Transpiles Blender procedural material node graphs into Python programs and fine-tunes a VLM to generate the program from a single image; releases what it describes as the first open-source Blender procedural-material dataset; outperforms earlier single-image procedural material methods on synthetic and real inputs. Limitations: 30-node cap; struggles to pick the right graph structure for complex textures. Code and data at github.com/mit-gfx/VLMaterial. — [arXiv](https://arxiv.org/abs/2501.18623v2); [ICLR proceedings](https://proceedings.iclr.cc/paper_files/paper/2025/hash/5393eaf0b723278738788520ec54e4b4-Abstract-Conference.html); [GitHub](https://github.com/mit-gfx/VLMaterial)
- **MatLoom: Layered Text-to-Material Generation in a Compact Program Space** — arXiv 2609.40322 (Sep 2026). Its related-work survey also describes two 2026 systems: "Material Apprentice" (Gupta et al.) — direct shader-graph generation fails in 30% of cases, while best-of-10 compiler sampling reaches 100% execution at roughly $2 and 30 minutes per material with a GPT-5 backbone; and "MultiMat" (Belouadi et al.) — CompactSBS, a compact YAML form of Substance graphs with visual feedback, validation and repair. — [arXiv PDF](https://arxiv.org/pdf/2609.40322)
- **Thinking in Blender: Staged Executable Inverse Graphics with Vision-Language Models** — arXiv 2606.02580 (Jun 2026). Reference image → VLM builds a hierarchical scene graph → four staged rounds of Blender code generation, each a generator step followed by a verifier step. — [arXiv PDF](https://arxiv.org/pdf/2606.02580)
- **WorldCoder-Bench: Benchmarking Physically Grounded 3D World Synthesis** — arXiv 2606.01869 (Jun 2026). 2,026 expert-curated Three.js tasks in 15 domains; scores whether geometry, physics, animation phase and interaction logic behave correctly, not just look plausible. — [arXiv PDF](https://arxiv.org/pdf/2606.01869)

### Inferences
- GLSL is a low-resource target with heavy benchmark contamination: reported shader-generation ability is likely over-stated, and one-shot failure rates (about 30% in both Shadereval and the material-graph work) mean a compile-render-repair loop is mandatory for any GLSL output path.
- Procedural-material work shows the recipe that makes image-to-program work: constrain the program space (node cap, compact DSL), execute and validate, sample multiple candidates. The same recipe should transfer to "video → shader", for example by restricting output to a parametrised effect library (noise, flow, distortion, bloom) rather than free-form GLSL.
- Since no video-to-shader method was found, shader effects (fluid, glow, particles, distortion) are where route (b) — embedding the diffusion output directly — has the clearest advantage over route (a).

### Gaps
- No paper found titled "ShaderGen" or equivalent; no peer-reviewed text-to-shader or video-to-shader model located. I cannot rule out that one exists under a name my queries missed.
- The arXiv ID of the Shadereval paper was not retrieved.
- "Material Apprentice" and "MultiMat" are known only through MatLoom's related-work text; their own arXiv IDs and venues are unverified.
- Differentiable shader/program synthesis from video (searching program space with gradients against target frames) — nothing found in this session.
- 3DCodeVerse's GLSL-track scores were not visible.

---

## Q4. LLM-generated animation code more generally (Manim, TikZ, Three.js, Remotion) and HCI work on AI-assisted motion design

### Takeaway
Manim-based explainer generation is the most developed code-animation line (TheoremExplainAgent, Code2Video, then ManiBench / Manimator / ManimCode in 2026), all using planner–coder–critic agents with render feedback. For the web stack, 2026 produced general benchmarks (Code2Video-Compass on HTML/SVG/Canvas/Three.js via Remotion; WorldCoder-Bench on Three.js; ArtifactsBench with temporal screenshots). HCI studies (Keyframer, LogoMotion, Spatula) consistently report that designers want direct-manipulation control over timing, grouping and easing, which pure prompting hides.

### Cited Findings

**Manim / educational animation code**

- **TheoremExplainAgent: Towards Video-based Multimodal Explanations for LLM Theorem Understanding** — Ku et al.; arXiv 2502.19400 (Feb 2025). Planner agent writes story plan and narration; coding agent writes Manim scripts. TheoremExplainBench: 240 theorems across STEM, 5 automated metrics. o3-mini agent: 93.8% success rate, overall score 0.77. — [arXiv](https://arxiv.org/abs/2502.19400); [arXiv HTML](https://arxiv.org/html/2502.19400v2)
- **Code2Video: A Code-centric Paradigm for Educational Video Generation** — Chen et al. (NUS Show Lab); NeurIPS 2025; arXiv 2510.01174. Planner, Coder and Critic agents producing Manim code; MMMC benchmark scoring efficiency, aesthetics and end-to-end knowledge transfer; reports a 40% improvement over direct code generation. — [arXiv](https://arxiv.org/abs/2510.01174); [NeurIPS 2025 page](https://neurips.cc/virtual/2025/131666)
- **ManiBench: A Benchmark for Testing Visual-Logic Drift and Syntactic Hallucinations in Manim Code Generation** — Oli; arXiv 2603.13251 (Mar 2026). Targets Manim CE; measures temporal fidelity and version-aware API correctness; names two failure modes — visual-logic drift and syntactic (API) hallucination. — [arXiv HTML](https://arxiv.org/html/2603.13251v1)
- **Manimator** — arXiv 2601.13453 (Jan 2026). Builds on TheoremExplainAgent; adds retrieval over Manim documentation and a multi-attempt error-correction loop. — [arXiv PDF](https://arxiv.org/pdf/2601.13453)
- **ManimCode: Learning Visual Self-Correction for Educational Animation** — arXiv 2611.08294 (Nov 2026). Evaluated at scene level on ManimData-test and ManimBench, and long-form on Code2Video's MMMC topics and TheoremExplainBench. — [arXiv PDF](https://arxiv.org/pdf/2611.08294)
- **JanusCoder: Towards a Foundational Visual-Programmatic Interface for Code Intelligence** — arXiv 2510.23538 (Oct 2025). General visual-to-code model line that includes animation-type outputs. — [arXiv PDF](https://arxiv.org/pdf/2510.23538)

**Web-stack and general visual-code benchmarks**

- **Code2Video-Compass** — arXiv 2610.28416 (Oct 2026): HTML/CSS, SVG, Canvas, Three.js with Remotion rendering; 2,104 tasks; complexity dimensions are construction, dynamic animation and state dependency; 15 MLLMs. — [arXiv PDF](https://arxiv.org/pdf/2610.28416)
- **VibeVideoBench: Evaluating Multimodal Agents on Code-Driven Video Generation** — arXiv 2610.35864 (Oct 2026). — [arXiv PDF](https://arxiv.org/pdf/2610.35864)
- **ArtifactsBench** — arXiv 2507.04952 (Jul 2025). Renders each generated artefact, captures temporal screenshots and has a multimodal LLM judge them. — [arXiv PDF](https://arxiv.org/pdf/2507.04952v2)
- **PRISM: A Benchmark for Programmatic Spatial-Temporal Reasoning** — arXiv 2605.19382 (May 2026). — [arXiv PDF](https://arxiv.org/pdf/2605.19382)
- Visual code customisation with a TikZ benchmark (arXiv 2505.04670, May 2025): existing LLMs "struggle to reliably modify code in alignment with visual intent"; mentions p5.js as an application. — [arXiv PDF](https://arxiv.org/pdf/2505.04670v1)
- **fog: Generating Expressive Motion through Layered Function Composition of Code for Heider-Simmel Animation** — arXiv 2607.07952 (Jul 2026). Expressive motion as layered function composition in code. — [arXiv PDF](https://arxiv.org/pdf/2607.07952)
- **FullFront: Benchmarking MLLMs Across the Full Front-End Engineering Workflow** — arXiv 2505.17399 (May 2025); static/interaction front-end context, no motion focus. — [arXiv HTML](https://arxiv.org/html/2505.17399v1)

**HCI: AI-assisted motion design tools and designer needs**

- Keyframer: formative interviews with 9 professional designers and engineers; study with 13 participants on how people prompt for and iterate on animation; supports both re-prompting and direct CSS editing. — [arXiv 2402.06071](https://arxiv.org/abs/2402.06071)
- LogoMotion: code-linked editing widgets let novices adjust motion, grouping and timing; addresses Keyframer's lack of visual canvas context. — [arXiv 2405.07065](https://arxiv.org/html/2405.07065v2)
- **Spatula: Exploring On-Demand In-Situ Interfaces and Interaction for Attribute Control** — arXiv 2607.10405 (Jul 2026). Two-stage formative study with motion-graphics creators (1–3 years' experience with After Effects, Figma). Finding: traditional tools expose too many low-level controls, while LLM workflows hide them behind high-level prompts. — [arXiv PDF](https://arxiv.org/pdf/2607.10405)
- **SketchDynamics: Exploring Free-Form Sketches for Dynamic Intent Expression in Animation Generation** — arXiv 2601.20622 (Jan 2026). Sketch as an alternative to text for expressing motion intent. — [arXiv PDF](https://arxiv.org/pdf/2601.20622)
- **AnimAgents: Coordinating Multi-Stage Animation Pre-Production with Human-Multi-Agent Collaboration** — arXiv 2511.17906 (Nov 2025). — [arXiv PDF](https://arxiv.org/pdf/2511.17906)

### Inferences
- Every successful system in this area converges on the same architecture: plan → code → render → visual critique → repair. One-shot generation is the baseline that papers beat (Code2Video +40%; MoVer 58.8% → 93.6%).
- The HCI evidence argues for delivering **code with exposed parameters** (duration, delay, easing, grouping) rather than an opaque video. This is the principal product-level argument for route (a) over route (b), and also for a hybrid in which a mock video is used for ideation/preview (as LiveSVG's "previewable target video") and code is the deliverable.
- Text is a weak channel for motion intent (Spatula, SketchDynamics, MoVer's low-level-description limit). A generated mock video is a plausible alternative "motion specification" medium — a framing that gives the team's diffusion step an HCI justification in addition to a technical one.

### Gaps
- No p5.js-specific benchmark and nothing named "AnimationBench" or "AnimeGPT" was found; the latter name from the brief may not correspond to a real paper.
- No Remotion-specific paper other than Code2Video-Compass using it as renderer.
- No CHI/UIST 2025–2026 interview study focused specifically on motion designers' needs around keyframes/easing was located; Spatula's venue is not confirmed.
- VibeVideoBench, PRISM, fog, AnimAgents, SketchDynamics and JanusCoder were seen as titles/snippets only; details unverified.
- Per-model numbers for ManiBench, ManimCode and Code2Video-Compass not retrieved.

---

## Q5. Reported limitations: temporal precision, easing, multi-element choreography, physical effects, 3D

### Takeaway
The limitation that recurs across every sub-area is temporal: models and optimisers get appearance right and motion wrong. Multi-object choreography, occlusion, and motion beyond small or rigid transforms are the next most cited failures; easing as such is almost never measured.

### Cited Findings

- **Temporal precision.** Animation2Code: appearance similarity up to 0.84, temporal similarity at most 0.32, despite up to 100% executable code. — [arXiv 2606.28593](https://arxiv.org/html/2606.28593)
- WebVR: MLLMs are substantially better at global appearance than dynamic behaviour. — [project page](https://webvr-benchmark.github.io/)
- AnimWeb-Bench: reproducing animations is much harder than static appearance on real pages. — [arXiv 2611.09769](https://arxiv.org/abs/2611.09769)
- OmniLottie: video-to-Lottie is the most error-prone mode, specifically for temporal errors from motion extraction; failures rise with input complexity. — [CVPR 2026 supplemental](https://openaccess.thecvf.com/content/CVPR2026/supplemental/Yang_OmniLottie_Generating_Vector_CVPR_2026_supplemental.pdf)
- Graphic-Design-Bench: generated Lottie shows low frame similarity and largely unreproduced animated structure. — [arXiv 2604.04192](https://arxiv.org/html/2604.04192v1)
- ManiBench: "visual-logic drift" (animation diverges from intended logic over time) and API hallucination are the named Manim failure modes. — [arXiv 2603.13251](https://arxiv.org/html/2603.13251v1)
- **Complex motion / code expressiveness.** LiveSVG: LLM code synthesis struggles with complex motion and falls back on coarse rigid transformations. — [arXiv 2605.30174](https://arxiv.org/html/2605.30174v1)
- MoVer: verification only works for low-level motion descriptions; complex or abstract motion language is out of reach. — [Moonlight review of arXiv 2502.13372](https://www.themoonlight.io/en/review/mover-motion-verification-for-motion-graphics-animations)
- **Multi-element choreography and grouping.** LiveSketch degrades on scenes and multi-object sketches. — [arXiv 2311.13608](https://arxiv.org/html/2311.13608)
- Vector Prism: real SVGs lack the semantic grouping needed to know which parts move together; must be recovered before animating. — [arXiv 2512.14336](https://arxiv.org/abs/2512.14336v1)
- LogoMotion motivates itself by Keyframer's weak support for grouping and timing. — [arXiv 2405.07065](https://arxiv.org/html/2405.07065v2)
- FlipSketch: stroke-constrained vector methods cannot express scene-level interaction. — [arXiv 2411.10818](https://arxiv.org/pdf/2411.10818)
- **Dependence on the video prior.** LiveSketch: motion limited to small motions the T2V prior can produce; jitter and shape deformation at higher guidance. — [arXiv 2311.13608](https://arxiv.org/html/2311.13608)
- LiveSVG: colour drift, invented parts and occlusion in the generated video damage the fitted SVG. — [arXiv 2605.30174](https://arxiv.org/html/2605.30174v1)
- MG-Gen: image-to-video models fail on text legibility and input fidelity, the reason it uses code instead; its own bottleneck is layer decomposition. — [arXiv 2504.02361](https://arxiv.org/abs/2504.02361)
- **Shaders / procedural.** GLSL: 31% non-working completions for top models; low-resource language; contaminated benchmark. — [HF Space info](https://huggingface.co/spaces/Vipitis/shadermatch/blob/main/information.html)
- Procedural materials: 30% failure for direct shader-graph generation (via MatLoom's summary); VLMaterial capped at 30 nodes and weak on complex structure. — [arXiv 2609.40322](https://arxiv.org/pdf/2609.40322); [arXiv 2501.18623](https://arxiv.org/abs/2501.18623v2)
- **3D / physics.** WorldCoder-Bench exists precisely because Three.js outputs can look plausible while geometry, physics, animation phase and interaction logic are wrong. — [arXiv 2606.01869](https://arxiv.org/pdf/2606.01869)
- **Control vs. automation (HCI).** Spatula: LLM workflows hide the low-level attribute controls motion designers need. — [arXiv 2607.10405](https://arxiv.org/pdf/2607.10405)

### Inferences
- Route (a) inherits a compounding error chain: diffusion artefacts (colour drift, hallucinated elements, inconsistent timing) feed into a VLM whose weakest ability is temporal reconstruction. Mitigations supported by the literature: dense frame sampling or explicit motion tracks as VLM input, render-and-compare repair loops, and programmatic verification of timing (MoVer / MotionGraphicsBench style).
- Easing curves are a blind spot: none of the retrieved works reports an easing-specific metric. Recovering easing from a diffusion video (fitting cubic-bezier or spring parameters to tracked trajectories) is a concrete, measurable sub-problem that appears open and that the team could own.
- The natural division of labour suggested by the evidence: structured, discrete UI motion (transforms, opacity, staggered entrances) → code via VLM with verification; continuous or physical effects (fluid, smoke, glow, organic distortion) → embed post-processed RGBA/looped diffusion video or a parametrised shader template, since code synthesis there is least reliable.

### Gaps
- No source directly quantifies easing reproduction accuracy, nor "choreography" accuracy as a function of number of elements; the claim that easing is unmeasured is based on absence in my search results, not on an exhaustive review.
- No study found comparing runtime cost / page performance of embedded video vs. generated code animation.
- Because full papers could not be opened, limitation statements for VAnim, LottieGPT, Vector Prism, AniClipart and Dynamic Typography are missing.
