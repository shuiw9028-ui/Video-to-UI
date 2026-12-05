# 理解需求，写出提示词

用户说的是感觉（“要有冲击力”“丝滑一点”“像墨水化开”），视频模型要的是画面（什么东西、变成什么质感、怎么动、最后成什么样）。这份文档讲怎么把前者变成后者。

写提示词之前先做完“理解”这一步。理解不到位，提示词写得再规范也是错的。

## 一、把用户的话拆成七项

读完用户的描述和页面，逐项填出来。填不出的不要跳过，按下面的办法处理。

| 项 | 要回答的问题 | 用户没说时 |
|---|---|---|
| **两端** | 从页面的哪个样子开始，到哪个样子结束 | 必须问清，或从页面和上下文确定。这一项错了全错 |
| **主体** | 画面里的什么在变：整页、某个区域、某一个元素 | 按触发它的东西推断：点了某一行，主体就是那一行 |
| **风格** | 特效用什么画法：扁平矢量、线稿、像素、手绘、剪纸、毛玻璃……见 [styles.md](styles.md) | **必须定下来一种。** 不写的话模型一律画成写实的，叠在扁平界面上格格不入。按页面的设计语言从风格库里选；有两三种都合适时值得问用户。**写实不在可选之列**：它做不成代码，只能以画面帧交付。用户要写实时说明原因，推荐库里最接近的一种 |
| **质感** | 它变成什么材质：粒子、液体、玻璃、纸、烟、光、像素 | **这一项决定效果的样子，值得问。** 问的时候给两三个具体选项，不要问“想要什么风格” |
| **运动** | 怎么动：方向、受什么力（下坠、被吹散、卷入旋涡、弹开）、分几个阶段 | 按质感的物理常识补：液体往下流，烟往上飘，碎片下坠并翻转 |
| **光与色** | 发不发光，什么颜色 | 用页面自己的主色和强调色，不引入新颜色 |
| **不变的部分** | 哪些东西全程不能动：导航栏、侧边栏、没参与的内容 | 默认：特效没涉及的部分都不动 |

处理原则：

- **能从页面推断的就推断，并把推断说出来**（“没说颜色，我用了页面的绿色强调色”），不要为此提问。
- **只为会让结果大不相同的事提问**：两端、质感、整体是克制还是华丽。一次问完，每个问题给选项。
- **不要问时长和缓动。** 生成之后有视频可看，那时再调。

## 二、把感觉词翻成画面

用户常用的词本身进不了提示词，要翻成质感、动作和节奏。下表是起点，不是定论：拿不准时把你的翻译说给用户听。

| 用户说 | 翻成 |
|---|---|
| 酷炫、炸裂、有冲击力 | 快速爆开，碎片或粒子，短促的闪光，强对比；动作集中在前半段 |
| 高级、克制、有质感 | 慢，柔和的光，元素少，材质细腻（丝、雾、磨砂玻璃），没有闪烁 |
| 丝滑、流畅 | 连续的流体般的运动，一个阶段自然过渡到下一个，没有停顿和突变 |
| 科技感、未来感 | 细线网格，扫描线，像素块，数字故障，青色或页面强调色的光 |
| 灵动、可爱、有趣 | 有弹性，挤压和拉伸，回弹，圆润的形状 |
| 梦幻、空灵 | 发光的细小粒子，慢速漂浮，柔焦的光晕 |
| 国风、水墨 | 墨在水中晕开，飞白，留白，黑白灰加一点朱红 |
| 有力量、厚重 | 大块的形体，慢起快落，落定时有震动 |
| 魔法、被点亮、发光 | 细小的光点或光尘，一道沿边缘走的柔光，由暗到亮再淡去；光点飘落或升起后化成内容 |

同一个词在不同页面上要翻得不一样：深色的数据后台上的“酷炫”和儿童应用上的“酷炫”不是一回事。先看页面。

## 三、提示词的结构

英文，一段话。按固定的六段写，顺序不要变。第 1、2、6 段是固定句式，不计入长度；第 4、5 段合起来 50 到 110 个词，这是建议不是硬限制。写长了要删时，先删修饰和重复的比喻，最后才动这三样：用文字指认的元素、点名的颜色、不变的部分。

