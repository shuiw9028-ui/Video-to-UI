"""Recreating a generated effect in code: the tools around the writing.

A generated clip shows what an effect should look like. Shipping the clip itself has costs: it is
megabytes of frames, its text is drawn by the video model, it lands where the model put it, and
it cannot be turned down. Where the effect is made of things a page can draw (lines, dots, flat
shapes, blurs, blocks of pixels), it is better written as code on the real page, with the clip as
the design to work from. The writing is done by whoever reads the clip, a person or an agent that
can see pictures. This module gives them:

    strip      frames of a clip at even steps, each labelled with its time, optionally cropped to
               the part of the picture where things happen; given two clips, the two side by side
               at the same times, which is how a recreation is compared with its design
    scaffold   a page as a static document plus an effect script to fill in: a canvas over the
               page, a seeded random source, easing helpers, and the page contract
               (window.anim = { duration, seek(t), play(from), pause() }, seek a pure function of t)
"""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .video import need, probe


def _frames(video: Path, times: list[float], crop: tuple[int, int, int, int] | None, width: int) -> list[Image.Image]:
    """One picture of `video` at each time. Past the end, its last frame."""
    info = probe(video)
    last = max(0.0, info["duration"] - 1.5 / info["fps"])        # seeking to the very end returns no frame
    chain = (f"crop={crop[2]}:{crop[3]}:{crop[0]}:{crop[1]}," if crop else "") + f"scale={width}:-2"
    out = []
    with tempfile.TemporaryDirectory() as d:
        for i, t in enumerate(times):
            path = Path(d) / f"{i}.png"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{min(t, last):.3f}", "-i", str(video), "-frames:v", "1",
                            "-vf", chain, str(path)], check=True)
            out.append(Image.open(path).convert("RGB").copy())
    return out


