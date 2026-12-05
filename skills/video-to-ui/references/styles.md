# 风格库

风格是“用什么画法画”，和质感（什么材料）、运动（怎么动）是三件独立的事。同一个“内容散开再聚起来”，可以画成像素块、铅笔线稿、剪纸或实拍的玻璃碎片。**写实也是其中一种风格，不是默认值，也不是错误。**

视频模型在不指定画法时一律画成写实的。所以每条提示词都要有一句风格句（提示词的第 2 段），从下面选一种，原样使用，再按页面改颜色。

## 一、怎么选

1. **先看页面的设计语言**，选和它同一路的：扁平的后台选扁平矢量或线稿；有毛玻璃和渐变的落地页选毛玻璃；游戏、复古主题选像素；插画风的品牌页选手绘或剪纸。
2. **再看用户要的感觉**：克制的选线稿、扁平、毛玻璃；华丽的选赛璐璐、霓虹全息、写实。
3. **拿不准就在第 1 步问用户**，给两三个候选，每个用一句话说它看起来什么样。风格是值得问的事，和质感一样。
4. 一个产品里的动效用同一种风格。不要这个转场像素、那个转场水墨。

## 二、风格表

“状态”一栏：已测 = 用这句风格句生成过并看过结果；未测 = 只是写好了，效果未知。

| 风格 | 看起来 | 适合 | 状态 |
|---|---|---|---|
| 扁平矢量 | 干净的色块和圆角形体，像界面自己的图形 | 绝大多数后台、工具类产品 | 已测 3 条：画法对，但形体上留有柔和的明暗 |
| 线稿 | 只有发光的细线勾轮廓，没有填充 | 深色界面、开发者工具、数据产品 | 已测 1 条：好。细绿线勾出轮廓，散成一团旋转的光线再重画；和深色界面很搭 |
| 像素 | 粗大的方形像素，有限的几种颜色，一格一格地动 | 游戏、复古、趣味产品 | 已测 1 条：**没照做**。出来的是带明暗的立体小方块，不是平面像素。见下 |
| 手绘 | 铅笔或马克笔的线条，线会轻微抖动，逐帧动画的感觉 | 教育、创作、插画风品牌 | 已测 1 条：好。白色铅笔乱涂盖住页面，再被擦掉，标题先以线稿出现 |
| 赛璐璐动画 | 日式二维动画的特效作画：硬边的两层明暗，夸张的形变和速度线 | 娱乐、年轻化产品、要“燃”的时刻 | 已测 1 条：好，风格最鲜明。绿白两色的硬边色块加速度线横扫全屏；很抢眼，只适合要张扬的场合 |
| 剪纸 | 一层层平面的纸片，层与层之间有柔和的投影 | 内容、阅读、生活方式类 | 已测 1 条：部分。成了有厚度的板片层叠滑动，带立体透视，不是平面剪纸 |
| 毛玻璃 | 半透明的磨砂面板，背后的内容被模糊，边缘有一线亮光 | 现代落地页、系统级界面 | 已测 1 条：好。带绿色亮边的磨砂面板滑入，把页面模糊掉再滑开；会盖过导航栏，要用 `--protect` |
| 霓虹全息 | 发光的线和面，扫描线，轻微的色散 | 科技、赛博、深色界面 | 未测（第一轮的“数字故障”接近） |
| 低多边形 | 由平面三角面组成的立体形体，每个面一种纯色 | 三维感的品牌页、创意工具 | 未测 |
| 水墨 | 毛笔的笔触，飞白，墨在宣纸上晕开，黑白灰加一点朱红 | 国风、文化类 | 未测 |
| 印刷半调 | 网点、套色错位、有限的两三种油墨色、纸的颗粒 | 杂志感、独立品牌 | 未测 |
| 写实 | 真实的材料和光照，像实拍或三维渲染 | 页面本身是摄影或三维风格；用户明说要电影感 | 已测多条：材料逼真，但叠在扁平界面上像贴了一段素材 |

实测得到的两条经验（2026-12-05，同一个转场六种风格各一条）：

- **风格句能把画法整体拉过去**，六条彼此完全不同，没有一条回到实拍质感。
- **模型爱加立体感。** 像素成了小立方体，剪纸成了厚板，扁平矢量留了明暗。要平面就得把话说死：`strictly flat 2D, no depth, no perspective, no shading, viewed straight on`。这一句还没有验证。