```text
[1 场景与镜头] Screen recording of a dark web app interface, static camera, no camera movement, no zoom.
[2 风格]       Everything is drawn in the same flat 2D style as the interface itself: clean vector shapes with
               crisp edges, solid colours from the page's own palette, thin lines and soft glows. It is
               motion-graphics animation, not live action: no photorealistic textures, no realistic smoke,
               fluid, glass or fabric, no 3D lighting, no depth of field.
[3 这是什么]   A stylised transition between two screens of the same app.
[4 过程]       The whole page content below the navigation bar breaks apart into hundreds of small glowing
               square tiles that lift off the surface, swirl across the screen like a flock of particles with
               soft green light trails, and then fall back into place, assembling the second screen: a large
               headline, a paragraph and three cards.
[5 不变的部分] The top navigation bar stays in place and unchanged the whole time.
[6 收尾约束]   The first half second and the last half second hold perfectly still. No cuts, no fade to black,
               smooth continuous motion.
               Never photorealistic: no live-action footage, no realistic materials, textures or lighting.
```

各段怎么写：

1. **场景与镜头**：固定句式。只按页面改 `dark` / `light`。永远是静止镜头。
2. **风格**：从 [styles.md](styles.md) 的风格库里选一种，用它的风格句（上面例子里是“扁平矢量”），并按页面改颜色和细节。**这一段不能省**，见下面“风格框定”。
3. **这是什么**：一句话定性。整页转场写 `A stylised transition between two screens of the same app.`；页面内的效果直接从第 4 段开始。
4. **过程**：提示词的主体，见下一节。
5. **不变的部分**：点名。没有就省略这一段。
6. **收尾约束**：固定句式，原样保留。最后一句禁止写实，任何风格下都要有：模型一有机会就往写实画。

### 风格框定

视频模型见过的液体、烟、布绝大多数是实拍的，只说材质，它就画成实拍的样子，叠在扁平的界面上像是贴了一段素材。所以除了第 2 段那一句，**过程里的材质名词也要写成所选风格下的样子**（各风格的写法见 styles.md 第四节）。以扁平矢量为例：

| 不要这样写（写实的材质，模型会照着画成实拍） | 这样写（扁平矢量风格下的同一个意思） |
|---|---|
| thick glossy liquid | smooth flat liquid shapes with rounded edges, a single solid colour, like a vector illustration |
| clouds of ink / smoke | soft flat wisps drawn as simple curved shapes in one dark tone, no texture |
| sharp shards of glass that catch the light | flat translucent polygon panels with thin bright outlines |
| fine glowing dust | small flat squares and dots in the page's accent colour |
| a hanging sheet of fabric | a flat panel with a few clean curved fold lines |
| a sheet of paper that creases | flat panels folding along straight lines, each face a solid colour |

屏幕原生的东西不需要改写，它们本来就和界面是一种画法：发光的小方块、细线描边、扫描线和像素块、沿着控件流动的光。拿不准用什么质感时，优先从这一类里选。

## 四、过程怎么写

这一段写得好坏决定结果。规则：

- **按时间顺序写，用 then 连接阶段。** 一般是三个阶段：原来的东西怎么解体或变化，中间呈现什么样子，怎么变成结束画面。每个阶段一个主要动作。
- **名词要具体到材质。** 不写 particles，写 small glowing square tiles；不写 liquid，写 thick glossy liquid；不写 pieces，写 sharp shards of glass。
- **动词要具体到动作。** lift off、swirl、pour downward、crack and shatter、crease and fold、bloom、bulge out、unroll。避免 transform、change、animate、move 这类什么都没说的词。
- **给数量和尺度。** hundreds of small…、a single large…、thin lines。模型对数量词有反应。
- **给一个比喻锚定运动方式。** like a flock、like ink dropped in water、like a hanging sheet of fabric。一个就够。
- **点名结束画面里有什么。** `…assembling the second screen: a large headline, a paragraph and three cards.` 让模型知道要往哪里收。
- **光和色跟着页面走。** 说 soft green light trails，这个 green 是页面的强调色。不要引入页面上没有的颜色。
- **主体的范围要说清。** `the page content below the navigation bar`、`the second row of the list, Brand guidelines`。用页面上真实的文字指认元素。
- **不要写**：镜头运动；人、手、鼠标指针；品牌名；“4K、电影感、杰作”这类画质词；一长串否定（收尾约束里那几条就够了）。

