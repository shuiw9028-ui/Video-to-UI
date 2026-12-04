# 05 MiniMax H3:官方接口、开放权重与 LoRA 训练(截至 2026-12-04)

> **方法与标注(写作者必读)**
> - 检索日期 2026-12-04。不重复 `07_竞品与模型现状.md` 已有内容,只补"能直接写客户端、能决定怎么训 LoRA"的事实。
> - 访问路径:`platform.minimax.io` 文档页直接取其 Markdown 版(URL 后加 `.md`,内含完整 OpenAPI YAML);中国站 `platform.minimaxi.com`、fal、Hugging Face、GitHub、ModelScope 页面经 r.jina.ai 阅读代理读取全文;Hugging Face / GitHub / Civitai 列表用其公开 API。未登录、未创建任何账号或密钥,**没有实际调用过任何生成接口**。
> - 标注:〔实抓〕= 读到了一手页面全文;〔摘要〕= 仅搜索引擎摘要;〔二手〕= 第三方转述;〔推断〕= 本笔记作者的推断或换算。
> - 中国站与国际站不同之处均单独写明。中国站文档域名 `platform.minimaxi.com` 现在会跳转到 `platform.minimax.cn`。

---

## Q1. 官方 MiniMax 视频 API:端点、鉴权、模型名、首末帧字段、规格、异步流程、限流、报错、价格

### Takeaway
H3 走的是**新的 V2 接口** `POST /v2/video_generation`(国际站 `https://api.minimax.io`,中国站 `https://api.minimax.cn`),首末帧用 `content[]` 里两个 `image_url` 项加 `role: first_frame / last_frame` 表达;旧的 `/v1/video_generation`(`first_frame_image` / `last_frame_image` / `prompt_optimizer`)只服务 Hailuo-02,不能调 H3。对界面动效实验最要紧的三条限制:**最短 4 秒且只能整秒**、**分辨率只有 480P / 768P / 2K 三档(没有 1280×720)**、**官方接口没有中间关键帧**。

### Cited Findings