## 三、风格句

原样放在提示词第 2 段。方括号里的颜色换成页面的强调色。

**扁平矢量**
```text
Everything is drawn in the same flat 2D style as the interface itself: clean vector shapes with crisp edges, flat solid fills with no shading or gradients, colours from the page's own palette, thin lines and soft glows. Motion-graphics animation, not live action: no photorealistic textures, no 3D lighting, no depth of field.
```

**线稿**
```text
Everything is drawn as thin glowing [green] line art on the dark background: outlines only, no filled shapes, like a wireframe or a blueprint being drawn and erased. 2D motion graphics, no photorealistic textures, no 3D shading.
```

**像素**
```text
Everything is drawn as retro pixel art: large square pixels, a limited palette taken from the page's own colours, hard edges with no anti-aliasing or blur, movement in visible steps like a 16-bit video game. No photorealistic textures, no smooth gradients.
```

**手绘**
```text
Everything is drawn by hand: loose pencil and marker lines with a slightly wobbly, boiling outline, flat marker fills, animated frame by frame like a hand-drawn sketch animation. No photorealistic textures, no 3D rendering.
```

**赛璐璐动画**
```text
Everything is drawn as 2D cel animation effects in the style of hand-drawn Japanese animation: bold flat shapes with hard-edged two-tone shading, sharp graphic highlights, exaggerated stretch and smear frames, speed lines. No photorealistic textures, no 3D rendering.
```

**剪纸**
```text
Everything is made of flat layers of cut paper: simple shapes with clean cut edges, each layer a solid colour from the page's palette, soft drop shadows between layers, moving like a stop-motion paper cutout animation. No photorealistic liquids or smoke.
```

**毛玻璃**
```text
Everything is made of frosted glass panels in a modern interface style: translucent rounded panels that softly blur what is behind them, a thin bright line along each edge, gentle [green] tinted glow. Clean and minimal, no shattering, no realistic reflections of a room.
```

**霓虹全息**
```text
Everything is drawn as a neon hologram: glowing [green] lines and translucent planes of light, fine horizontal scan lines, slight chromatic fringes at the edges, flicker as shapes appear. 2D screen graphics, no physical objects, no photorealistic textures.
```

**低多边形**
```text
Everything is drawn as low-poly 3D: shapes built from large flat triangular facets, each facet a single solid colour from the page's palette, hard edges, simple even lighting. Stylised, not photorealistic: no textures, no reflections.
```

**水墨**
```text
Everything is drawn as Chinese ink wash painting: black brush strokes with dry-brush streaks, ink bleeding softly into paper, shades of grey with a single small accent of red, generous empty space. A painted 2D animation, not filmed ink in water, no smoke.
```

**印刷半调**
```text
Everything is drawn as a risograph print: halftone dot patterns, two or three flat ink colours from the page's palette slightly misregistered, paper grain, shapes that jump between printed frames. No photorealistic textures, no smooth gradients.
```

**写实**
```text
Everything is rendered photorealistically, as if filmed: real materials with accurate texture, physically based lighting, natural reflections and soft shadows, shallow motion blur.
```

## 四、选了风格之后，材质也要跟着改写

风格句管整体，过程里的名词也要是这种风格下的东西，否则两者打架，模型多半听名词的。写法是“风格里的基本单元 + 原来的动作”：

| 原来的意思 | 像素 | 线稿 | 剪纸 | 写实 |
|---|---|---|---|---|
| 内容碎开 | breaks into large square pixels | its outlines come apart into separate line segments | splits into paper shapes that lift off | cracks and shatters like a sheet of glass |
| 液体流下 | pixels trickle down in columns | lines sag and drip downward | paper strips slide down | melts like thick glossy liquid |
| 烟雾盖住 | a dithered pattern of pixels spreads | dense hatching lines sweep across | layered paper clouds slide over | clouds of smoke roll across |
| 聚成新内容 | pixels stack up into | lines redraw the outlines of | paper shapes settle into | the pieces settle and fuse into |

其它风格照此类推：赛璐璐用 bold flat shapes、smear；毛玻璃用 frosted panels；水墨用 brush strokes、ink wash；低多边形用 flat triangular facets。