## 五、写完自检

逐条过一遍，有一条不满足就改：

1. 一个没看过页面的人，只读第 4 段，能不能在脑子里放出这段画面？
2. 每个阶段的主语是不是具体的材质名词，谓语是不是具体的动作？
3. 结束画面里的主要内容点名了吗？
4. 不该动的部分写了吗？
5. 有没有页面上不存在的颜色、元素、文字？
6. 有没有镜头运动、画质词、抽象形容词？
7. 风格那一段在不在？过程里的材质名词是不是所选风格下的写法？有没有会把模型引向写实的词（glossy、realistic、cinematic、thick liquid、smoke、fabric、shards of glass）？收尾里禁止写实的那一句在不在？
8. 七项理解里，哪些是用户说的，哪些是你推断的？推断的告诉用户了吗？

## 六、一个完整的例子

**用户原话**：“从项目列表切到首页的时候，想要那种散开再聚起来的感觉，科技感一点。”

**理解**：

| 项 | 内容 | 来源 |
|---|---|---|
| 两端 | 项目列表页 → 首页 | 用户说的 |
| 主体 | 导航栏以下的整个内容区 | 推断：整页切换，导航栏两页相同 |
| 风格 | 扁平矢量 | 推断：页面是扁平的深色后台 |
| 质感 | 发光的小方块 | 推断：“散开再聚起来”是粒子；“科技感”取方形而不是圆点 |
| 运动 | 离开表面，成群盘旋，落回原位拼成新页面 | 推断：“散开再聚起来” |
| 光与色 | 柔和的绿色光迹 | 推断：页面的强调色是绿色 |
| 不变的部分 | 导航栏 | 推断 |

**向用户确认的一句话**：“我理解成：内容区碎成很多发光的小方块，像一群粒子盘旋一圈，再落回来拼成首页；导航栏不动，光用页面的绿色。方块这个质感是我猜的，如果你想要的是光点或线条，告诉我。”

**提示词**：上文第三节的那一段。它实际生成的结果是：列表先发光，碎成粒子，卷成一个带绿色光弧的旋涡，再收拢成首页；导航栏全程没动。

## 七、结果不对时怎么改

先看生成的视频，判断是哪一项没到位，只改那一项，不要整段重写：

| 现象 | 改什么 |
|---|---|
| 和界面格格不入，像贴了一段实拍素材 | 第 2 段风格句在不在；第 4 段的材质名词换成“风格框定”表里的写法 |
| 质感不对（要液体却出了烟） | 第 4 段的名词：加材质的形容词（thick、glossy、viscous） |
| 动得不对（方向、力度） | 第 4 段的动词和比喻 |
| 中间阶段太短或没有 | 把中间阶段单独写成一句，加上它持续的样子 |
| 不该动的动了 | 第 5 段点名那个部分；必要时加 `Everything else stays sharp and unchanged.` |
| 结束画面没接上 | 第 4 段末尾把结束画面的内容写得更具体 |
| 太亮、太多、太满（要克制却很华丽） | 形容词管不住强弱（见第八节）。改写成画面：只留一种光，说它在哪条边上、多细；数量写成个位数或十几个；删掉会被理解成“整个填满”的词（glow spreads、lights up） |
| 越出了该在的范围 | 写它的边界和不能碰的邻居（never rises above the row, never touches the row above）；仍越界且那块区域两端相同，用 `--protect` |
| 出现了页面上没有的东西 | 检查是不是自己写进去的；不是的话在收尾约束里加 `no new interface elements` |

## 八、实测过的写法

2026-12-05 用这套写法生成了十一种特效（完整版 Seedance 2.5，首尾帧模式，每种一条），十一条都得到了连贯、两端贴住页面的特效。下面是哪些话起了作用、哪些没有。每种只有一条，是经验不是定律。

**这十一条都没有写风格句。** 结果是：屏幕原生的几种（粒子方块、光线描边、能量流、数字故障）和界面融为一体；写实材质的几种（液态、玻璃、折纸、水墨、化尘、布帘）动作和衔接都对，但画成了实拍质感，和扁平的界面不是一种画法。下表里这几种的措辞只说明“模型听得懂”，实际使用时要按第三节“风格框定”改写。

