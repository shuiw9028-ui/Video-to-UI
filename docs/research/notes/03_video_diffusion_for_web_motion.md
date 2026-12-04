# Video/Image Diffusion Models as a Source of UI Motion Mock Videos and Web-Embeddable Motion Assets (state as of 2026-12-04)

> **Verification note (read first).** In this session direct page fetches were blocked (arxiv.org, artificialanalysis.ai, wavespeed.ai, nodetool.ai all failed DNS — outside the sandbox allowlist). Every finding below therefore rests on **search-result snippets/summaries**, not on full-page reads. Items are tagged:
> **[P]** = snippet from a primary source (official blog/docs, arXiv abstract, GitHub/HF model card);
> **[S]** = secondary source only (news, aggregator, vendor-adjacent blog) — treat as provisional;
> **[C]** = sources conflict;
> **[M]** = from my prior knowledge (training cutoff mid-2026), not re-verified in this session — link is given for the writer/reader to check.
> Prices change monthly and many come from resellers; treat every price as "order of magnitude".

---

## 1. Leading video generation models and their controllability (late 2026); UI / typography / flat-motion-graphics capability

### Takeaway
The frontier moved a full generation during 2026: Google replaced Veo with **Gemini Omni** (1.2 Flash current), ByteDance shipped **Seedance 2.5** (30 s one-take, dozens of multimodal references), Kuaishou **Kling 4.0** (30 s, multi-keyframe), MiniMax **H3/Hailuo 3.0**, Alibaba **Wan 3.0** (closed weights) and **HappyHorse**; **OpenAI shut Sora down** (app April 2026, API Sept 2026). First/last-frame, multi-reference and video-to-video editing are now standard in closed models, but **open-weight options lag** (Wan 2.2 / Wan 2.1-VACE-FLF2V, LTX-2.x, HunyuanVideo 1.5). On-screen text is still the weak point: every text-rendering benchmark of 2025–2026 reports substantial error rates, and there is **no model, LoRA or benchmark dedicated to UI animation** that I could find — the closest evidence is one design-video evaluation paper, a UI category in T2VTextBench, and reviewer reports that Gemini Omni is the best current model for short kinetic typography.

### Cited Findings