**端点与鉴权〔实抓〕**
- 创建任务:`POST https://api.minimax.io/v2/video_generation`;请求头 `Authorization: Bearer <API_key>`、`Content-Type: application/json` — [Create Video Generation Task](https://platform.minimax.io/docs/api-reference/video-generation-v2-create)
- 查询任务:`GET https://api.minimax.io/v2/query/video_generation/{task_id}`;只能查最近 7 天的任务,超出返回 `invalid task_id` — [Query Task](https://platform.minimax.io/docs/api-reference/video-generation-v2-query)
- 同组还有:List Tasks、Cancel or Delete Task、`/v2/h3_context_ir`(提示词增强,只返回文本)、`/v2/video_regeneration`(768P → 2K 再生成)— [Video Generation 指南](https://platform.minimax.io/docs/guides/video-generation)
- **中国站**:示例 curl 的地址是 `https://api.minimax.cn/v2/video_generation`,其余请求结构相同 — [创建视频生成任务(中国站)](https://platform.minimaxi.com/docs/api-reference/video-generation-v2-create)

**模型名(`model` 字段)〔实抓〕**
- **国际站** 7 个:`MiniMax-H3`、`MiniMax-H3-Highspeed`、`MiniMax-H3-Lite`、`MiniMax-H3-Max`、`MiniMax-H3-Max-Turbo`、`MiniMax-H3-MG`(MachGen 托管)、`MiniMax-H3-NC`(Nunchux AI 托管)。`MiniMax-H3` 的 480P 由 RunningHub 提供,仍写 `model=MiniMax-H3` + `resolution=480P` — [Create Video Generation Task](https://platform.minimax.io/docs/api-reference/video-generation-v2-create)
- **中国站** 只有 4 个:`MiniMax-H3`、`MiniMax-H3-Highspeed`、`MiniMax-H3-Lite`、`MiniMax-H3-Max`;中国站的 `MiniMax-H3` 只列 `768P` / `2K`(没有 480P)— [创建视频生成任务(中国站)](https://platform.minimaxi.com/docs/api-reference/video-generation-v2-create)

**请求字段(OpenAPI schema `VideoGenerationV2Req`)〔实抓〕** — [Create Video Generation Task](https://platform.minimax.io/docs/api-reference/video-generation-v2-create)

| 字段 | 必填 | 取值与约束 |
|---|---|---|
| `model` | 是 | 见上 |
| `content` | 是 | 数组;每项 `type` ∈ `text` / `image_url` / `video_url` / `audio_url`,可带 `role`。**每个请求必须有一条非空 `text`**(提示词必填),单条 `text` ≤ 7000 字符 |
| `resolution` | 是 | `480P` / `768P` / `2K`;`MiniMax-H3`:三档都有(国际站);Highspeed / Lite / Max / Max-Turbo / NC:`480P`、`768P`;MG:`768P`、`2K` |
| `duration` | 是 | **整数秒**;H3 / Highspeed / Lite / MG / NC:`4`–`15`;Max / Max-Turbo:`5`–`15` |
| `ratio` | 否 | `adaptive`(默认)/ `21:9` / `16:9` / `4:3` / `1:1` / `3:4` / `9:16`。文生视频必须给具体比例;**带 `first_frame` / `last_frame` 时比例由输入图决定,传别的值不报错但被忽略**;参考生视频可选,但 Lite 与 NC 不支持 `adaptive` |
| `extra.prompt_expansion_mode` | 否 | **仅 `MiniMax-H3-Max` 与 `MiniMax-H3-Max-Turbo`**:`disabled` / `balanced`(默认)/ `quality`;`extra` 不允许其他字段 |
| `generate_audio` | 否 | 默认 `true`;`false` 输出无声视频 |
| `callback_url` | 否 | 先发带 `challenge` 的校验请求,须 3 秒内原样返回;之后每次状态变化 POST 一次,结构同查询接口 |
| `response_format` | 否 | `task`(默认,结果包在 `task` 下)/ `flat` |

- `role` 取值:`first_frame`、`last_frame`、`reference_image`、`reference_video`、`reference_audio`。**首末帧与参考类角色互斥,不能混用**。只有一张图且不写 role 时默认当首帧 — 同上
- `image_url.url` 支持三种写法:公网 URL;`mm_file://{file_id}`;`data:image/<format>;base64,<Base64>`。图片限制:JPG / JPEG / PNG / WEBP / HEIC / HEIF,单张 ≤ 30 MB,宽高 256–5760 px,宽高比 0.4–2.5;整个请求体 ≤ 64 MB — 同上
- 文档自身有一处不一致:组合说明里列了"只给尾帧(`text` + 1 张 `role=last_frame`)",但 `role` 字段说明又写 `last_frame`"must be paired with first_frame" — 同上

**首末帧请求示例(官方指南 Python 示例里的 payload,原样转成 JSON)〔实抓〕** — [Video Generation 指南](https://platform.minimax.io/docs/guides/video-generation)

```json
{
  "model": "MiniMax-H3",
  "content": [
    {"type": "text", "text": "A little girl grows up."},
    {"type": "image_url", "image_url": {"url": "https://filecdn.minimax.chat/public/fe9d04da-f60e-444d-a2e0-18ae743add33.jpeg"}, "role": "first_frame"},
    {"type": "image_url", "image_url": {"url": "https://filecdn.minimax.chat/public/97b7cd08-764e-4b8b-a7bf-87a0bd898575.jpeg"}, "role": "last_frame"}
  ],
  "duration": 5,
  "resolution": "2K"
}
```

**创建成功的响应〔实抓〕**

```json
{ "task_id": "424010985738629" }
```

**查询成功的响应(`response_format=task`)〔实抓〕** — [Create Video Generation Task](https://platform.minimax.io/docs/api-reference/video-generation-v2-create)

```json
{
  "task": {
    "id": "424010985738629",
    "model": "MiniMax-H3",
    "status": "succeeded",
    "created_at": 1785125529,
    "updated_at": 1785125946,
    "content": { "url": "https://your-cdn.example.com/h3-generated-2k-output.mp4" },
    "resolution": "2K",
    "duration": 5,
    "usage": { "total_seconds": 5, "input_seconds": 0, "output_seconds": 5, "input_image_count": 0 },
    "ratio": "16:9",
    "task_type": "generation",
    "modality": "video"
  }
}
```

**异步流程〔实抓〕**
- 创建 → 拿 `task_id` → 轮询查询接口(官方示例每 10 秒一次)→ `status=succeeded` 后直接从 `task.content.url` 下载;**V2 不需要再用 file_id 换下载地址** — [Video Generation 指南](https://platform.minimax.io/docs/guides/video-generation)
- `status` 取值:`queued` / `running` / `succeeded` / `failed` / `cancelled`。失败时 `task.error` 带 `code` 与 `message`(示例:`"code": "1026"`,提示词含敏感内容)— [Query Task](https://platform.minimax.io/docs/api-reference/video-generation-v2-query)
- `content.url` 是限时地址,过期后重新查询可拿到新地址;页面没写有效时长 — [Query Task](https://platform.minimax.io/docs/api-reference/video-generation-v2-query)
- 示例里一条 2K、5 秒任务的 `created_at` 与 `updated_at` 相差 417 秒(只是文档示例值,不是实测时延)— 同上

**报错格式〔实抓〕** — [Create Video Generation Task](https://platform.minimax.io/docs/api-reference/video-generation-v2-create)
- V2 用真实 HTTP 状态码加 OpenAI 风格报错体,内部码写在 `message` 末尾括号里:

```json
{
  "type": "error",
  "error": {
    "type": "rate_limit_error",
    "message": "rate limit, please retry later (1002)",
    "http_code": "429"
  },
  "request_id": "021785229015510a2c883cf675b9804d"
}
```

- 对照:400 `bad_request_error`(2013 参数错)、401 `authorized_error`(1004 鉴权失败)、402 `insufficient_balance_error`(1008 余额不足)、422 `unprocessable_entity_error`(1026 敏感内容)、429 `rate_limit_error`(1002)、500 `server_error`(1000)、529 `overloaded_error` — [Query Task](https://platform.minimax.io/docs/api-reference/video-generation-v2-query)

**限流〔实抓,国际站〕**
- Video Generation V2 / MiniMax-H3:**300 RPM,最多 30 个进行中任务**;旧 Hailuo 系列 20 RPM — [Rate Limits](https://platform.minimax.io/docs/guides/rate-limits)

**输出帧率与像素尺寸**
- 官方 API 文档没有帧率字段,也没有写输出帧率。模型卡写输出 **24 FPS**,默认短边 768 px,2K 靠 H3-Regenerate-2K 得到 〔实抓〕 — [Hugging Face 模型卡](https://huggingface.co/MiniMaxAI/MiniMax-H3);[GitHub README](https://github.com/MiniMax-AI/MiniMax-H3)
- 768P 的 16:9 画布在社区用法中是 1344×768(短边 768,宽高需被 32 整除)〔实抓,第三方模型卡与训练器文档〕 — [ReFrameVideo-LoRA 模型卡](https://huggingface.co/VoidEclipseAI/ReFrameVideo-LoRA);[fal i2v trainer](https://fal.ai/models/minimax/h3/i2v/trainer/llms.txt)
- 开放权重的帧数只能取 `17k+5`:请求 5 秒实际渲染 124 帧(5.17 秒)〔实抓,ComfyUI 文档讲的是本地运行〕 — [ComfyUI MiniMax H3 教程](https://docs.comfy.org/tutorials/video/minimax/minimax-h3)

**提示词增强**
- V2 接口**没有** `prompt_optimizer` 字段。增强是独立接口 H3-Context-IR(按 token 计费),另外 Max / Max-Turbo 有 `extra.prompt_expansion_mode` 〔实抓〕 — [Create Video Generation Task](https://platform.minimax.io/docs/api-reference/video-generation-v2-create);[Video Generation 指南](https://platform.minimax.io/docs/guides/video-generation)
- 旧接口(仅 `MiniMax-Hailuo-02`)才有 `prompt_optimizer`(默认 `true`)、`first_frame_image`、`last_frame_image`,提示词上限 2000 字符,时长 6 或 10 秒 〔实抓〕 — [Start / End to Video(Legacy)](https://platform.minimax.io/docs/api-reference/video-generation-fl2v)

**价格(按输出秒计;同一模型同一分辨率下各任务类型同价)〔实抓〕**

| 模型 | 分辨率 | 国际站 USD/秒 | 中国站 CNY/秒 |
|---|---|---|---|
| MiniMax-H3 | 2K | $0.13 | ¥0.80 |
| MiniMax-H3 | 768P | $0.08 | ¥0.50 |
| MiniMax-H3-Highspeed | 768P | $0.06 | ¥0.40 |
| MiniMax-H3-Highspeed | 480P | $0.04 | ¥0.26 |
| MiniMax-H3-Lite | 768P | $0.04 | ¥0.26 |
| MiniMax-H3-Lite | 480P | $0.025 | ¥0.16 |
| MiniMax-H3-Max(国际站标 Provider: fal) | 768P | $0.08 | ¥0.50 |
| MiniMax-H3-Max | 480P | $0.05 | ¥0.33 |
| MiniMax-H3-Regeneration(768P → 2K) | — | $0.05 | ¥0.30 |

- 来源:[国际站定价](https://platform.minimax.io/docs/pricing/overview);[中国站定价](https://platform.minimaxi.com/docs/pricing/overview)
- 旗舰三款每任务前 5 张输入图免费,超出每张 $0.04 / $0.03 / $0.02(中国站 ¥0.20 / ¥0.20 / ¥0.13);H3-Max 只免前 2 张;输入视频按时长计费;音频输入免费 — 同上
- 国际站独有的扩展模型:Max-Turbo(768P t2v/i2v $0.04/秒)、MG(2K t2v/i2v $0.10/秒,768P $0.04/秒)、NC(768P $0.03/秒,480P $0.022/秒)、RH(480P $0.038/秒)— [国际站定价](https://platform.minimax.io/docs/pricing/overview)
- H3-Context-IR:国际站输入 $0.90 / 输出 $3.60 每百万 token;中国站 ¥5.80 / ¥23.00 — 同上
- **更正既有笔记**:07 号笔记写的"H3-Lite / Highspeed / H3 = $0.04 / $0.06 / $0.13"里,前两个是 768P 价,$0.13 是 2K 价;H3 的 768P 是 $0.08。

### Inferences
- **4 秒下限对界面动效是硬约束**:一个 300–600 ms 的过渡只占 4 秒片段的一成左右。官方接口无法请求更短,只能在提示词里约定"先静止、后运动、再静止"并在后处理裁切,或改用 fal 的 H3 Max(最短 0.92 秒,见 Q6)。
- **不能精确拿到 1280×720**:首末帧模式下画布比例跟随输入图(宽高比 0.4–2.5 之内都可以),档位只有 480P / 768P / 2K。16:9 的 768P 大概率是 1344×768。建议按 1344×768(或其整数倍)渲染首末帧,避免模型侧缩放裁切;实际输出像素需首次调用后用 ffprobe 确认。
- 实际时长可能略长于请求值(本地是 17k+5 帧网格,5 秒 → 5.17 秒);官方 API 是否同样多出帧,文档没写,客户端不要假设帧数等于 `duration × 24`。
- 单次实验成本(按表换算):4 秒首末帧,H3-Lite 480P 约 $0.10(¥0.64),H3-Lite 768P 约 $0.16(¥1.04),H3 768P 约 $0.32(¥2.00),H3 2K 约 $0.52(¥3.20)。两张输入图在免费额度内。
- 界面动效不需要声音,应固定传 `generate_audio: false`;文档没有说无声会降价。
- 旗舰模型在托管侧是否自动做提示词改写,官方文档没有明说;fal 的字段说明里提到"由 MiniMax 托管 API 内部完成的扩写"这一情形,暗示托管侧可能有内部扩写。想要可控就用 H3-Max 并传 `prompt_expansion_mode: "disabled"`,或在 fal 上关掉。

### Gaps
- 中国站的限流页、报错页没有单独打开;300 RPM / 30 并发是国际站数字。
- 中国站是否仍接受旧域名 `api.minimaxi.com`,未验证;文档示例已是 `api.minimax.cn`。
- `content.url` 的有效时长、典型生成时延、失败是否计费,文档未写明。
- 768P / 480P / 2K 各比例对应的确切像素尺寸,官方 API 文档没有表格。
- 两个平台的账号、余额是否互通未查(通常不互通,属常识性猜测,未核实)。

---

## Q2. 官方 API 有没有遮罩 / 局部重绘 / 视频到视频 / 参考视频?有没有 seed?

### Takeaway
官方 V2 接口**没有遮罩或局部重绘参数,也没有 seed**。有"参考视频"(`role=reference_video`,最多 3 段、合计 ≤ 15 秒),但它是参考而非逐像素锁定,且**与首末帧互斥**。要 seed 只能走 fal;要"锁住静态区域"目前只有开放权重 + 专门 LoRA(ReFrameVideo 的做法)这一条路。

### Cited Findings
- `VideoGenerationV2Req` 的全部属性为 `model`、`content`、`resolution`、`duration`、`ratio`、`extra`、`generate_audio`、`callback_url`、`response_format`;schema 里没有 `seed`、`mask`、`negative_prompt`、`fps` 〔实抓〕 — [Create Video Generation Task](https://platform.minimax.io/docs/api-reference/video-generation-v2-create)
- 参考生视频:最多 9 张参考图、3 段参考视频、3 段参考音频,合计 ≤ 12 个文件;参考视频每段 2–15 秒、合计 ≤ 15 秒,MP4 / MOV,H.264 / H.265,≤ 50 MB,帧率 23.976–60;输入视频按秒另计费 〔实抓〕 — [Create Video Generation Task](https://platform.minimax.io/docs/api-reference/video-generation-v2-create);[Video Generation 指南](https://platform.minimax.io/docs/guides/video-generation)
- 首末帧角色与参考类角色不能同时出现 〔实抓〕 — [Create Video Generation Task](https://platform.minimax.io/docs/api-reference/video-generation-v2-create)
- 唯一的"视频进、视频出"官方接口是 Video Regeneration(`role=base_video`),用途是把 768P 结果再生成为 2K,需复现原任务全部 `content`,且 base_video 必须带音轨 〔实抓〕 — [Video Generation 指南](https://platform.minimax.io/docs/guides/video-generation)
- fal 的 H3 / H3 Max 端点都有 `seed`(整数,省略则随机),输出里回传 `seed` 〔实抓〕 — [fal H3 Max ref2v](https://fal.ai/models/minimax/h3-max/reference-to-video/llms.txt);[fal H3 i2v LoRA](https://fal.ai/models/minimax/h3/image-to-video/lora/llms.txt)
- fal 自己的经验:同 seed、同 LoRA、同 scale 可复现;换了 LoRA 或 scale 后同 seed 的构图也会分叉 〔实抓〕 — [fal LoRA 训练指南](https://fal.ai/learn/devs/how-to-train-a-lora-for-minimax-h3)
- ReFrameVideo 的"锁区域"不是模型原生功能:它是在 **Ref2VA** 权重上加 LoRA,教模型把纯灰(RGB 128)区域当作待填充区,输入为粗剪视频 + 重绘遮罩 + 可选首帧;作者自述保留区域不是逐像素贴回 〔实抓〕 — [ReFrameVideo-LoRA 模型卡](https://huggingface.co/VoidEclipseAI/ReFrameVideo-LoRA)
- fal 上还有 `minimax/h3-max/extend-video`、`recast`、`relight`、`director`、`reference-director`、`lip-sync/image-to-video` 等端点 〔实抓,仅在 fal 搜索页看到端点名,未读各自文档〕 — [fal 模型搜索](https://fal.ai/models?q=minimax%20h3)

### Inferences
- 官方接口做不到"遮罩锁静态区"。团队"粗剪 + 遮罩 + 首帧"三件套的设想,在托管 API 上没有对应输入;可行替代是(a)首末帧都取自真实 DOM 渲染,生成后**把静态区域用 DOM 渲染结果贴回**;(b)本地或 fal 的 Ref2VA + ReFrameVideo 式 LoRA。
- 没有 seed 意味着官方接口的结果不可复现,做"可用率"统计时每个条件要多采样;需要可复现对照时用 fal 端点。
- 把一段参考视频当"运动参考"喂给参考生视频模式,就拿不到首末帧锚定——两者互斥。fal 的 H3 Max reference-to-video 端点似乎没有这个互斥(同时有 `image_url` / `end_image_url` 与 `reference_*_urls`,见 Q6)。

### Gaps
- fal 的 recast / relight / director 端点是否提供遮罩或区域控制,未读。
- 官方是否有白名单内的 seed 或遮罩能力,公开文档没有迹象。

---

## Q3. 开放权重:是否真的存在、哪些变体、规模、显存、帧率分辨率、许可证、与 API 模型是否相同

### Takeaway
**权重确实开放**:`huggingface.co/MiniMaxAI/MiniMax-H3` 存在且不设访问门槛,ModelScope 上是 `MiniMax/MiniMax-H3`(不是 `MiniMaxAI/`)。开放的是 768P 基座的两个检查点(FL2VA 与 Ref2VA),33B 参数;提示词增强模块和 2K 再生成模块没有开放。许可证是自定义的 **MiniMax H3 Community License**:允许商用和发布衍生 LoRA,但**排除欧盟、英国、韩国、美国**,年收入超 2000 万美元需另行授权,并且**禁止用 H3 的输出去改进其他 AI 模型**。

### Cited Findings

**是否存在〔实抓〕**
- Hugging Face 仓库 `MiniMaxAI/MiniMax-H3`:创建于 2026-07-28,最后修改 2026-11-24,`gated: false`,6,796 likes,月下载 5,450,856,许可证标签 `license:other` — [Hugging Face API](https://huggingface.co/api/models/MiniMaxAI/MiniMax-H3)
- ModelScope:`MiniMax/MiniMax-H3` 存在(API 返回 Code 200,下载 874,391,License 字段 `other`);`MiniMaxAI/MiniMax-H3` 返回"record not found" — [ModelScope API](https://modelscope.cn/api/v1/models/MiniMax/MiniMax-H3)
- 官方 GitHub:`github.com/MiniMax-AI/MiniMax-H3`,README 指向同一许可证 — [GitHub](https://github.com/MiniMax-AI/MiniMax-H3)
- DiffSynth-Studio 更新日志把 H3 开源日期记为 2026-08-03;许可证文本写"release date/License date: August 2, 2026" — [DiffSynth-Studio](https://github.com/modelscope/DiffSynth-Studio);[LICENSE](https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/main/LICENSE)

**变体与规模〔实抓〕** — [Hugging Face 模型卡](https://huggingface.co/MiniMaxAI/MiniMax-H3);[GitHub README](https://github.com/MiniMax-AI/MiniMax-H3)
- 两个开放检查点:**H3-Base-FL2VA**(文生视频 + 首帧和/或末帧条件)与 **H3-Base-Ref2VA**(最多 9 图、3 视频、3 音频参考)。仓库里同时有原始 `FL2VA/`、`Ref2VA/` 目录和 diffusers 格式。
- **未开放**:H3-Context-IR(仅 API)、H3-Regenerate-2K(模型卡称就绪后发布)。
- H3-Omni-Transformer 为 **33B 参数**的稠密单流 Transformer,其中约 13B 在 AdaLN 分支,推理时可预计算而不加载;文本编码器用 Qwen3-VL-32B 全部权重(取第 50 层隐状态)。
- 输出:4–15 秒、**24 FPS**、默认短边 768 px、比例 21:9 / 16:9 / 4:3 / 1:1 / 3:4 / 9:16、32 kHz 立体声。
- 官方推理方式:SGLang(示例用 `--num-gpus 4`)、vLLM、diffusers(`ModularPipeline.from_pretrained("MiniMaxAI/MiniMax-H3")`)、ComfyUI 模板。模型卡**没有写显存要求**。
- 首发只含全注意力推理;稀疏注意力的训练与推理实现"后续发布"。模型卡说完整权重是为支持包括微调在内的后续开发而放出,但**没有官方训练代码**。

**显存与体积(均来自第三方工具文档)〔实抓〕**
- 原始 bf16:视频模型 66.3 GB、文本编码器 66.7 GB、VAE 11.1 GB,合计约 144 GB — [Unsloth 文档](https://unsloth.ai/docs/models/minimax-h3)
- Unsloth "Fast FP8" 运行配置:INT8 视频模型 20.3 GB + INT8 文本编码器 27.1 GB,约 50 GB,运行时占用 54 GB;RTX PRO 6000(96 GB)上 864×480、5.2 秒、20 步约 30 秒一条 — [Unsloth 文档](https://unsloth.ai/docs/models/minimax-h3)
- ComfyUI 官方重打包(`Comfy-Org/MiniMax-H3`)的 Transformer 体积:`pruned_w6a8` 16 GB、`pruned_int8_convrot` 21 GB(模板默认)、`pruned_fp8_scaled` 21 GB、`pruned_bf16` 40 GB;文档提示 INT8 注意力量化可能导致片尾形变或**画面文字乱码** — [ComfyUI MiniMax H3 教程](https://docs.comfy.org/tutorials/video/minimax/minimax-h3)
- musubi-tuner 文档:剪枝后 bf16 约 66 → 40 GB、INT8 约 34 → 21 GB;文本编码器 ConvRot INT8 约 48 → 25 GB、NVFP4+AWQ 约 15 GB — [musubi-tuner H3 文档](https://github.com/kohya-ss/musubi-tuner/blob/main/docs/minimax_h3.md)
- **RTX 4090 的说法有一手佐证**:ReFrameVideo-LoRA 模型卡写,用 `minimax_h3_ref2va_int8_convrot.safetensors` + Pika H3 Flex 加速 LoRA、6 步、768p(如 1344×768),约 5 秒片段在 RTX 4090 上 4–5 分钟 — [ReFrameVideo-LoRA 模型卡](https://huggingface.co/VoidEclipseAI/ReFrameVideo-LoRA)
- 15 GB 的 Colab T4 用 GGUF `UD-Q2_K_XL`:864×480、124 帧、20 步约 34 分钟一条 — [Unsloth 文档](https://unsloth.ai/docs/models/minimax-h3)

**许可证关键条款〔实抓,读了 LICENSE 全文〕** — [MiniMax H3 Community License Agreement](https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/main/LICENSE)
- **地域**:"Applicable Territory"为全球除去"Excluded Territories",后者是欧盟、英国、韩国、美国。在排除地域内使用、复制、分发 H3 作品**或其输出**都不在授权内;排除地域的人可联系 MiniMax 另申请。
- **授予**:非独占、不可转让、免版税,可使用、复制、分发、修改并创建衍生作品(含 Model Derivatives)。
- **衍生模型**:对 H3 的任何修改、基于 H3 的作品、以及通过蒸馏或用 H3 输出合成数据训练出的行为相似模型,都算 Model Derivatives;输出本身不算。被许可方**拥有**自己做的衍生模型(受 MiniMax 对原作品权利的约束)。
- **再分发条件**:随附本协议副本;修改过的文件要有显著的修改声明;非托管服务形式的分发须附 `NOTICE` 文件(原文:"MiniMax H3 is licensed under the MiniMax H3 Community License Agreement, Copyright © 2026 MiniMax. All Rights Reserved.");不得对衍生模型附加不同条款。"Powered by MiniMax H3"标识、AI 生成标识、发技术博客是"鼓励"项。
- **商用**:允许。商业产品或服务年收入超过 **2000 万美元**须事先书面授权(api@minimax.io);使用 H3 的商业产品须在界面上显著展示"MiniMax H3"。
- **使用限制**:不得用 H3 作品或其输出去改进任何其他 AI 模型(H3 及其衍生模型除外);对外提供可生成输出的产品或服务,须有合理的技术与组织防护、举报机制并处置违规。
- **可接受使用政策**(附件 A)20 条,含:不得在公开环境发布机器生成内容而不明示、不得军事用途、不得规避安全措施等。
- 输出归属:MiniMax 不主张对输出的权利。适用法律与管辖:香港。许可方主体:Nanonoble Pte. Ltd.。编码器 Qwen3-VL-32B 为 Apache 2.0。
- 第三方转述存在出入:一篇报道标题只提"美国和欧盟被排除";Hugging Face 讨论区有帖子标题把范围问成"仅限 EU、UK、韩国、美国" 〔摘要〕 — [NYU Shanghai RITS](https://rits.shanghai.nyu.edu/ai/minimax-ships-h3-weights-with-the-us-and-eu-excluded/);[HF discussion #43](https://huggingface.co/MiniMaxAI/MiniMax-H3/discussions/43)。以 LICENSE 原文为准:这四个地区是**被排除**的。

**API 模型与开放权重是否相同**
- 官方 README 把完整系统拆成三块:H3-Context-IR、H3-Base、H3-Regenerate-2K;并给出"本地部署的 H3-Base + 官方 Context-IR 与 Regenerate-2K 接口"的组合流程,称可复现 MiniMax API 直接生成的 2K 质量 〔实抓〕 — [GitHub README](https://github.com/MiniMax-AI/MiniMax-H3)
- 公开检查点是引导蒸馏(CFG-distilled)的整流流模型,推理不使用 guidance 〔实抓,第三方训练器文档〕 — [musubi-tuner H3 文档](https://github.com/kohya-ss/musubi-tuner/blob/main/docs/minimax_h3.md);[Unsloth 文档](https://unsloth.ai/docs/models/minimax-h3)
- fal 自述 H3 Max 是"MiniMax H3 的后训练变体",并与自家推理栈联合优化 〔实抓〕 — [fal H3 Max i2v](https://fal.ai/models/minimax/h3-max/image-to-video/llms.txt)

### Inferences
- 既有笔记里"ReFrameVideo README 称 H3 有开放权重、可在 4090 上跑、可训 LoRA"三点**全部属实**;但"4090 能跑"靠的是剪枝 + INT8 量化 + 加速 LoRA(6 步),不是原始权重。
- 团队在中国大陆,处于许可地域内;训练并发布"界面动效 LoRA"是协议明确允许的(属于 Model Derivative),发布时需附协议副本与 NOTICE 文件,并沿用同一协议。若成果要给欧盟、英国、韩国、美国的用户使用或在这些地区展示输出,**不在授权范围内**——参加国际比赛或对外开源演示时要注意。
- "输出不得用于改进其他 AI 模型"会影响研究设计:**不能拿 H3 生成的视频去训练或微调别的模型**(例如训一个自己的评分模型或蒸馏到 Wan);用于评测、统计、作为"视频 → 代码"管线的输入素材不属于"改进模型"。这是按条文字面的理解,不是法律意见。
- `MiniMax-H3` 的 768P 输出应当就是开放的 H3-Base(加托管侧的 Context-IR);Highspeed / Lite 没有出现在开放仓库的文件清单里,推断为未开放的托管变体。H3 Max 的权重是否公开,未见到。因此"在 API 上验证、在本地训练"两边用的模型**只在 `MiniMax-H3` 768P 这一档大致对齐**。
- 界面动效要保住小字和细线:ComfyUI 文档点名 INT8 注意力量化会让画面文字乱码,本地评测界面类内容时应优先 bf16 / fp8 构建,或直接走托管推理。

### Gaps
- 官方未给出任何显存或硬件要求;上面的数字都来自第三方工具。
- ModelScope 页面正文(是否官方上传、文件清单是否与 HF 一致)未读到,只读了 API 元数据(创建者字段为 `kelseye`)。
- Highspeed / Lite / Max 相对 Base 的具体差异(步数蒸馏、剪枝、还是另一套权重)没有官方说明。
- 许可证对"学术研究用途"没有单独条款;高校科研是否算"商业产品",条文未区分。

---

## Q4. 在 H3 上训练 LoRA:哪些训练器、数据与超参建议、24 GB 单卡可行性、云上价格、托管训练与 API 推理

### Takeaway
最省事、且**训练后能直接通过 API 推理**的路线是 fal:四个托管训练器(含首末帧专用的 `minimax/h3/flf2v/trainer`),$0.01/步,默认 2000 步约 $20、约 1.5–2 小时;训出的 `.safetensors` 可在 `minimax/h3/image-to-video/lora` 端点带首末帧调用。本地训练已有 musubi-tuner、ai-toolkit、DiffSynth-Studio、diffusion-pipe、Unsloth 支持,但**单张 24 GB 卡没有任何来源给出可用的耗时数字**,公开的实测都在 48–96 GB 级显卡或 8 卡上。MiniMax 官方没有训练代码,也没有托管训练。

### Cited Findings

**官方**
- MiniMax 没有发布训练器;diffusers 集成只做推理 〔实抓,第三方 README 的陈述,与官方模型卡"训练代码后续发布"一致〕 — [IAmIronMan42/MiniMax-H3-FineTuning](https://github.com/IAmIronMan42/MiniMax-H3-FineTuning);[Hugging Face 模型卡](https://huggingface.co/MiniMaxAI/MiniMax-H3)
- 官方 V2 接口 schema 里没有任何 LoRA 参数 〔实抓〕 — [Create Video Generation Task](https://platform.minimax.io/docs/api-reference/video-generation-v2-create)

**本地训练器支持情况〔实抓 README / 文档〕**

| 训练器 | 状态 | 要点 | 来源 |
|---|---|---|---|
| kohya-ss/musubi-tuner | 实验性支持(LoRA 训练 + 音画联合生成) | 支持 full / pruned 的 bf16 与 ConvRot INT8;`--blocks_to_swap` 最多 48(共 50 块);任务含 t2va、FL2VA、Ref2VA;有"teacher matching"可用 `first,last` 作教师条件;示例命令 `--network_dim 16 --network_alpha 16 --learning_rate 1e-4 --blocks_to_swap 48 --gradient_checkpointing` | [musubi-tuner README](https://github.com/kohya-ss/musubi-tuner);[H3 文档](https://github.com/kohya-ss/musubi-tuner/blob/main/docs/minimax_h3.md) |
| ostris/ai-toolkit | 模型列表含 MiniMax-H3 与 "MiniMax-H3 Ref2V" | README 未给 H3 的显存数字 | [ai-toolkit](https://github.com/ostris/ai-toolkit) |
| modelscope/DiffSynth-Studio | 支持全量与 LoRA 训练(FL2VA,含 NF4 剪枝版的 LoRA 训练脚本) | 2026-09-08 发布 MiniMax-H3 Training Adapter(去 CFG 蒸馏的训练适配器,FL2VA 与 Ref2VA 两版),并用它训了两个示例 LoRA(角色身份;线稿首帧控制) | [DiffSynth-Studio](https://github.com/modelscope/DiffSynth-Studio) |
| tdrussell/diffusion-pipe | 支持,但"Only T2I and T2VA training" | 另加了"CFG-augmented training",建议与训练适配器二选一 | [diffusion-pipe](https://github.com/tdrussell/diffusion-pipe) |
| Unsloth | 支持本地 LoRA 训练 | 见下方实测 | [Unsloth 微调文档](https://unsloth.ai/docs/models/minimax-h3/fine-tune-minimax-h3) |
| IAmIronMan42/MiniMax-H3-FineTuning | 社区最小训练路径(基于 diffusers) | 在 8×A800 上对 2,000 条约 30 秒片段训过 LoRA;r=16,约 1070 万可训参数 | [GitHub](https://github.com/IAmIronMan42/MiniMax-H3-FineTuning) |
| shootthesound/Fizgig、AcademiaSD LoRAlab 等 GUI | GitHub 简介称支持 MiniMax H3 | 未读 README | [GitHub 搜索](https://api.github.com/search/repositories?q=MiniMax-H3+lora) |

- **必须知道的坑**:公开检查点是 CFG 蒸馏的,直接用普通流匹配损失训 LoRA 会把模型拉出"引导空间"——视频训练逐渐发灰并丢失提示词遵循。musubi-tuner 因此不提供"普通流匹配"配方,而是三选一:训练适配器(最省)、guidance loss(每步约 1.5 倍成本,可用于 INT8 基座)、teacher matching 〔实抓〕 — [musubi-tuner H3 文档](https://github.com/kohya-ss/musubi-tuner/blob/main/docs/minimax_h3.md)
- 各训练器 issue 区仍有大量未关闭的 H3 问题(仅读标题):musubi-tuner "training hangs on first step (Windows, RTX 5090…)"、ai-toolkit "LoRA training producing zero gradients (fp16 adaLN overflow)"、DiffSynth "oom on minimax h3"、"FL2VA train error" 等 〔实抓标题,未读正文〕 — [GitHub issue 搜索](https://api.github.com/search/issues?q=%22MiniMax-H3%22+repo:kohya-ss/musubi-tuner+repo:ostris/ai-toolkit+repo:tdrussell/diffusion-pipe+repo:modelscope/DiffSynth-Studio)

**显存与耗时实测(都不是 24 GB 卡)〔实抓〕**
- Unsloth:12 条 1 秒片段、400 步、rank 16、学习率 1e-4、短边 768、基座自动 4-bit nf4;RTX PRO 6000(96 GB)上**总计 36 分钟**(加载与编码 9 分钟 + 训练 27 分钟,约 4 秒/步),**峰值显存 49.7 GB,建议 80 GB 以上**;只训每条片段的前 22 帧(0.92 秒);无声片段会被拒绝;训出的 LoRA 只能挂在原始 bf16 模型上(约 144 GB 下载,加载占约 68 GB 显存)— [Unsloth 微调文档](https://unsloth.ai/docs/models/minimax-h3/fine-tune-minimax-h3);[Unsloth 文档](https://unsloth.ai/docs/models/minimax-h3)
- 社区训练器:8×A800-80GB、全注意力 + LoRA + ZeRO-3 时每样本上限约 7 万 token(448×768、27 秒约 6.5 万 token,占 76 GB);30 秒序列约 7.5–8 分钟/步 — [IAmIronMan42/MiniMax-H3-FineTuning](https://github.com/IAmIronMan42/MiniMax-H3-FineTuning)
- 模型约束:帧数满足 `num_frames % 17 == 5`,宽高被 32 整除,24 fps,32 kHz 立体声 — 同上

**fal 托管训练〔实抓〕**
- 四个训练器:`minimax/h3/t2v/trainer`、`minimax/h3/i2v/trainer`、`minimax/h3/flf2v/trainer`、`minimax/h3/ref2va/trainer` — [fal LoRA 训练指南](https://fal.ai/learn/devs/how-to-train-a-lora-for-minimax-h3)
- 价格:**$0.01/训练步**(最少 100 步),仅成功时计费;`num_gpus: 8` 时每步 $0.08;`gradient_accumulation_steps` 按倍数加价;自定义尺寸超过 960×960 按多出的像素加价 — [fal i2v trainer](https://fal.ai/models/minimax/h3/i2v/trainer/llms.txt);[fal flf2v trainer](https://fal.ai/models/minimax/h3/flf2v/trainer/llms.txt)
- 主要输入:`training_data_url`(视频 zip,至少约 10 条,可带同名 `.txt` 字幕)、`rank`(8/16/32/64/128,默认 32)、`number_of_steps`(默认 2000,最大 15000)、`learning_rate`(默认 2e-4)、`number_of_frames`(22–124,须满足 `% 17 == 5`,默认 73)、`frame_rate`(默认 24)、`resolution`(low / medium / high)、`aspect_ratio`、`custom_width` / `custom_height`(被 32 整除,面积不超过 768×1376)、`trigger_phrase`、`audio_loss_weight`(0–10)、`train_on_images`、`debug_dataset`、`strict_dataset` 等;输出 `lora_file`(.safetensors)— [fal i2v trainer](https://fal.ai/models/minimax/h3/i2v/trainer/llms.txt)
- flf2v 训练器多出 `last_frame_conditioning_p` 与 `first_last_frame_conditioning_p`(同时以首末帧为条件的概率,默认 0.4),其余概率训练无条件的文生 — [fal flf2v trainer](https://fal.ai/models/minimax/h3/flf2v/trainer/llms.txt)
- fal 的经验值(来自其"真人写实"LoRA 的 16 次训练):10–200 条短片,最好 50–200 条;每条 3–15 秒;**精确 24.000 fps**;首尾帧干净;保留音轨;分辨率归到少数几个桶(其用 1280×704、1280×544、960×704);rank 16 胜过 32 和 64;步数随数据量走(53 条用 1,500 步最好,176 条需要 3,000 步以上;最终胜出的是 rank 16、5,000 步、学习率 1e-4);`high` 训练分辨率对 768P 推理没有稳定收益 — [fal LoRA 训练指南](https://fal.ai/learn/devs/how-to-train-a-lora-for-minimax-h3)
- 耗时:t2v 2,000 步约 1.5 小时、3,000 步约 2 小时、5,000 步约 2.5 小时;i2v 2,500 步约 2 小时(含排队波动)— 同上

**训完后能否通过 API 用**
- 可以。fal 的 LoRA 推理端点:`minimax/h3/text-to-video/lora`、`minimax/h3/image-to-video/lora`、`minimax/h3/reference-to-video/lora`;`loras` 为 `[{ "path": "<safetensors 的 URL>", "scale": 1.0 }]`,`path` 可以是 Hugging Face 的 resolve 链接 〔实抓〕 — [fal H3 i2v LoRA](https://fal.ai/models/minimax/h3/image-to-video/lora/llms.txt);[fal H3 ref2v LoRA](https://fal.ai/models/minimax/h3/reference-to-video/lora/llms.txt)
- `minimax/h3/image-to-video/lora` 同时接受 `image_url`(首帧)与 `end_image_url`(末帧)、`seed`、`aspect_ratio`、`prompt_expansion_mode`;`duration` 为整数 5–15;价格 480p $0.0625/秒、768p $0.075/秒、2K $0.1625/秒、4K $0.20/秒 〔实抓〕 — [fal H3 i2v LoRA](https://fal.ai/models/minimax/h3/image-to-video/lora/llms.txt)
- fal 建议训练完成后立刻下载并自行存档 `.safetensors`,不要依赖临时 CDN 链接 〔实抓〕 — [fal LoRA 训练指南](https://fal.ai/learn/devs/how-to-train-a-lora-for-minimax-h3)
- 自托管备选:fal Serverless 可部署自有权重,H100(80 GB)标价 $4.50/小时、低至 $2.49/小时 〔实抓〕 — [fal H3 i2v](https://fal.ai/models/minimax/h3/image-to-video/llms.txt)

**其他平台**
- Replicate 搜索页出现 `minimax/h3`、`minimax/h3-highspeed`、`minimax/h3-lite` 三个模型地址;没有看到训练器 〔实抓搜索页,未读各模型页〕 — [Replicate 搜索](https://replicate.com/search?query=minimax%20h3)
- RunningHub 提供 H3 工作流的在线运行与 API,并在 Hugging Face 发布了 INT8 ConvRot 版本;有社区帖称 12 GB 显存可挂 H3 LoRA 出图 〔摘要〕 — [RunningHubAI/MiniMax-H3-INT8-CONVROT](https://huggingface.co/RunningHubAI/MiniMax-H3-INT8-CONVROT);[RunningHub 帖子](https://www.runninghub.ai/post/2102283144824184833/)
- LiblibAI、吐司、阿里云、火山引擎是否提供 H3 LoRA 在线训练:搜索没有返回任何相关结果 〔摘要;搜索工具为美区索引〕

### Inferences
- **成本估算(按 fal 标价换算)**:一次 2,000 步 ≈ $20,3,000 步 ≈ $30,5,000 步 ≈ $50;做 3–5 组超参对比约 $100–200。若用 1344×768(面积 1,032,192,超过 960×960 的 921,600 约 12%)会按像素加价约一成;用 1280×704 则不加价。
- **推理成本**:带 LoRA 的 768p 首末帧 5 秒 ≈ $0.375 一条;100 条评测 ≈ $37.5。注意该端点最短 5 秒。
- **单张 24 GB 卡训练**:musubi-tuner 的 `--blocks_to_swap 48` + 剪枝 INT8 基座(约 21 GB)在机制上是为低显存设计的,但文档没有给出 24 GB 下的速度;参照 Unsloth 在 96 GB 卡上 4-bit 基座仍峰值 49.7 GB、建议 80 GB 以上,24 GB 卡即使能跑也会因大量换入换出而很慢。**对学生团队,fal 托管训练在时间与金钱上都优于自购或租 24 GB 卡**;若必须本地,租 80 GB 级显卡(A100 / H100)更现实。
- 用 flf2v 训练器训练、再在 `image-to-video/lora` 端点用首末帧推理,条件形式是对齐的,最贴合"首末帧 → 中间运动"的实验设定。
- **数据集建议(结合 H3 约束的推断)**:界面动效片段应统一为精确 24 fps、帧数取 22 / 39 / 56 / 73(0.92–3.04 秒),正好覆盖常见过渡时长;分辨率取 1280×704 或 1344×768;音轨是麻烦点——fal 默认对缺失音轨做静音回退,而 fal 指南警告"静音会教会模型静音"。界面动效本来就无声,可接受,并可把 `audio_loss_weight` 设为 0(该参数范围 0–10);效果未经验证。
- Animation2Code 的 1,069 对动画渲染成片段后,数量远超 fal 建议的 50–200 条区间;按"步数随数据量走"的经验需要 5,000 步以上。先用 100–200 条精选子集做一次便宜的验证更稳妥。
- 由于基座是 CFG 蒸馏的,本地训练务必使用训练适配器或 guidance loss;fal 训练器内部如何处理这一点,页面没有说明。

### Gaps
- **没有找到单张 24 GB 显卡训练 H3 LoRA 的耗时、步速或成功案例**;相关 issue 只读了标题。
- fal `ref2va` 与 `t2v` 训练器的文档未单独读(从 i2v / flf2v 页面推断价格相同)。`minimax/h3/text-to-video/lora` 页面未读。
- 国内平台(LiblibAI、吐司、魔搭 AIGC 专区、阿里云百炼、火山方舟)是否有 H3 LoRA 在线训练或带 LoRA 的推理 API:未能确认,需人工在国内站点复查。
- fal 托管的 LoRA 推理端点跑的是 H3 基座,不是 H3 Max;H3 Max 端点不接受 `loras`(Q6)。
- 用 fal(美国公司)训练和托管推理与许可证地域条款的关系,未见说明。

---

## Q5. 可作先例的现有 H3 LoRA;ReFrameVideo-LoRA 是怎么训的

### Takeaway
H3 的 LoRA 生态很大(Hugging Face 上按下载量前 100 的 H3 相关 LoRA 全是加速、写实、角色、打斗、运镜、风格类),但**没有找到任何针对 UI、动态图形、Logo 动画或文字动画的 LoRA**——团队设想的"界面动效 LoRA"目前无先例。最接近的方法论先例是 alvdansen 的"关键帧动画"适配器(首末帧条件、手绘节奏)。ReFrameVideo-LoRA 的模型卡**没有披露**数据量、步数或硬件。

### Cited Findings
- **ReFrameVideo-LoRA**:基座为 MiniMax H3 **Ref2VA**(推荐 `minimax_h3_ref2va_int8_convrot.safetensors`);文件 `ReFrameVideo-H3-LoRA-v1.safetensors`;只说用实拍素材训练、非 AI 生成内容;**未给出数据集规模、步数、rank、硬件、训练器**;推荐与 Pika H3 Flex 加速 LoRA 各 1.0、6 步、768p;许可沿用 MiniMax H3 Community License 〔实抓〕 — [ReFrameVideo-LoRA 模型卡](https://huggingface.co/VoidEclipseAI/ReFrameVideo-LoRA)
- **alvdansen/h3-keyframe-animation**:三个适配器(hero 单参考、tween 双参考、sequence 双参考),教 H3 按手绘动画师的节奏运动;每个 **rank 64 / alpha 64、约 1.88 GB、训练 12,000 步**;在 diffusers 模块树上训练,需加载转换后的文件;**不要用在 Turbo 等步数蒸馏版本上**(会丢线条)〔实抓〕 — [alvdansen/h3-keyframe-animation](https://huggingface.co/alvdansen/h3-keyframe-animation)
- **fal/MiniMax-H3-Realism-People-LoRA**:fal 自家的写实人物 LoRA(Hugging Face 下载 140,340);训练过程即 Q4 所引指南(两版数据集 53 / 176 条、16 次训练、1,300 多条测试生成)〔实抓〕 — [fal LoRA 训练指南](https://fal.ai/learn/devs/how-to-train-a-lora-for-minimax-h3);[Hugging Face 模型列表 API](https://huggingface.co/api/models?search=H3&filter=lora&sort=downloads&limit=100)
- **DiffSynth 的两个示例 LoRA**:MiniMax-H3-Songyu-LoRA(角色身份,FL2VA)与 MiniMax-H3-Ref2VA-FirstFrame-Lineart(线稿首帧控制,Ref2VA)〔实抓 README 描述,未读模型页〕 — [DiffSynth-Studio](https://github.com/modelscope/DiffSynth-Studio)
- 风格类先例(仅见列表名与下载量,未读模型卡):`lovis93/studio-1939-old-animation-lora-minimax-h3`、`KennethFal/16bit-pixel-lora-minimax-h3`、`KennethFal/vh5tape-vhs-lora-minimax-h3`、`prithivMLmods/MiniMax-H3-I2V-Anime-Motion-LoRA`、`Jojocodex/minimax-h3-Camera-Motion-lora`、`pablodawson/MiniMax-H3-360-Orbit-LoRA`、`MATLOWAI/MiniMax-H3-ORB360-CardSpin` 〔实抓列表〕 — [Hugging Face 模型列表 API](https://huggingface.co/api/models?search=H3&filter=lora&sort=downloads&limit=100)
- 加速类(与界面动效无关,但影响推理成本):`lightx2v/Minimax-h3-Turbo`(下载 1,859,344)、`Pika-Labs/Pika-H3-Flex-Turbo-LoRA`、`alibaba-pai/MiniMax-H3-Acc-LoRAs`(8 步)〔实抓列表 / 摘要〕 — [Hugging Face 模型列表 API](https://huggingface.co/api/models?search=H3&filter=lora&sort=downloads&limit=100)
- **检索为空**:在 Hugging Face 用 "H3 motion graphics"、"H3 logo"、"H3 text animation"、"H3 flat animation"、"H3 kinetic"、"H3 interface"、"H3 morph"、"H3 transition"、"H3 screen" 搜索均无结果;"H3 UI" 只返回无关模型 〔实抓〕 — [Hugging Face 模型搜索 API](https://huggingface.co/api/models?search=H3+motion+graphics)
- Civitai 上 "MiniMax H3" 的前 40 个 LoRA 为加速、电影感、视角、舞蹈、动漫风格、角色等,没有 UI / 动态图形 / Logo / 文字类 〔实抓〕 — [Civitai API](https://civitai.com/api/v1/models?query=MiniMax%20H3&types=LORA&limit=40)
- **基座本身已把界面动效列为卖点**:官方 Cookbook 的能力表写到"UI/UX motion",并有"Game UI, web UI, product interfaces, interaction demos, feature reveals, motion prototypes"一节,示例提示词是产品落地页的 UI/UX 动效演示(纵向滚动、悬停放大与反色)〔实抓〕 — [H3 Feature Highlights](https://platform.minimax.io/docs/guides/video-prompt)
- 第三方教程用基座提示词 + 参考图做 Logo 动效与动态排版,不靠 LoRA 〔摘要〕 — [WeShop 教程](https://www.weshop.ai/solutions/models/create-ai-brand-motion-graphics-with-logo-references);[Scenario 博客](https://www.scenario.com/blog/minimax-h3-multimodal-video-generation-scenario)

### Inferences
- "界面动效 LoRA"在公开生态中是空白,这既是机会,也意味着没有可直接复用的数据配方;最接近的参照是 alvdansen 的首末帧 / 双参考"条件契约"设计与 fal 的写实 LoRA 流程。
- alvdansen 用了 12,000 步、rank 64,远高于 fal 风格 LoRA 的 1,500–5,000 步、rank 16——"教会一种新的运动映射"比"推一种风格"贵得多。界面动效 LoRA 更像前者(要学缓动、分层位移、保持文字不变形),预算应按 5,000–12,000 步、$50–120 一次来留。
- 官方既然把 UI/UX 动效当作基座能力宣传,团队原定顺序("先测现成模型的可用率,再决定是否训练")更有必要:基座可能已经够用,LoRA 的价值要靠对照实验证明(fal 建议同 seed、`scale` 0 对 1 的成对比较)。
- alvdansen 的警告对团队同样适用:想保住细线和文字,就别叠加步数蒸馏的 Turbo LoRA。

### Gaps
- ReFrameVideo-LoRA 的训练细节无法从模型卡获得;其 GitHub 仓库源码未读。
- 风格类先例只看了列表,未逐个读模型卡的训练细节。
- LiblibAI、吐司、魔搭 AIGC 专区上的 H3 LoRA 列表未检索(需国内站点人工复查,可能存在中文作者的动态图形类 LoRA)。
- alvdansen 适配器的数据集规模、硬件未在已读片段中出现。

---

## Q6. fal 托管的 H3 端点:端点名、输入、价格

### Takeaway
fal 上有三族端点:**`minimax/h3/*`**(官方基座,可到 2K/4K,另有带 `/lora` 的版本)、**`minimax/h3-max/*`**(fal 后训练变体,最短 0.92 秒,唯一支持**中间关键帧 + 时刻**)、**`minimax/h3-max-turbo/*`**(更便宜)。中间关键帧只有一张,且只在 `minimax/h3-max/reference-to-video` 上;**带 LoRA 的端点不支持中间关键帧,H3 Max 端点不支持 LoRA**。

### Cited Findings

**端点清单〔实抓 fal 搜索页与各 llms.txt〕** — [fal 模型搜索](https://fal.ai/models?q=minimax%20h3)
- 基座:`minimax/h3/text-to-video`、`minimax/h3/image-to-video`、`minimax/h3/reference-to-video`
- 基座 + LoRA:`minimax/h3/text-to-video/lora`、`minimax/h3/image-to-video/lora`、`minimax/h3/reference-to-video/lora`
- H3 Max:`minimax/h3-max/text-to-video`、`minimax/h3-max/image-to-video`、`minimax/h3-max/reference-to-video`、`minimax/h3-max/extend-video`、`minimax/h3-max/director`、`minimax/h3-max/reference-director`、`minimax/h3-max/recast`、`minimax/h3-max/relight`、`minimax/h3-max/lip-sync/image-to-video`
- H3 Max Turbo:`minimax/h3-max-turbo/text-to-video`、`minimax/h3-max-turbo/image-to-video`
- 训练器:`minimax/h3/t2v/trainer`、`minimax/h3/i2v/trainer`、`minimax/h3/flf2v/trainer`、`minimax/h3/ref2va/trainer` — [fal LoRA 训练指南](https://fal.ai/learn/devs/how-to-train-a-lora-for-minimax-h3)
- 调用地址形如 `https://fal.run/<endpoint id>`;鉴权头 `Authorization: Key $FAL_KEY` — [fal H3 i2v](https://fal.ai/models/minimax/h3/image-to-video/llms.txt)

**对比表〔实抓〕**

| 端点 | 首帧 / 末帧 | 中间关键帧 | LoRA | seed | 时长 | 分辨率 | 价格(每输出秒) |
|---|---|---|---|---|---|---|---|
| `minimax/h3/image-to-video` | `image_url` / `end_image_url` | 无 | 无 | 有 | 整数 5–15 | 480P / 768P 原生;2K / 4K 由 768P 放大(默认 2K) | $0.05 / $0.06 / $0.13 / $0.16 |
| `minimax/h3/image-to-video/lora` | `image_url` / `end_image_url`(可只给末帧) | 无 | `loras: [{path, scale}]`(必填) | 有 | 整数 5–15 | 同上 | $0.0625 / $0.075 / $0.1625 / $0.20 |
| `minimax/h3/reference-to-video/lora` | 无(用 `reference_image_urls` / `reference_video_urls` / `reference_audio_urls`) | 无 | 同上(必填) | 有 | 整数 5–15 | 同上 | 同上 |
| `minimax/h3-max/image-to-video` | `image_url` / `end_image_url` | 无 | 无 | 有 | 浮点 0.92–15(输出可能多约 0.7 秒) | 480P / 768P 原生;1080P 为潜空间精修 | 标准价 $0.05 / $0.08 / $0.16(07 号笔记已核) |
| `minimax/h3-max/reference-to-video` | `image_url` / `end_image_url` | `middle_image_url` + `middle_frame_time`(秒,按 24 fps 取整,须严格落在片段内部;要求同时有首末帧且为原生 480P / 768P) | 无 | 有 | 浮点 0.92–15 | 480P / 768P / 1080P | $0.05 / $0.08 / $0.16;含 4,096 参考 token,超出 $0.02 / 千 token |
| `minimax/h3-max-turbo/image-to-video` | `image_url` / `end_image_url` | 无 | 无 | 有 | 浮点 0.92–15 | 480P / 768P / 1080P | 页面只读到截至 11-15 的促销价(768p $0.028);MiniMax 官方价目表列 Max-Turbo 768P $0.04、480P $0.025 |

- 来源:[fal H3 i2v](https://fal.ai/models/minimax/h3/image-to-video/llms.txt);[fal H3 i2v LoRA](https://fal.ai/models/minimax/h3/image-to-video/lora/llms.txt);[fal H3 ref2v LoRA](https://fal.ai/models/minimax/h3/reference-to-video/lora/llms.txt);[fal H3 Max i2v](https://fal.ai/models/minimax/h3-max/image-to-video/llms.txt);[fal H3 Max ref2v](https://fal.ai/models/minimax/h3-max/reference-to-video/llms.txt);[fal H3 Max Turbo i2v](https://fal.ai/models/minimax/h3-max-turbo/image-to-video/llms.txt);[MiniMax 国际站定价](https://platform.minimax.io/docs/pricing/overview)
- 共有字段:`prompt`(必填)、`prompt_expansion_mode`(基座端点:`disabled` / `fast` / `balanced` / `quality`;Max 端点:`disabled` / `balanced` / `quality`,且标为必填,默认 `balanced`)、`aspect_ratio`(`adaptive` 跟随输入图;固定比例会**居中裁切关键帧**)、`enable_safety_checker`、`sync_mode`、`target_audio_url` — 同上
- 输出:`video`(File)、`seed`、`expanded_prompt`(扩写被关闭、未改动或由 MiniMax 托管 API 内部完成时为 null)、Max 端点另有 `timings`、`reference_tokens` — [fal H3 Max ref2v](https://fal.ai/models/minimax/h3-max/reference-to-video/llms.txt)
- H3 Max ref2v 的首、中、末帧图片也消耗参考 token:每张为输出画布的(宽 ÷ 32)×(高 ÷ 32),16:9 的 768p 约 1,008;示例:5 秒 768p、不超过四张方形参考图为 $0.40 — 同上
- LoRA 端点的请求示例(官方文档原样)〔实抓〕 — [fal H3 i2v LoRA](https://fal.ai/models/minimax/h3/image-to-video/lora/llms.txt)

```json
{
  "prompt": "The camera slowly pulls back from the scene, revealing the full landscape as clouds drift overhead and light shifts across the terrain.",
  "duration": 5,
  "resolution": "2K",
  "enable_safety_checker": true,
  "prompt_expansion_mode": "disabled",
  "image_url": "https://storage.googleapis.com/falserverless/example_inputs/hailuo23/pro_i2v_in.jpg",
  "aspect_ratio": "adaptive",
  "loras": [
    { "path": "https://huggingface.co/owner/repo/resolve/main/lora.safetensors", "scale": 1 }
  ]
}
```

### Inferences
- **更正既有笔记**:07 号笔记说"fal 托管 H3 Max,支持首末帧加中间关键帧"——准确说法是**只支持一张中间关键帧**(`middle_image_url`),且仅限 `minimax/h3-max/reference-to-video`;不是任意多个带时间戳的关键帧。
- 按实验目的选端点:
  - 测"现成模型的可用率"且想要短片段与可复现:`minimax/h3-max/image-to-video`(0.92 秒起、有 seed;1 秒 768p ≈ $0.08)。
  - 需要中间状态锚定(如先展开再回弹):`minimax/h3-max/reference-to-video` 的三关键帧;16:9 768p 三张关键帧约 3,024 token,在 4,096 免费额度内。
  - 验证自训 LoRA:`minimax/h3/image-to-video/lora`(最短 5 秒、整数秒;同 seed 下 `scale` 0 与 1 对比)。
  - 与官方 API 对照:`minimax/h3/image-to-video`(同为基座,但多了 seed)。
- H3 Max 是 fal 的后训练变体,不等同于开放基座;在 H3 Max 上测得的可用率不能直接当作"基座 + 自训 LoRA"的基线,基线应在 `minimax/h3/*` 端点上重测。
- 所有 fal 端点都建议显式传 `prompt_expansion_mode: "disabled"`(或至少记录 `expanded_prompt`),否则每次请求的实际提示词不同,破坏可复现性。
- 从中国大陆直连 fal 不稳定(本次与上次调研都要经阅读代理才能读页面),客户端需要考虑代理或在境外中转;官方中国站 `api.minimax.cn` 没有这个问题,但少了 seed、短时长与 LoRA。

### Gaps
- `minimax/h3-max/*` 与 `minimax/h3-max-turbo/*` 在 2026-11-16 之后的现行价格:Max 取自 07 号笔记已核的标准价;Max-Turbo 的现行 fal 价未在页面上读全(只见促销段落)。
- `minimax/h3/text-to-video/lora`、`minimax/h3/reference-to-video`(非 LoRA 版)、director / recast / relight / extend-video 端点的输入未读。
- fal 各端点的限流、排队时延、实际生成耗时没有公开数字。
- `minimax/h3/image-to-video/lora` 是否允许同时挂多个 LoRA(例如自训 LoRA + 加速 LoRA)、数量上限,页面片段未写明(`loras` 为数组,推测可以)。