随后给液态、水墨、布帘加上风格句、并把材质改写成扁平画法各生成了一条：三条都变成了图形画法（描边的色块波浪、单色的曲线形体、带折线的平面板），和界面搭得上。形体上仍会留一点柔和的渐变明暗；要纯平的色块可以再加 `flat fills with no shading or gradients`，这一句没有试过。

**照着写就出来的：**

| 想要的 | 过程里的关键措辞 |
|---|---|
| 粒子聚散 | breaks apart into hundreds of small glowing square tiles that lift off the surface, swirl across the screen like a flock of particles with soft green light trails, and then fall back into place |
| 液态 | melts like thick glossy liquid and pours downward, pooling at the bottom; then the liquid rises back up in smooth waves and solidifies into |
| 玻璃碎裂 | cracks and shatters like a sheet of glass; the sharp shards tumble, catch the light and fall away, revealing the second screen behind them |
| 折纸 | behaves like a sheet of paper: it creases and folds itself up into a small origami shape in the centre, turns over once, and unfolds again into |
| 光线描边 | thin glowing green lines of light race across it and draw the outlines of …, like a neon sign being traced; then the outlines fill in |
| 能量流与火花 | bright flowing green energy streams through the bar from left to right like liquid light; when it is full it bursts into a small shower of sparks that … condense into |
| 数字故障 | breaks up into digital glitch: horizontal scan lines, shifting blocks of pixels and brief flickers of colour; the glitch then resolves into |

**没有照着出来的，以及对策：**

| 写的 | 实际出来的 | 对策 |
|---|---|---|
| clouds of dark ink bloom … like ink dropped in water | 翻滚的浓烟，不是水里的墨 | 材质容易滑向相近的常见材质。要水墨就把“在水里”写进每个阶段（thin wet ink diffusing in clear water, soft feathered edges），并排除相近的（not smoke） |
| a rounded blob of thick, glossy dark liquid bulges out | 一团表面凹凸的块状物，更像石头 | 同上：反复强调光滑和流动（smooth, wet, mirror-like surface, flowing） |
| from the second row of the list（只说第几行） | 从第三行鼓出来 | **不要只用序数指认元素。** 用元素上的文字，并说它的位置和样子：the row that reads “Brand guidelines”, second from the top |
| the second row of the list, Brand guidelines, disintegrates | 第一、二两行都亮了，尘埃从两行之间飞出 | 小元素的指认本身就不准，即使写了文字。写明其余的行 stay sharp and unchanged 有帮助；仍不准时，把特效做大一些，不要求它精确落在一行上 |
| unrolls from the left edge like a hanging sheet of dark fabric | 布帘盖住了大半个屏幕，包括导航栏 | 体积大的材质（布、烟、液体）会越界。提示词里写它的范围（only within the left third of the screen），并在做特效层时用 `--protect` 保住不能被盖的区域 |
| The top navigation bar stays in place and unchanged | 多数时候做到了；烟和布帘飘过去时没做到 | 同上，用 `--protect` |
| 光和色没写，或只写了 glowing | 化尘出了蓝色（取了图标的颜色），故障出了紫色 | 每次都点名颜色（green），需要时排除（no other colours） |
| a faint, dim green glow … a few dozen tiny glowing motes … staying close to the row（用户要克制） | 整行被绿色填满，边框很亮，光点上百个，有些飘进了上一行 | **faint、dim、a few 这类强弱词基本不起作用**，模型默认把特效画足。要克制就少写东西：只写一种效果，写它具体在哪（a thin line of light along the bottom edge of the row），数量写小而具体（about ten），并写明边界 |
| The first half second and the last half second hold perfectly still | 几乎都没留静止，5 秒里动了 4.6 秒 | 不用管。做特效层时会自动裁掉静止的部分，这句话留着无害 |

由此补充四条规则：

- **材质要在每个阶段都重复一遍，并排除最容易混淆的那个。**
- **指认元素用它的文字加位置，不用序数。** 生成后先核对动的是不是那个元素，不是就重来。
- **体积大的效果一定会越界**，别指望提示词管得住，用 `--protect`。
- **强弱靠写什么来控制，不靠形容词。** 克制的效果，提示词里只出现一样东西。

同一段提示词每次生成的结果不一样。质感和动作基本对、只是细节不满意时，直接再生成一次，不用改提示词。每次重新生成都要先告诉用户要再花一次积分。