**Market snapshot / rankings**
- A November 2026 roundup names Seedance 2.5 and Kling 4.0 as strongest all-rounders for longer clips with audio, with Wan 3.0 offering the same 30 s length at lower per-second cost; other roundups still describe Seedance 2.0 / Kling 3.0 / Wan 2.6, so version references are inconsistent across the web [S][C] — [NodeTool](https://nodetool.ai/blog/best-ai-video-models); [WaveSpeed](https://wavespeed.ai/blog/posts/ai-video-generation-models-2026/)
- Artificial Analysis Video Arena (blind-vote Elo, recomputed hourly): snapshots disagree by date. One snapshot: Seedance 2.0 720p leads text-to-video *with audio* at Elo 1211, tied with HappyHorse-1.0; HappyHorse-1.0 leads *without audio* at 1357. An August 2026 post reports Gemini Omni Flash 1245 > MiniMax-H3 1242 > Seedance 2.0 1225. I could not read the live December 2026 table [C] — [AA T2V leaderboard](https://artificialanalysis.ai/video/leaderboard/text-to-video); [AA methodology](https://artificialanalysis.ai/methodology/video); AA also publishes an open-weights-only table — [AA open weights](https://artificialanalysis.ai/video/leaderboard/text-to-video/open-weights)
- Artificial Analysis rebuilt its AA-Video benchmark to rank models "by real-world jobs" (category-level rankings) [S] — [AlphaSignal](https://alphasignal.ai/news/artificial-analysis-rebuilds-aa-video-to-rank-models-by-real-world-jobs)

**Google — Gemini Omni (successor to Veo) and Veo 3.1**
- Gemini Omni announced at Google I/O 2026 (May 2026) as a model that "creates anything from any input — starting with video"; first model Gemini Omni Flash rolled out to the Gemini app, Flow and YouTube Shorts; clips capped at 10 s at launch; SynthID watermark on by default [S] — [Engadget](https://engadget.com/2176590/googles-gemini-omni-can-generate-anything-from-any-input-starting-with-video); [The Next Web](https://thenextweb.com/news/google-gemini-omni-flash-video-model-io-2026)
- Gemini Omni 1.2 Flash: native 15-second generation, multi-turn conversational editing, enhanced reference following; price cut 30 % vs Omni 1.1 to **$0.07/s at 720p**; accepts character/product/style reference images, short motion clips (≤3 s) and audio cues; Google's own example connects an explicit start frame and end frame with one continuous camera move [P] — [Google blog](https://blog.google/innovation-and-ai/technology/developers-tools/introducing-gemini-omni-1-2-flash/)
- Consumer page: up to 5 photo references; native synced audio; Omni replaces Veo in the Gemini app [P] — [gemini.google](https://gemini.google/al/overview/video-generation/?hl=en). Third-party help page for Omni 1.1 lists up to 5 reference images + 3 reference videos and first/last-frame interpolation [S] — [Artlist help](https://help.artlist.io/hc/en-us/articles/38948837028125-Gemini-Omni-1-1)
- No "Veo 4" was found in search; treat that name as non-existent/unconfirmed.
- Veo 3.1 (still on Gemini API/Vertex): 8-second clips at 720p/1080p/4K with native audio; supports video extension, first-and-last-frame generation, and up to 3 reference images [P] — [Gemini API docs](https://ai.google.dev/gemini-api/docs/veo); [Google Developers Blog](https://developers.googleblog.com/en/introducing-veo-3-1-and-new-creative-capabilities-in-the-gemini-api/)
- Veo 3.1 pricing via fal: 4K at $0.40/s without audio, $0.60/s with; a 5 s 1080p clip with audio ≈ $2.00; another fal page shows $0.30/s for 4K [S][C] — [fal Veo 3.1](https://fal.ai/models/fal-ai/veo3.1); [fal first-last-frame](https://fal.ai/models/fal-ai/veo3.1/first-last-frame-to-video)
- **Text/typography on Gemini Omni** (most relevant evidence for motion graphics): FLORA's eval found text-in-motion was Omni's highest-scoring category (4.1/5); a six-word kinetic-typography prompt gave each word its own animation with no background drift. Segmind calls it strong at "explainers, typography, chart animation and single-change edits". ReviewsTown rates text rendering as Omni's clearest advantage over Seedance 2.0 and Kling 3.0 [S, vendor-adjacent reviewers] — [FLORA](https://flora.ai/blog/omni-is-an-editor-not-a-filmmaker.-use-it-accordingly.); [Segmind](https://blog.segmind.com/gemini-omni-1-2-flash-review/); [ReviewsTown](https://www.reviewstown.com/ai/gemini-omni-ai-video-generation-review/)
- Limits: Google's own model page lists "rendering perfectly accurate text" as an open challenge; long/dense text garbles; one review found only 11 of 46 Japanese hiragana rendered legibly; thin fonts and non-Latin scripts are weaker [P for the model-page caveat, S for the rest] — [DeepMind Gemini Omni](https://deepmind.google/models/gemini-omni/); [getimg](https://getimg.ai/blog/gemini-omni-all-you-need-to-know); [Vantaige](https://vantaige.io/ai-tool/gemini-omni)

**OpenAI — Sora 2 (discontinued)**
- OpenAI announced on 2026-03-24 that it was shutting down Sora (app and API); app and sora.com closed 2026-04-26; API end date reported as 2026-09-24; no recommended replacement listed. OpenAI's own deprecation page was not retrieved [S, multiple consistent outlets] — [VentureBeat](https://venturebeat.com/technology/openai-is-shutting-down-sora-its-powerful-ai-video-app); [PetaPixel](https://petapixel.com/2026/03/24/openai-kills-sora-and-loses-disneys-1b-investment/); [Neowin](https://www.neowin.net/news/openai-to-shut-down-sora-app-and-apis-as-it-shifts-focus-to-coding-ai/); [invideo (Aug 2026)](https://invideo.io/blog/sora-ai-video-generator/)
- Consequence: Sora 2 results in older benchmarks (it was the best model on UI/text in T2VTextBench and on full-layout text preservation in the design-video paper, see below) describe a model that can no longer be called.

**ByteDance — Seedance 2.0 / 2.5**
- Dreamina Seedance 2.5 launched 2026-07-31; built around 30-second one-take generation, timestamp edits and multi-round extension, finer object/reference control [P for BytePlus blog existence; details S] — [BytePlus blog](https://byteplus.com/en/blog/dreamina-seedance2-5); [llm-stats](https://llm-stats.com/blog/research/seedance-2-5-launch)
- Reference inputs: "up to 50 multimodal references" in one source vs "30 images + 10 videos + 10 audio" in another (arithmetically the same total) [S] — [CometAPI](https://www.cometapi.com/seedance-2-5-api-pricing/)
- API: model ID `dreamina-seedance-2-5-260628`; ModelArk initially 480p/720p only; API ~2026-08-07 and reported not available in the US via BytePlus; token-based pricing — Vercel AI Gateway shows $10.70 per 1 M output tokens, another host $9.36/1 M tokens for 1080p standard [S][C] — [Vercel AI Gateway](https://vercel.com/ai-gateway/models/seedance-2.5); [llm-stats](https://llm-stats.com/blog/research/seedance-2-5-launch)
- Seedance 2.0 on fal: about $0.37/s at 720p and ~$0.82/s at 1080p; Seedance 2.0 Fast ~ $0.09/s [S] — [ElevenLabs listing](https://elevenlabs.io/scale-tier); [devtk](https://devtk.ai/en/blog/ai-video-generation-pricing-2026/). Seedance 2.0 allows up to 9 reference images [S] — [clipia](https://clipia.ai/en/blog/seedance-2-vs-kling-3-vs-veo-3)

**Kuaishou — Kling 3.0 / 4.0**
- Kling 4.0 Flash limited early access 2026-09-28; full Kling 4.0 launched 2026-10-15; text-to-video, image-to-video, reference-to-video, video editing and extension; 3–30 s at 720p/1080p/4K with synced stereo audio and multilingual lip-sync; a headline cites "10 keyframes" [S] — [Bernama](https://www.bernama.com/tv/news.php?id=2622573); [WaveSpeed Kling 4 API](https://wavespeed.ai/ja/kling-4-api); [kie.ai](https://kie.ai/blog/kling-4-0-release-analysis-30-second-clips-keyframes-pricing)
- Official developer API / price for 4.0 is disputed: one report says launch came with no system card and no developer API; third-party routes list ~$0.157/s via fal [S][C] — [letsdatascience](https://letsdatascience.com/news/kling-ai-opens-kling-40-to-all-users-d9dc6422); [nocode.mba tracker](https://www.nocode.mba/ai-release-tracker/releases/kling-4-0)
- Kling 3.0 on fal: ~$0.112/s (halved from $0.224 between Feb and Mar 2026); Kling 3.0 max clip 15 s [S] — [revid price index](https://www.revid.ai/case-studies/ai-video-price-index); [clipia](https://clipia.ai/en/blog/seedance-2-vs-kling-3-vs-veo-3)

**Alibaba — Wan family and HappyHorse**
- Wan 3.0: 30-second generation, launched as a hosted endpoint on Alibaba Cloud Model Studio; **weights closed** — no weights on Hugging Face/ModelScope as of October 2026, breaking with the earlier open-source practice. SEO sites claiming "Apache 2.0 Wan 3.0" are not supported by official sources [S][C] — [The Next Web](https://thenextweb.com/news/alibaba-wan3-video-model-after-share-sale); [eWeek](https://eweek.com/news/alibaba-wan3-ai-video-documents-apac-china/); [jxp](https://www.jxp.com/wan/blog/is-wan-3-0-open-source)
- Wan 2.5 / 2.6 / 2.7 are API-only (no public weights found when one source checked on 2026-11-11); Wan 2.7 offers first+last-frame control via API [S] — [wan27.org 2.5](https://wan27.org/blog/wan-2-5-open-source-guide); [wan27.org 2.6](https://wan27.org/blog/wan-2-6-open-source-guide)
- **Wan 2.2 is the latest open-weights Wan flagship (Apache 2.0)**: TI2V-5B does 720p @ 24 fps on a single consumer GPU; T2V/I2V-A14B do 5 s at 480p/720p. FLF2V (first–last frame) and the all-in-one editor VACE were released on the **Wan 2.1** line; there is no Wan2.2-FLF2V/VACE checkpoint in the official 2.2 table [S, wiki; official page listed] — [wan.video open source](https://wan.video/research-and-open-source); [Wan 2.2 wiki](https://wan2.video/wiki/wan-model-family); [Thunder Compute, Dec 2026](https://www.thundercompute.com/blog/wan-2-2-comfyui-ai-video-model)
- Wan-Animate-2 reported released 2026-08-07 under Apache 2.0 [S, single source] — [Atlas Cloud](https://www.atlascloud.ai/blog/tips/is-wan-3.0-open-source)
- Wan 2.2 hosted price ~ $0.10/s on fal; Wan 2.5 $0.05/s [S] — [fal pricing](https://fal.ai/pricing); [fal learn](https://fal.ai/learn/tools/ai-video-generators)
- HappyHorse-1.0 (attributed to Alibaba's Taotian group; tops AA no-audio arena): despite "open source" marketing sites, best-supported reading is **closed, API-only** via fal and Alibaba Model Studio (1.0 and 1.1 endpoints) [S][C] — [WaveSpeed analysis](https://wavespeed.ai/blog/posts/is-happyhorse-1-0-open-source-2026/); [CrePal](https://crepal.ai/blog/aivideo/aivideo-happyhorse-1-0-open-source/)

**Runway**
- Gen-4.5 (text/image-to-video) announced 2025-12-01; Aleph / Aleph 2.0 is the in-context video-editing model (source clip + instruction). API: Gen-4.5 12 credits/s, Aleph 28 credits/s (56-credit minimum), 1 credit = $0.01 → ≈ $0.12/s and $0.28/s [P for Gen-4.5 announcement; S for pricing] — [Runway research](https://runwayml.com/research/introducing-runway-gen-4.5); [itechguides](https://www.itechguides.com/runway-gen-4-5-or-aleph-2-0-choosing-the-right-model-for-generation-vs-editing); [eesel](https://www.eesel.ai/blog/runway-45)

**Lightricks — LTX-2 / 2.3 / 2.5 (open weights)**
- LTX-2: open-weights audio+video foundation model, native 4K at 50 fps, clips up to ~10–20 s depending on source; weights + tooling on GitHub. Licence is the "LTX-2 Open Weights / Community License" (document dated 2026-01-05), **not OSI-approved**; commercial use reported free under $10 M annual revenue [P for licence doc; S for terms] — [Lightricks licence PDF](https://static.lightricks.com/legal/ltx-2-open-weights-license-0.X.pdf); [LTX blog](https://ltx.io/blog/introducing-ltx-2-a-new-chapter-in-generative-ai); [invideo guide](https://invideo.io/blog/ltx-ai-video-generator/)
- LTX-2.5 reported as newest open-weights release (10 s image-to-video in ~6.8 s on NVIDIA hardware; raw pretrained checkpoint for fine-tuning; up to 4K/50 fps); an August 2026 guide still calls LTX-2.3 current → 2.5 is later [S] — [VentureBeat](https://venturebeat.com/technology/ltx-2-5-can-generate-a-10-second-ai-video-from-an-image-in-just-6-8-seconds-on-nvidia-superchips-and-its-open-weights); [fal LTX-2.5](https://fal.ai/ltx-2.5). LTX-2.5 Pro ≈ $0.12/s on fal [S] — [teamday](https://www.teamday.ai/blog/fal-ai-pricing-2026)

**Tencent — HunyuanVideo 1.5 (open weights)**
- Released 2025-11-21, 8.3 B parameters, weights/inference code on GitHub + HF; LoRA training script released 2025-12-05; Tencent Hunyuan Community License (not OSI; reported to exclude EU, UK and South Korea). No newer Tencent video model surfaced in 2026 searches [P for HF card / tech report; S for licence reading] — [HF model card](https://huggingface.co/tencent/HunyuanVideo-1.5); [arXiv 2511.18870](https://arxiv.org/abs/2511.18870); [CGWORLD](https://cgworld.jp/flashnews/01-202512-HunyuanVideo15.html)

**MiniMax, Luma, Pika**
- MiniMax H3 (= Hailuo 3.0): unveiled at WAIC 2026-07-17, released 2026-07-31; omni-modal input (text/image/video/audio), 4–15 s clips up to 2K with stereo audio; ≈ $0.13/s at 2K on MiniMax's platform; Hailuo 2.3 now legacy [S] — [OrcaRouter](https://www.orcarouter.ai/blog/minimax-h3-hailuo-3-explained); [invideo price index](https://invideo.io/blog/ai-video-model-pricing)
- Luma Ray3.2 (2026-06-09): **up to 16 keyframes per clip**, Reframe, clips to 20 s, first public API for the Ray3 line; Ray3.14 (2026-01-26) extended Modify Video to 18 s [S] — [Cinevva guide](https://app.cinevva.com/guides/long-reference-video-models)
- Pika 2.5: 10 s, 1080p, first/last-frame workflows, scene references (up to 10); no newer Pika release found [S] — [Fluence](https://fluence.ai/blog/best-ai-video-generation-models/)

**Controllability summary table (compiled from the findings above; all cells inherit the tags of their sources)**

| Model (org) | Date | Max clip / res | First+last frame | Reference inputs | V2V / edit | Weights | Rough API price |
|---|---|---|---|---|---|---|---|
| Gemini Omni 1.2 Flash (Google) | 2026 (I/O May; 1.2 later) | 15 s; 720p priced | yes | ≤5 images, short clips, audio | conversational multi-turn edit | closed | $0.07/s @720p |
| Veo 3.1 (Google) | Oct 2025 | 8 s; up to 4K | yes | ≤3 images | extend | closed | ~$0.30–0.60/s (fal, 4K) |
| Seedance 2.5 (ByteDance) | 2026-07-31 | 30 s; API 480/720p at launch | (not confirmed in snippets) | up to ~50 (30 img/10 vid/10 audio) | timestamp edits, extension | closed | ~$10/1M tokens |
| Kling 4.0 (Kuaishou) | 2026-10-15 | 30 s; up to 4K | "10 keyframes" (S) | reference-to-video | edit, extend | closed | ~$0.157/s via fal (S) |
| H3 / Hailuo 3.0 (MiniMax) | 2026-07-31 | 15 s; 2K | n/c | omni-modal | n/c | closed | ~$0.13/s |
| Ray3.2 (Luma) | 2026-06-09 | 20 s | up to 16 keyframes | n/c | Modify Video | closed | n/c |
| Gen-4.5 / Aleph 2.0 (Runway) | 2025-12-01 / 2026 | n/c | n/c | n/c | Aleph = instruction edit | closed | ~$0.12/s / ~$0.28/s |
| Wan 3.0 (Alibaba) | 2026 | 30 s | n/c | documents as input (eWeek headline) | n/c | **closed** | n/c |
| Wan 2.2 (Alibaba) | mid-2025 | 5 s; 720p/24 fps | via Wan 2.1 FLF2V | via Wan 2.1 VACE | via VACE | **Apache 2.0** | ~$0.10/s hosted |
| LTX-2.5 (Lightricks) | 2026 | ~10–20 s; 4K/50 fps | n/c | n/c | n/c | open, non-OSI | ~$0.12/s (Pro) |
| HunyuanVideo 1.5 (Tencent) | 2025-11-21 | n/c | n/c | n/c | n/c | open, regional limits | n/c |

(n/c = not confirmed in this session.)

**Text rendering and UI/design content — benchmarks**
- T2VTextBench (arXiv 2505.04946, May 2025): human-evaluation benchmark for on-screen text; has an **"App/Web UI" category** — Sora scored 0.50 there (0.37 overall, best of tested models), Kling 1.6 scored 0.00; all models below 0.43 overall. Model versions are now two generations old [P] — [T2VTextBench](https://arxiv.org/html/2505.04946)
- VTR-Bench (arXiv 2610.01499, Oct 2026): 300 prompts, five application scenarios, 11 models; **best model overall word error rate 0.250** (i.e. roughly a quarter of words wrong even for the best model) [P] — [VTR-Bench](https://arxiv.org/html/2610.01499); [GitHub](https://github.com/hardenyu21/VTR-Bench)
- VidScribe / "Beyond Legibility" (arXiv 2609.36598): covers T2V, reference-to-video, I2V and V2V editing; finds content recognition and stroke-level glyph correctness are decoupled (text can be "readable" yet glyphs wrong) [P] — [arXiv 2609.36598](https://arxiv.org/html/2609.36598)
- TextVBench (arXiv 2610.13412): text rendering *and preservation*; performance drops sharply as the number of simultaneous reference text regions increases — directly relevant to UI screens, which contain many text regions [P] — [TextVBench](https://arxiv.org/html/2610.13412)
- "Faithful Where You Look" (arXiv 2611.00079): anchor-based evaluation hides text fabrication in image-conditioned video generation (I2V models invent text away from the checked anchors) [P, title-level] — [arXiv 2611.00079](https://arxiv.org/pdf/2611.00079)
- **"Evaluating Design Video Generation: Metrics for Compositional Fidelity"** (Deganutti, Cao, Seol, Hirsch, Mehta; arXiv 2605.16223, May 2026; ICML 2026 workshop): automated framework over layout fidelity, motion correctness, temporal quality and content fidelity; argues existing benchmarks lack per-component bounding boxes, animation type/timing metadata and deterministic reference renders. A snippet reports Sora-2 consistently outperformed Veo-3.1 on the full-layout track for text preservation [P, abstract + one snippet] — [arXiv 2605.16223](https://arxiv.org/abs/2605.16223)

**Practitioner view on motion graphics / UI**
- Motion-design tool roundups consistently separate diffusion video models (Runway, Veo, Luma, Pika — "moody, photographic motion", not precise on-brand typography, logos and layout) from code/vector tools (Jitter, Rive, LottieLab, Hera, Figma Make) recommended for UI animation; these are vendor blogs, no independent testing [S] — [asapmotion](https://asapmotion.co/guides/best-ai-motion-graphics-generators/); [fluos](https://www.fluos.io/blog/best-ai-tools-for-motion-graphics-2026); [exodeui](https://www.exodeui.com/ai-animation-generator/)
- Code-based video generation is an active competing line: Code2Video-Compass (arXiv 2610.28416) benchmarks 18 MLLMs on 2,104 code-based T2V/I2V/V2V tasks and argues code offers fine-grained control, targeted editing and component reuse versus direct video generation, while still failing on complex dynamic/state-dependent tasks [P] — [arXiv 2610.28416](https://arxiv.org/pdf/2610.28416); [GitHub](https://github.com/code2video-compass/Code2Video-Compass)
- Downstream "video → front-end code" is benchmarked (relevant to the reverse-engineering branch): AnimWeb-Bench (arXiv 2611.09769; 124 real webpages, 7 domains, 33 animation types, 14 MLLMs + 3 coding agents; scores static appearance separately from animation-trajectory fidelity); Animation2Code (arXiv 2606.28593; 1,069 motion-graphics video–code pairs; models get appearance right but "consistently fail to capture correct temporal dynamics"); Video2Code / WebVideo2Code-Bench (arXiv 2606.20711) [P, abstract-level] — [AnimWeb-Bench](https://arxiv.org/html/2611.09769v1); [Animation2Code](https://arxiv.org/html/2606.28593v1); [Video2Code](https://arxiv.org/pdf/2606.20711v1)

### Inferences
- For "mock video to be reverse-engineered by a VLM", legibility of text matters less than layout stability and motion timing; the safest recipe with today's models is **image-conditioned generation** (render the real UI start frame and end frame deterministically from HTML/Figma, then ask the model for the in-between) because first/last-frame control is now supported by Gemini Omni, Veo 3.1, Wan 2.1-FLF2V/Wan 2.7, Luma Ray3.2 (16 keyframes) and reportedly Kling 4.0. This keeps typography out of the model's hands at the anchors, though TextVBench and arXiv 2611.00079 indicate text can still be fabricated or drift mid-clip.
- For abstract hero backgrounds, loops and logo flourishes (little or no text), any frontier model is adequate; text-heavy UI states are the risky category.
- Gemini Omni 1.2 Flash looks like the best cost/capability default for typography-bearing motion ($0.07/s, 15 s, start/end frames, conversational edits), with the caveat that the evidence is reviewer anecdotes rather than a benchmark.
- An open-weights stack that a student team can fine-tune (e.g. a UI-motion LoRA) realistically means Wan 2.2 / Wan 2.1-VACE (Apache 2.0) or LTX-2.x (non-OSI but permissive for small entities); the newest Wan generations are closed.
- Because Sora 2 was the top scorer in the only two UI/design-text evaluations found and is now discontinued, those numbers cannot be used to pick a current model; the team would need its own small UI-motion eval set.

### Gaps
- No benchmark, blog post or paper was found that systematically tests **current** models (Omni 1.2, Seedance 2.5, Kling 4.0, H3, Wan 3.0) on UI animations (scroll, hover, page transition). No UI-motion LoRA or UI-specific video model was found.
- The live Artificial Analysis leaderboard for December 2026 could not be opened (host blocked); ranking order is unverified.
- Exact per-model fps, first/last-frame support for Seedance 2.5 / H3 / Gen-4.5, and official (non-reseller) prices for Kling 4.0, Wan 3.0, Ray3.2 were not confirmed.
- Per-model scores from arXiv 2605.16223 and VTR-Bench (which model is best, how UI-like the scenarios are) were not readable.
- Camera/motion-trajectory control details (e.g. Kling motion brush, Wan Fun-Control/camera LoRAs) were not researched in this session.

---

## 2. Transparent / alpha-channel generation, video matting, and alpha video on the web

### Takeaway
Native RGBA video generation is now a real open-source option, centred on the Wan ecosystem: **Wan-Alpha** (T2V, CVPR 2026 Highlight) → **Wan-Alpha++** (RGBA image → transparent video, Oct 2026) → **UniRGBA** (Nov 2026), with TransPixeler and LayerFlow as earlier baselines; among commercial tools only Adobe Firefly is documented as hosting a TransPixeler-derived model. The fallback is generate-on-solid-background + matting (MatAnyone 2 is the strongest documented open model). On the web, alpha still needs dual encodes (VP9/AV1-alpha WebM + HEVC-alpha for Safari) or the stacked-alpha + WebGL approach, which Jake Archibald argues is both smaller and less buggy.

### Cited Findings

**Native RGBA generation**
- LayerDiffuse (Zhang & Agrawala, "Transparent Image Layer Diffusion using Latent Transparency", arXiv 2402.17113, 2024): the image-domain origin of "latent transparency"; SD/SDXL/Flux community ports exist [M] — [arXiv 2402.17113](https://arxiv.org/abs/2402.17113)
- TransPixeler (formerly TransPixar; arXiv 2501.03006, Jan 2025): extends pretrained DiT video models with alpha-specific tokens + LoRA to generate RGB and alpha jointly. Later papers note the appended alpha tokens add compute; the closed version is available only through Adobe Firefly, and the CogVideoX-based I2V variant has no public checkpoint/code [P for paper; the Firefly/I2V points are reported by later papers] — [TransPixeler](https://arxiv.org/html/2501.03006); [Wan-Alpha++ paper](https://arxiv.org/pdf/2610.26189)
- Wan-Alpha (arXiv 2509.24979, Sep 2025; CVPR 2026 Highlight per repo title): text-to-video with alpha built on Wan 2.1; a VAE encodes the alpha channel into the RGB latent space, plus a LoRA; authors claim better motion consistency, edge sharpness and semi-transparent effects (glow, smoke, hair) than TransPixeler; open code + weights on HF (`htdong/Wan-Alpha`); outputs RGBA WebM / animated WebP / PNG frames; hosted API on Segmind [P; comparisons are author-reported] — [arXiv 2509.24979](https://arxiv.org/html/2509.24979); [HF model](https://huggingface.co/htdong/Wan-Alpha); [Segmind](https://www.segmind.com/models/wan-alpha)
- Wan-Alpha++ (arXiv 2610.26189, Oct 2026; WeChatCV): "Animating a Single RGBA Asset into Controllable Transparent Video Effects" — RGBA image-to-video on Wan2.2-I2V-A14B with Wan-Alpha-VAE and I2V LoRAs. **Release status: inference code + "normal RGBA video" checkpoints released; "effect RGBA video" checkpoints and training code still to-do** [P] — [arXiv](https://arxiv.org/html/2610.26189); [GitHub WeChatCV](https://github.com/WeChatCV/Wan-Alpha_PlusPlus); [HF Wan-Alpha-I2V](https://huggingface.co/htdong/Wan-Alpha-I2V)
- UniRGBA (arXiv 2611.09069, Nov 2026): 4-channel RGBA causal video VAE via zero-initialised channel expansion + DoRA adapters on Wan2.1-T2V-14B; authors report beating Wan-Alpha on RGBA T2V while matching the RGB backbone on RGB metrics. Code/weights release not confirmed [P, abstract] — [arXiv 2611.09069](https://arxiv.org/abs/2611.09069)
- "Alpha as an Efficiency Signal: Visibility-Routed RGBA Image-to-Video Generation" (arXiv 2608.09355, Aug 2026) — another RGBA I2V method; details not read [P, title only] — [arXiv 2608.09355](https://arxiv.org/pdf/2608.09355)
- LayerFlow (arXiv 2506.04228, Jun 2025): unified layer-aware video generation — transparent foreground, background and blended video; later evaluations say it produces distorted objects [P; criticism from later papers] — [arXiv 2506.04228](https://arxiv.org/pdf/2506.04228)
- LayerT2V (arXiv 2508.04228): generates full video + background layer + multiple foreground RGB layers with alpha mattes in one inference; releases a dataset [P, abstract] — [arXiv 2508.04228](https://arxiv.org/pdf/2508.04228)
- Loopy (arXiv 2608.23090) also covers **RGBA looping** video (see §3) [P, per snippet] — [arXiv 2608.23090](https://arxiv.org/pdf/2608.23090)
- Commercial tools: searches surfaced no documentation of native alpha export from Kling, Runway, Pika, Seedance or Gemini Omni; consumer "transparent video" sites are mostly background-removal tools that export WebM/ProRes alpha [S] — [UniFab overview](https://unifab.ai/resource/how-to-make-video-background-transparent)

**Video matting for post-hoc removal**
- MatAnyone (arXiv 2501.14677, 2025): memory-propagation video matting, target assigned by first-frame mask [P] — [arXiv](https://arxiv.org/html/2501.14677v2)
- MatAnyone 2 (arXiv 2512.11782, Dec 2025, rev. Mar 2026): learned matting-quality evaluator used for training and data curation; VMReal dataset of 28 K real clips; open code with Python API, CLI and Gradio demo using SAM for mask selection [P] — [arXiv 2512.11782](https://arxiv.org/html/2512.11782v2)
- MatAnyone-E (arXiv 2610.35724, Oct 2026): efficient high-res variant — 8.1 FPS at 4K with 6.08 GB peak memory, quality largely preserved vs MatAnyone 2 [P] — [arXiv 2610.35724](https://arxiv.org/pdf/2610.35724)
- SAM2Matting (arXiv 2606.27339, Jun 2026): SAM 2 tracker + matting head; self-reported zero-shot wins over MatAnyone 2 and RVM [P, self-reported] — [arXiv 2606.27339](https://arxiv.org/pdf/2606.27339)
- RVM (Robust Video Matting): auxiliary-free (no mask needed), fast, but described by the MatAnyone papers as easily confused by ambiguous/human-like backgrounds; it is trained for human subjects [P via MatAnyone papers] — [MatAnyone](https://arxiv.org/html/2501.14677v2)
- BiRefNet (image dichotomous segmentation, often run per-frame for non-human objects/logos): widely used in ComfyUI pipelines, no temporal model [M] — [GitHub ZhengPeng7/BiRefNet](https://github.com/ZhengPeng7/BiRefNet)

**Delivering alpha video on the web**
- Chrome plays alpha in WebM VP8/VP9 [P] — [Chrome for Developers](https://developer.chrome.com/blog/alpha-transparency-in-chrome-video/)
- Safari supports VP9 but **not VP9 alpha**; it uses HEVC with alpha (iOS 13 / macOS Catalina onward), so the HEVC `<source>` must be listed first [P] — [Jake Archibald, 2024](https://jakearchibald.com/2024/video-with-transparency/); [Apple WWDC19 session 506](https://developer.apple.com/videos/play/wwdc2019/506/)
- Jake Archibald (2024): native alpha encoders are poor and buggy; stacking colour over alpha in one ordinary opaque video and recombining in a WebGL shader gives roughly half the file size or better, and allows AV1 (with HEVC fallback); published as the `stacked-alpha-video` web component [P] — [article](https://jakearchibald.com/2024/video-with-transparency/); [npm](https://npmjs.com/package/stacked-alpha-video)
- Pitfall: HEVC-alpha video uploaded as a WebGL texture loses alpha in Safari (WebKit bug 273006); on Windows Chrome only WebM keeps alpha in WebGL [P bug tracker / S forum] — [WebKit bug 273006](https://bugs.webkit.org/show_bug.cgi?id=273006); [Unity issue](https://issuetracker.unity3d.com/issues/webgl-player-does-not-display-transparent-backgrounds-when-using-mov-files-in-a-render-texture)
- MP4/H.264 cannot carry alpha (transparent areas render black); masters are usually kept as ProRes 4444 / PNG sequence and transcoded per target [S] — [UniFab](https://unifab.ai/resource/how-to-make-video-background-transparent)

### Inferences
- Two viable pipelines for transparent web assets: (A) **native RGBA** with Wan-Alpha (T2V) or Wan-Alpha++ (animate an existing RGBA logo/icon — exactly the "animated logo/icon" use case), self-hosted; (B) **closed frontier model on a flat chroma/solid background → MatAnyone 2 / SAM2Matting**. (A) gives correct semi-transparency (glow, smoke, glass); (B) gives higher base video quality but struggles with soft/emissive effects, which are common in motion design.
- Since Wan-Alpha++'s "effect" checkpoints were unreleased at the time of the snippet, glow/particle-type transparent effects from an RGBA asset may not yet be reproducible with public weights.
- Most matting models are trained on humans; for UI elements, logos and abstract shapes, generating on a known solid colour and using per-frame BiRefNet or simple colour-keying may be more reliable — this is untested inference.
- The stacked-alpha approach fits naturally after generation: write RGB and alpha halves from the RGBA frames with ffmpeg, encode once in AV1 + once in HEVC, composite in a shader. It also sidesteps the Safari WebGL alpha bug.

### Gaps
- No independent benchmark compares Wan-Alpha / Wan-Alpha++ / UniRGBA / TransPixeler; all comparisons are author-reported.
- Licences of Wan-Alpha(++) weights were not confirmed (base Wan is Apache 2.0).
- Whether Adobe Firefly currently exposes transparent video generation in its product/API was not verified first-hand.
- Current (late-2026) browser status of AV1-with-alpha and VP9-alpha in Safari was not re-checked; the Archibald article is from 2024.

---

## 3. Seamless looping, frame interpolation, super-resolution, and web delivery cost

### Takeaway
Looping has a dedicated, recent literature (Mobius 2025, DreamLoop Jan 2026, **Loopy Aug 2026 on Wan 2.2 incl. RGBA loops**) that outperforms the naive "same image as first and last frame" trick, which tends to produce near-static output. Post-processing is commodity: RIFE (MIT) / FILM (Apache-2.0) for interpolation, SeedVR2 / FlashVSR for one-step diffusion upscaling. On delivery, video costs grow with duration×fps×resolution while Lottie/Rive stay small and resolution-independent; scroll-scrubbed video needs all-intra or short-GOP encodes (several-fold larger files) or a canvas image sequence.

### Cited Findings

**Looping**
- Mobius (arXiv 2502.20307, Feb 2025): text → seamless looping video via latent shift, training-free; notes that frame-interpolation approaches with identical endpoints tend to yield mostly still output [P] — [arXiv 2502.20307](https://arxiv.org/pdf/2502.20307)
- DreamLoop (arXiv 2601.02646, Jan 2026): controllable cinemagraph from a single photo; fine-tunes a general I2V model on temporal bridging + motion conditioning; at inference the input photo is used as both first and last frame [P] — [arXiv 2601.02646](https://arxiv.org/abs/2601.02646)
- Loopy (arXiv 2608.23090, Aug 2026): "Seamless Video Loop Generation via Anchored Looping Shift of Positional Embedding"; built on Wan 2.2 14B with LoRA fine-tuning on a small curated loop dataset; compares against the first=last-frame baseline; also covers RGBA looping [P, abstract/snippet] — [arXiv 2608.23090](https://arxiv.org/pdf/2608.23090)
- LoopAnimate (arXiv 2404.09172, 2024): UNet-era method with asymmetric loop sampling to make first = last frame [P] — [arXiv 2404.09172](https://arxiv.org/pdf/2404.09172)
- ShoulderShot (arXiv 2508.07597): sliding-window diffusion with frame offset to produce loops, LoRA on Wan 2.1 14B [P] — [arXiv 2508.07597](https://arxiv.org/pdf/2508.07597)
- OuroWorld (arXiv 2610.12461, Oct 2026): endlessly looping 3D cinemagraphs of 3D worlds [P, title] — [arXiv 2610.12461](https://arxiv.org/pdf/2610.12461)
- Community LoRA `hmb/wan22-ti2v-5b-cinemagraph-lora` (rank 16, Wan2.2-TI2V-5B, static-camera looping GIF); author reports ~23 % of pixels still differ between first and last frame at step 250 — i.e. not yet a clean loop [P, model card] — [HF](https://huggingface.co/hmb/wan22-ti2v-5b-cinemagraph-lora)
- Closed-model route: any model with first+last-frame conditioning (Veo 3.1, Gemini Omni, Wan 2.7, Wan 2.1-FLF2V) can be given the same image twice — sources in §1; a third-party Omni guide warns that start/end frames far apart in framing/lighting give unstable motion [S] — [Artlist help](https://help.artlist.io/hc/en-us/articles/38948837028125-Gemini-Omni-1-1)

**Frame interpolation**
- RIFE (IFNet-based, MIT licence; v4.25/4.26 lite/standard/heavy variants in ComfyUI) vs FILM (pyramid-flow, Apache-2.0); one guide says RIFE is ~5–10× faster and FILM is preferred for large motion; neither is universally better [S] — [ComfyUI Wiki](https://comfyui-wiki.com/en/models/frame-interpolation/frame-interpolation); [Apatero](https://www.apatero.com/blog/rife-vs-film-video-frame-interpolation-comparison-2025)
- Survey for further reading: AceVFI (arXiv 2506.01061) [P] — [arXiv](https://arxiv.org/html/2506.01061v3); public benchmark — [MSU VFI benchmark](https://videoprocessing.ai/benchmarks/video-frame-interpolation.html)

**Video super-resolution**
- SeedVR2 (ByteDance Seed + NTU; arXiv 2506.05301; ICLR 2026): one-step diffusion video restoration via adversarial post-training with adaptive window attention; 1080p restoration in a single step; 3B weights reported Apache 2.0 (secondary claim) [P for paper; S for licence] — [arXiv 2506.05301](https://arxiv.org/abs/2506.05301); [ICLR proceedings](https://proceedings.iclr.cc/paper_files/paper/2026/hash/444d69470b24ded080183c907b711bbf-Abstract-Conference.html)
- FlashVSR (arXiv 2510.12747; Tsinghua / Shanghai AI Lab authors): streaming one-step diffusion VSR, ~17 FPS at 768×1408 on one A100; claims sharper textures than SeedVR2-3B [P, self-reported] — [arXiv 2510.12747](https://arxiv.org/html/2510.12747v1)
- Anecdotal comparison: SeedVR2 tends to win on short AI-generated/compressed clips, FlashVSR on longer real footage; SeedVR2 can over-crisp edges at high strength [S] — [upsampler](https://upsampler.com/blog/seedvr-vs-flashvsr-ai-video-super-resolution-2026)

**Web delivery cost**
- Scroll-scrubbed video: normal encodes with sparse keyframes let the browser land on only a few frames while seeking; all-intra (`-g 1`) makes seeks exact but inflates size — illustrative figures ~1–2 MB normal vs ~8 MB MP4 / ~13 MB WebM all-intra at 1280 px wide; compromises such as `-g 2` or `-g 6` are used [S, practitioner posts] — [hontran.dev](https://www.hontran.dev/blog/scroll-scrubbed-video-stutters-fix); [muffinman.io](https://muffinman.io/blog/scrubbing-videos-using-javascript/); [DEV: video scrubbing](https://dev.to/abhishekcghosh/playing-with-video-scrubbing-animations-on-the-web-29k)
- Alternative: extract JPEG/WebP frames (e.g. 12 fps, 1280 px) and draw to `<canvas>` — "frame N is frame N", no codec state; costs many image requests [S] — [DEV: Next.js + GSAP + canvas](https://dev.to/pratham7711/how-i-made-a-scroll-scrubbed-video-portfolio-fast-nextjs-15-gsap-canvas-1mj6)
- Lottie vs raster/video: LottieFiles argues raster/video payload grows with duration and frame rate while a Lottie's size is flat for a given animation; Lottie cannot represent camera-captured (or diffusion-generated pixel) footage [S, vendor] — [LottieFiles](https://lottiefiles.com/blog/working-with-lottie-animations/lottie-vs-raster-animation)
- Rive vs Lottie: Rive's binary claimed 10–15× smaller than equivalent Lottie JSON (example 240 KB → 16 KB); Rive exposes numeric inputs (e.g. scroll position) and state machines for interactivity [S, vendor] — [Rive blog](https://rive.app/blog/rive-as-a-lottie-alternative); [Callstack](https://callstack.com/blog/lottie-vs-rive-optimizing-mobile-app-animation)
- Stacked-alpha AV1 roughly halves alpha-video size versus native VP9/HEVC alpha [P] — [Jake Archibald](https://jakearchibald.com/2024/video-with-transparency/)

### Inferences
- A practical asset pipeline for "embed directly": generate at the model's native 720p/24 fps for ≤5 s → loop method (Loopy/Mobius on Wan, or first=last frame on a closed model, plus a short cross-fade as safety net) → RIFE to 48/60 fps if needed → SeedVR2/FlashVSR to 1080p+ → encode AV1/VP9 + H.264/HEVC fallback. Each stage is open source.
- Interpolators and diffusion upscalers are trained on natural video; flat vector-like graphics with hard edges and text are a likely failure mode (ghosting on fast-moving flat shapes, hallucinated texture on flat fills). No source tested this; it should be on the team's risk list.
- Diffusion output is pixels, so it can only ever be delivered as video / image sequence / sprite sheet. Hover micro-interactions and state-driven UI motion (which need interactivity, crisp scaling, tiny payload) remain better served by code/Lottie/Rive — which is the argument for the "reverse-engineer into code" branch for those categories, and "embed directly" for hero backgrounds, ambient loops and decorative transparent effects.
- Scroll-scrubbed diffusion video is feasible but expensive: a 5 s 720p all-intra clip is on the order of several MB per the practitioner figures above.

### Gaps
- No measured, like-for-like size/CPU comparison of video vs sprite sheet vs Lottie vs Rive for the same animation was found; all numbers are vendor or anecdotal.
- No source on sprite-sheet generation directly from video models, or on interpolation/VSR artefacts for flat motion graphics.
- Loopy code/weights availability and quantitative results not confirmed.
- GIMM-VFI and other newer interpolators were not covered by search results.

---

## 4. Layered / decomposed generation useful for UI

### Takeaway
Layered **image** generation/decomposition matured in 2025–2026 (Qwen-Image-Layered is the open, Apache-2.0 reference; OmniPSD, ART, PSDiffusion, LayerD, LaDe, PixelART around it), giving a route from a flat design frame to RGBA layers that can be animated individually in code. Layered **video** decomposition (Generative Omnimatte and follow-ups) exists but is research-grade and aimed at natural video; nothing targets UI video specifically.

### Cited Findings
- Qwen-Image-Layered (Alibaba Qwen; arXiv 2512.15603, Dec 2025; CVPR 2026): end-to-end diffusion model decomposing one RGB image into multiple semantically disentangled RGBA layers; RGBA-VAE + VLD-MMDiT; variable layer count (e.g. 3 or 8) and recursive decomposition; **Apache 2.0**, weights on HF/ModelScope, diffusers `QwenImageLayeredPipeline`, ComfyUI support, hosted on Replicate and fal. Limitation stated in README: weights are tuned for image→multi-RGBA; text→multi-RGBA quality is limited [P] — [arXiv 2512.15603](https://arxiv.org/html/2512.15603); [GitHub](https://github.com/QwenLM/Qwen-Image-Layered); [HF](https://huggingface.co/Qwen/Qwen-Image-Layered); [CVPR 2026](https://openaccess.thecvf.com/content/CVPR2026/html/Yin_Qwen-Image-Layered_Towards_Inherent_Editability_via_Layer_Decomposition_CVPR_2026_paper.html); [fal](https://fal.ai/models/fal-ai/qwen-image-layered/llms.txt)
- OmniPSD (NUS + Lovart AI; arXiv 2512.09247, Dec 2025): Flux-based diffusion transformer for text-to-PSD and image-to-PSD with RGBA-VAE; limited to a fixed four layers (background, foreground, text, effects) [P; limitation as described by later work] — [arXiv 2512.09247](https://arxiv.org/html/2512.09247v1)
- ART — Anonymous Region Transformer: variable multi-layer transparent image generation from a global prompt + anonymous region layout; layer-wise region crop scales to 50+ layers; each layer constrained to a spatially contiguous region [P via LaDe's related work] — [LaDe paper](https://arxiv.org/pdf/2603.17965)
- LayerD: graphic-design decomposition as iterative top-layer matting + background inpainting [P via related-work snippets] — [LaDe paper](https://arxiv.org/pdf/2603.17965)
- PSDiffusion (arXiv 2505.11468): generates multiple RGBA layers simultaneously with global-layer interaction (shadows/reflections) [P] — [arXiv 2505.11468](https://arxiv.org/pdf/2505.11468v2)
- LaDe (arXiv 2603.17965, Mar 2026): unified model for media-design generation, layered generation and design-image decomposition [P] — [arXiv 2603.17965](https://arxiv.org/pdf/2603.17965)
- PixelART (arXiv 2609.22789, Sep 2026): image-to-layer decomposition as pixel-native assignment-and-completion without latent autoencoders [P] — [arXiv 2609.22789](https://arxiv.org/pdf/2609.22789)
- Generative Omnimatte (Google DeepMind et al.; arXiv 2411.16683; CVPR 2025): video diffusion prior to decompose a video into a clean background + per-object RGBA layers including associated effects (shadows, reflections); RGBA layers fitted by optimisation [P] — [arXiv 2411.16683](https://arxiv.org/abs/2411.16683)
- Follow-ups: OmnimatteZero and EasyOmnimatte (2026) are cited as generative layered-video methods; "Explicit Layer Modeling for Video Object Insertion and Layer Decomposition" (arXiv 2607.25802, Jul 2026; DBL-Decompose recovers clean background video + RGBA foreground); REVEAL (arXiv 2611.22645) on amodal video content [P, title/abstract level] — [arXiv 2607.25802](https://arxiv.org/html/2607.25802v1); [REVEAL](https://arxiv.org/pdf/2611.22645)
- Layer-aware video *generation* (LayerFlow, LayerT2V, Wan-Alpha++) — see §2.

### Inferences
- A structure-first pipeline is plausible: (1) generate or render a key frame of the design, (2) decompose with Qwen-Image-Layered into RGBA layers (or keep the real DOM layers if the design already exists as HTML), (3) animate each layer either with code (transform/opacity driven by a VLM-written spec) or with an RGBA I2V model (Wan-Alpha++), (4) composite in the browser. This yields web-native, editable motion rather than one opaque video.
- Decomposing a **generated video** into UI layers with omnimatte-style methods is unlikely to be robust today: these methods assume natural scenes with a camera and physical objects; UI has overlapping translucent panels, text and no "background plate". Untested.
- Design-layout generation (layout → layered image) could act as a conditioning scaffold, but no work was found connecting layout generators to video models.

### Gaps
- Design-layout generation literature (LayoutGPT/LayoutDM-style, 2025–2026 successors) was not searched in depth; no citations collected.
- No evidence on how well Qwen-Image-Layered handles UI screenshots (dense small text, icons) versus posters/photos.
- No layered-video decomposition result on screen content.

---

## 5. UI/GUI-specific generative work and UI animation datasets

### Takeaway
UI-specific generative work is concentrated in (a) static UI-screenshot diffusion (UI-Diffuser, ControlGUI) and (b) GUI "world models" that predict the next screen for agents (NeuralOS, UISim, Code2World, MobileDreamer). Notably, the field is drifting toward **predicting renderable code or layouts rather than pixels** (Code2World, UISim's layout stage), which is itself a signal about pixel diffusion's weakness on UI. **No public dataset of designed UI animations/micro-interactions (Dribbble/Awwwards/Mobbin-style) was found**; the nearest resources are GUI screen-recording datasets for agents and the 2026 video-to-code benchmarks.

### Cited Findings
- NeuralOS (arXiv 2507.08800, Jul 2025; ICLR 2026; Deng lab, Waterloo): simulates an OS GUI by predicting screen frames directly from mouse/keyboard events — RNN state tracker + diffusion renderer [P] — [arXiv 2507.08800](https://arxiv.org/pdf/2507.08800); [neural-os.com](https://neural-os.com/reading-list/papers/2602.09856/)
- UISim (arXiv 2509.21733, Sep 2025): image-based mobile UI simulator; two stages — predict next-screen layout, then a diffusion renderer trained on layout–image pairs; built on Android in the Wild; includes a video-generator baseline whose final frame is taken as the next screen [P] — [arXiv 2509.21733](https://arxiv.org/html/2509.21733)
- Code2World (arXiv 2602.09856, Feb 2026): GUI world model via renderable code — an MLLM emits HTML for the next state and a browser renders it (Android navigation) [P] — [arXiv 2602.09856](https://arxiv.org/pdf/2602.09856)
- Survey "Agentic World Modeling" (arXiv 2604.22748, Apr 2026) lists CUWM (desktop software, long-horizon state), MobileDreamer (GUI → task-related sketches), MobileWorldBench (1.4 M state–action–next-state triplets) [P, survey snippet] — [arXiv 2604.22748](https://arxiv.org/pdf/2604.22748)
- Static UI diffusion: UI-Diffuser (arXiv 2306.06233; Stable Diffusion fine-tuned on Rico) and UI-Diffuser-V2 (135 k UI–caption pairs from SCapRepo) [P] — [arXiv 2306.06233](https://arxiv.org/pdf/2306.06233); [On AI-Inspired UI-Design](https://arxiv.org/html/2406.13631)
- ControlGUI (arXiv 2502.03330, rev. Mar 2026): diffusion model for GUI ideation conditioned on wireframes, text and visual-flow patterns via dual adapters; dataset of ~72.5 k GUI screenshots with wireframes [P] — [arXiv 2502.03330](https://arxiv.org/html/2502.03330v3)
- "Automated UI Interface Generation via Diffusion Models" (arXiv 2503.20229): text + sketch conditional diffusion [P] — [arXiv 2503.20229](https://arxiv.org/pdf/2503.20229)
- GUI video datasets: GUI-World (arXiv 2406.10819; ICLR 2025) — 12,379 GUI videos across six scenarios with human-annotated keyframes, captions and QA, collected from YouTube and self-recorded with OBS; public [P] — [project page](https://gui-world.github.io/); [arXiv 2406.10819](https://arxiv.org/pdf/2406.10819). Also VideoGUI, UI-Vision, VideoWebArena (instructional/agent screen recordings) [P, mentioned in GUIDE paper] — [arXiv 2603.25864](https://arxiv.org/pdf/2603.25864)
- Animation-focused, code-paired data (closest thing to a "UI animation dataset"): AnimWeb-Bench — 124 real webpages × 33 animation types with reference videos and static assets; Animation2Code — 1,069 motion-graphics video–code pairs; WebVideo2Code-Bench — UI interaction videos [P, abstract-level] — [AnimWeb-Bench](https://arxiv.org/html/2611.09769v1); [Animation2Code](https://arxiv.org/html/2606.28593v1); [Video2Code](https://arxiv.org/pdf/2606.20711v1)
- Design-video evaluation data with per-component boxes and animation type/timing metadata plus deterministic reference renders is proposed in arXiv 2605.16223 [P] — [arXiv 2605.16223](https://arxiv.org/abs/2605.16223)

### Inferences
- Because animation-rich web pages can be *rendered deterministically* (headless browser recordings of real sites / CodePen / AnimWeb-Bench pages), the team can synthesise its own (video, code, metadata) pairs for evaluation or for a UI-motion LoRA; this appears to be how 2026 benchmarks were built and compensates for the lack of a Dribbble-style dataset.
- GUI world models show that next-frame prediction of screens is learnable, but they model *state transitions for agents* (what the screen becomes), not *designed motion* (easing, choreography). They are weak evidence about motion-design quality.
- The Code2World / Code2Video trend suggests a hybrid design: use diffusion video for look-and-feel exploration and non-text visual richness, but treat code as the source of truth for layout and text.

### Gaps
- No dataset scraped from Dribbble/Awwwards/Mobbin, and no "Rico animations" resource, surfaced in search (the original Rico dataset did include interaction traces/animations [M], but I could not source its current availability or use for video training).
- No UI-animation-specific diffusion model, LoRA or fine-tune was found (searched generally; Civitai/HF LoRA hubs not searched directly).
- No evidence about frontier video models fine-tuned on screen recordings.

---

## 6. Agentic prompt-writing / asset-selection pipelines and automatic evaluation

### Takeaway
"LLM-as-director" multi-agent pipelines with VLM-in-the-loop critique and prompt refinement are established (VQQA, Co-Director, and several Nov 2026 code-to-video agents), and learned evaluators (VideoScore2, VBench-2.0, RAVEN-Eval) support best-of-N selection. None is tuned for UI/design video; the design-specific metric framework in arXiv 2605.16223 (layout fidelity, motion correctness, temporal quality, text recoverability) is the most transferable piece.

### Cited Findings
- VQQA (arXiv 2603.12310, Mar 2026): multi-agent framework for video evaluation and quality improvement — a Question-Generation agent forms visual queries, a QA agent scores the video, a Prompt-Refinement agent rewrites the prompt; a VLM checks candidates against the *initial* prompt to prevent semantic drift; applicable across input modalities/tasks [P] — [arXiv 2603.12310](https://arxiv.org/html/2603.12310)
- Co-Director (arXiv 2604.24842, Apr 2026): agentic generative video storytelling using Gemini 3 Pro for scripting, framing storytelling as global optimisation [P] — [arXiv 2604.24842](https://arxiv.org/pdf/2604.24842)
- VideoScore2 (arXiv 2509.22799, Sep 2025): "think before you score" generative-video evaluator; used for best-of-N selection (n = 5) [P] — [arXiv 2509.22799](https://arxiv.org/pdf/2509.22799)
- VBench-2.0: benchmark suite for intrinsic faithfulness (physics, commonsense etc.), an evaluation suite rather than a generator [P via citing papers; primary link from memory M] — [VBench-2.0 arXiv 2503.21755](https://arxiv.org/abs/2503.21755)
- RAVEN-Eval (arXiv 2608.09111, Aug 2026): rubric-guided automatic evaluation of video models based on LMM preference judgement [P, title] — [arXiv 2608.09111](https://arxiv.org/pdf/2608.09111)
- DirectorBench (arXiv 2605.30090, May 2026): diagnosing long-form video generation with personalised multi-agent evaluation; VAHBench (arXiv 2611.20535): harness benchmark for agentic long-video generation; StudioBench (arXiv 2611.28902): agentic MLLMs for audiovisual creation [P, titles] — [DirectorBench](https://arxiv.org/pdf/2605.30090); [VAHBench](https://arxiv.org/pdf/2611.20535); [StudioBench](https://arxiv.org/pdf/2611.28902)
- Code-driven video agents with perceptual feedback loops: VibeVideoAgent (arXiv 2611.34237, "closing the perceptual loop for code-driven video generation"), CodeReel (arXiv 2611.22967, frame reuse/scheduling for code-to-video agents), WorldDraft (arXiv 2611.16217, "if code builds the world, can video models just render it?") [P, titles only] — [VibeVideoAgent](https://arxiv.org/pdf/2611.34237); [CodeReel](https://arxiv.org/pdf/2611.22967); [WorldDraft](https://arxiv.org/pdf/2611.16217)
- Curated list of reward/preference-driven post-training for video generation [P] — [awesome-rl-for-video-generation](https://github.com/chrisliu298/awesome-rl-for-video-generation)
- Design-video metric framework (layout / motion / temporal / content incl. text recoverability) — [arXiv 2605.16223](https://arxiv.org/abs/2605.16223); text-specific automatic metrics — [VTR-Bench](https://arxiv.org/html/2610.01499), [TextVBench](https://arxiv.org/html/2610.13412)

### Inferences
- A reasonable agent loop for this project: planner LLM writes a shot spec (start/end frame references, motion verbs, timing, "no camera move", background colour for keying) → generate N candidates on a cheap tier (e.g. Omni Flash at $0.07/s ⇒ ~$0.35 per 5 s candidate) → VLM critic with UI-specific checks (OCR of text vs reference frames, layout IoU against the start/end frames, loop-closure pixel difference, flicker) → VQQA-style prompt refinement → final selection. Generic scores (VBench, VideoScore2) reward photorealism/physics and are probably mis-calibrated for flat UI content — inference, not tested.
- Deterministic anchors (rendered first/last frames) make automatic checking much easier than for open-ended T2V: OCR and structural similarity against known ground truth are cheap, objective selection signals.
- WorldDraft's premise (code builds structure, video model renders) matches the hybrid suggested in §5 and is worth reading in full by the team.

### Gaps
- Only titles/abstract snippets were available for most Nov 2026 agent papers; architectures and results are unverified.
- No agentic pipeline specifically for UI/motion-design video generation or asset selection was found.
- No evidence on how VideoScore2 / VBench-2.0 behave on screen-like or flat-graphic content.
- Commercial "prompt enhancer"/auto-director features inside Gemini Omni, Kling, Seedance were not researched.