def strip(videos: list[str | Path], out: str | Path, every: float = 0.2, start: float = 0.0, end: float | None = None,
          crop: tuple[int, int, int, int] | None = None, width: int = 640, offsets: list[float] | None = None,
          origin: float = 0.0) -> dict:
    """Write a sheet of timed frames. One video: frames left to right, top to bottom. Two or more:
    one row a time, one column a video. `offsets[i]` is added to the time asked of video i, for a
    video that starts later than the first. `origin` is the video time the labels count from: a
    rendered page rests 0.6 s before its effect, and with origin 0.6 the labels read as seconds
    into the effect, which is the clock an effect script is written in. Labels sit in a band above
    each frame, so they never cover the picture.
    """
    need("ffmpeg")
    videos = [Path(v) for v in videos]
    offsets = offsets or [0.0] * len(videos)
    if len(offsets) != len(videos):
        raise ValueError("one offset for each video")
    stop = end if end is not None else min(probe(v)["duration"] - o for v, o in zip(videos, offsets))
    times = [round(start + i * every, 3) for i in range(max(1, int((stop - start) / every + 1e-6) + 1))]
    columns = [_frames(v, [t + o for t in times], crop, width) for v, o in zip(videos, offsets)]
    w, h = columns[0][0].size
    gap, band = 4, 20
    h += band
    if len(videos) == 1:
        across = 2 if w >= 480 else 4
        cells = [(i % across, i // across, columns[0][i], times[i]) for i in range(len(times))]
        size = (across * (w + gap) - gap, ((len(times) - 1) // across + 1) * (h + gap) - gap)
    else:
        cells = [(c, r, columns[c][r], times[r]) for r in range(len(times)) for c in range(len(videos))]
        size = (len(videos) * (w + gap) - gap, len(times) * (h + gap) - gap)
    sheet = Image.new("RGB", size, (60, 60, 60))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("arial.ttf", 15)
    except OSError:
        font = ImageFont.load_default()
    for c, r, picture, t in cells:
        x, y = c * (w + gap), r * (h + gap)
        draw.rectangle((x, y, x + w - 1, y + band - 1), fill=(0, 0, 0))
        sheet.paste(picture.resize((w, h - band)), (x, y + band))
        name = f"   {videos[c].parent.name}/{videos[c].name}" if len(videos) > 1 and r == 0 else ""
        draw.text((x + 5, y + 2), f"{t - origin:+.2f}s{name}" if origin else f"{t:.2f}s{name}", font=font, fill=(255, 220, 90))
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    return {"out": str(out), "times": times, "videos": [str(v) for v in videos], "cell": [w, h - band]}


EFFECT_JS = r"""/*
  <Name of the effect>: <one line on what it does to which element>.

  Written from a generated clip, which was the design. Its phases, read off its frames:

    0.0 - 0.0 s   <what happens, where>
    0.0 - 0.0 s   <...>

  Times are from the start of the effect; the page rests HOLD seconds before and after.
  window.anim = { duration, seek(t), play(from), pause() }, seek(t) a pure function of t.
  Every knob below can also be tried from the address: ?count=14&glow=0.7&speed=1.5
*/
(() => {
const qs = new URLSearchParams(location.search);
const knob = (name, value) => qs.has(name) ? parseFloat(qs.get(name)) : value;

// ---- knobs: what a person will want to change -------------------------------------------------
const HOLD = 0.6;                       // seconds the page rests before and after
const LENGTH = 3.0;                     // seconds the effect takes at SPEED 1: effect_seconds in the layer's report.json
const SPEED = knob('speed', 1);
// The three below are examples. Rename, add and drop knobs to fit the effect: one for each thing a
// person would ask to turn up or down (how many, how bright, how far, how big).
const COUNT = knob('count', 40);        // how many of whatever there are many of
const GLOW = knob('glow', 1);           // how bright
const SPREAD = knob('spread', 1);       // how far it strays from its element
const ACCENT = [61, 220, 151];          // the page's own accent colour, read from its styles

// ---- the page: find the elements by what they are, never by a position copied from the clip ----
const target = document.querySelector('[data-v2ui="0"]');       // <- the element the effect is about
const box = target.getBoundingClientRect();

// ---- helpers ----------------------------------------------------------------------------------
const clamp = x => Math.min(1, Math.max(0, x));
const between = (t, a, b) => clamp((t - a) / (b - a));           // 0 before a, 1 after b
const easeOut = x => 1 - (1 - x) ** 3;
const easeIn = x => x ** 3;
const inOut = x => x < 0.5 ? 2 * x * x : 1 - 2 * (1 - x) * (1 - x);
const mix = (a, b, x) => a + (b - a) * x;
const rgba = (c, a) => `rgba(${c[0]},${c[1]},${c[2]},${clamp(a)})`;
// a fixed sequence of numbers in [0, 1): the same scatter every time, so seek(t) repeats exactly
function random(seed) {
  return () => { seed = (seed + 0x6D2B79F5) | 0; let x = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x; return ((x ^ (x >>> 14)) >>> 0) / 4294967296; };
}
const rnd = random(7);

// ---- a canvas over the page, for what the page's own elements cannot show -----------------------
const W = document.documentElement.clientWidth, H = document.documentElement.clientHeight;
const scale = window.devicePixelRatio || 1;
const canvas = document.createElement('canvas');
canvas.width = W * scale; canvas.height = H * scale;
canvas.style.cssText = `position:fixed;left:0;top:0;width:${W}px;height:${H}px;pointer-events:none;z-index:50`;
document.body.appendChild(canvas);
const ctx = canvas.getContext('2d');

// ---- things decided once, before any frame: every particle's place, size, birth and life --------
const parts = Array.from({ length: COUNT }, () => ({
  x: box.left + rnd() * box.width,
  y: box.top + rnd() * box.height,
  born: rnd() * 0.8,
  life: 1 + rnd(),
  size: 1.5 + rnd() * 2.5,
}));

// ---- one frame: everything on screen is computed from t alone -----------------------------------
function show(time) {
  const t = (time - HOLD) * SPEED;                   // seconds into the effect

  // 1. the page's own part: move, size and fade real elements by setting their styles
  //    target.style.opacity = 1 - inOut(between(t, 0.2, 0.8));

  // 2. the drawn part
  ctx.setTransform(scale, 0, 0, scale, 0, 0);
  ctx.clearRect(0, 0, W, H);
  if (t <= 0 || t >= LENGTH) return;
  for (const p of parts) {
    const age = t - p.born;
    if (age < 0 || age > p.life) continue;
    const alpha = between(age, 0, 0.2) * (1 - between(age, p.life - 0.5, p.life));
    ctx.fillStyle = rgba(ACCENT, alpha * GLOW);
    ctx.beginPath(); ctx.arc(p.x, p.y + age * 10 * SPREAD, p.size, 0, 6.2832); ctx.fill();
  }
}

// ---- the page contract: leave as it is ----------------------------------------------------------
const DUR = HOLD * 2 + LENGTH / SPEED;
let raf = 0;
window.anim = {
  duration: DUR,
  loop: false,                          // it ends on a different picture than it starts on
  seek(t) { cancelAnimationFrame(raf); show(Math.min(DUR, Math.max(0, t))); },
  play(start = 0) {
    cancelAnimationFrame(raf);
    let first = null;
    const frame = now => {
      if (first === null) first = now - start * 1000;
      const t = (now - first) / 1000;
      show(Math.min(DUR, t));
      if (t < DUR) raf = requestAnimationFrame(frame);
    };
    raf = requestAnimationFrame(frame);
  },
  pause() { cancelAnimationFrame(raf); },
};
show(0);
if (qs.has('t')) show(parseFloat(qs.get('t')));
else if (!qs.has('external')) anim.play(0);
document.documentElement.dataset.ready = '1';
})();
"""


def scaffold(page_html: str, out: str | Path) -> dict:
    """Write out/index.html (the static page with the effect script attached) and out/effect.js
    (the script to fill in). An effect.js that is already there is left alone."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    if "</body>" not in page_html:
        raise ValueError("the page has no </body> to attach the script before")
    html = page_html.replace(' data-ready="1"', "").replace("</body>", '<script src="effect.js"></script>\n</body>', 1)
    (out / "index.html").write_text(html, encoding="utf-8")
    script = out / "effect.js"
    kept = script.exists()
    if not kept:
        script.write_text(EFFECT_JS, encoding="utf-8")
    return {"page": str(out / "index.html"), "script": str(script), "script_kept": kept}
