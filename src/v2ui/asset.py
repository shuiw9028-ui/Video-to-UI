"""The asset route: a generated clip as the effect itself, between two real states of a page.

Some effects are not elements moving: liquid, shards, smoke, light, a shape turning into another.
Nothing in a page's DOM can be tweened to make them, and that in-between imagery is exactly what a
video model is good for. Here the clip is kept. Its ends are pinned to two real states of the page
(their pictures were the clip's first and last frame), the part in between is played as a layer of
frames over the page, and when it ends the real page is underneath in its second state.

    build_effect   trim the clip to the part where something happens, lay it over the page, write
                   the frames and a small page that plays them between the two states

What the page gives and what the clip gives: the resting states, with their sharp text and live
elements, are the page; only the passage between them is pictures. Text inside the effect is as
good as the video model drew it.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

from .observe import WORK, apply_alignment, find_alignment, halve, still
from .video import all_frames, need, probe


def active_span(frames: np.ndarray, first: np.ndarray, last: np.ndarray, margin: int = 2) -> tuple[int, int]:
    """Frame range [start, end) in which the picture is on its way from `first` to `last`.

    Frames at the start that still show the first state, and at the end that already show the
    last, are left to the page itself.
    """
    d_first = np.abs(frames - first).mean(axis=(1, 2, 3))
    d_last = np.abs(frames - last).mean(axis=(1, 2, 3))
    apart = float(np.abs(first - last).mean())
    tolerance = max(0.4, 0.08 * apart)
    left = np.flatnonzero(d_first > d_first.min() + tolerance)
    arrived = np.flatnonzero(d_last > d_last.min() + tolerance)
    if not len(left) or not len(arrived):
        return 0, len(frames)
    return max(0, int(left[0]) - margin), min(len(frames), int(arrived[-1]) + 1 + margin)


_PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Effect</title>
<link rel="icon" href="data:,">
<style>
  html, body { margin: 0; background: #000; overflow: hidden }
  #stage { position: relative; width: %(w)dpx; height: %(h)dpx; overflow: hidden }
  .layer { position: absolute; inset: 0; width: 100%%; height: 100%%; display: block; border: 0 }
</style>
</head>
<body>
<!--
  Made by v2ui (asset route). Two resting states and, between them, an effect played as frames.
  Here the resting states are pictures; in a real page they are the page itself, and only the
  canvas and the script below are added on top of it.
  window.anim = { duration, seek(t), play(from), pause() }, seek(t) a pure function of t.
-->
<div id="stage">
  <img id="from" class="layer" src="from.png" alt="">
  <img id="to" class="layer" src="to.png" alt="" style="visibility: hidden">
  <canvas id="fx" class="layer" width="%(w)d" height="%(h)d" style="visibility: hidden"></canvas>
</div>
<script>
(() => {
const FX = %(fx)s;
const from = document.getElementById('from'), to = document.getElementById('to'), canvas = document.getElementById('fx');
const ctx = canvas.getContext('2d');
const frames = [];
const DUR = FX.hold * 2 + FX.count / FX.fps;
let raf = 0;

function show(t) {
  const k = Math.floor((t - FX.hold) * FX.fps + 1e-6);
  const before = k < 0, after = k >= FX.count;
  from.style.visibility = before ? 'visible' : 'hidden';
  to.style.visibility = after ? 'visible' : 'hidden';
  canvas.style.visibility = before || after ? 'hidden' : 'visible';
  if (before || after) return;
  // the clip is the page slightly scaled and shifted as a whole: undo that, about the centre
  const s = FX.align.scale, w = canvas.width, h = canvas.height;
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.drawImage(to, 0, 0, w, h);                 // anything the aligned frame does not cover
  ctx.setTransform(s, 0, 0, s, w / 2 * (1 - s) + FX.align.dx, h / 2 * (1 - s) + FX.align.dy);
  ctx.drawImage(frames[k], 0, 0, w, h);
  // parts of the page the effect must not touch are drawn back from the page itself
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  for (const [x, y, rw, rh] of FX.protect) ctx.drawImage(from, x, y, rw, rh, x, y, rw, rh);
}

window.anim = {
  duration: DUR,
  seek(t) { cancelAnimationFrame(raf); show(Math.min(DUR, Math.max(0, t))); },
  play(start = 0) {
    cancelAnimationFrame(raf);
    const t0 = performance.now() - start * 1000;
    const tick = now => { const t = (now - t0) / 1000; show(Math.min(DUR, t)); if (t < DUR) raf = requestAnimationFrame(tick); };
    raf = requestAnimationFrame(tick);
  },
  pause() { cancelAnimationFrame(raf); }
};

const load = src => new Promise((ok, fail) => { const i = new Image(); i.onload = () => ok(i); i.onerror = fail; i.src = src; });
const names = Array.from({ length: FX.count }, (_, i) => 'frames/f' + String(i).padStart(4, '0') + '.jpg');
const qs = new URLSearchParams(location.search);
Promise.all([...names.map(load), from.decode(), to.decode()]).then(loaded => {
  frames.push(...loaded.slice(0, FX.count));
  show(0);
  if (qs.has('t')) show(parseFloat(qs.get('t')));
  else if (!qs.has('external')) anim.play(0);
  document.documentElement.dataset.ready = '1';
});
})();
</script>
</body>
</html>
"""


def build_effect(clip: str | Path, first_image: str | Path, last_image: str | Path, out: str | Path,
                 size: tuple[int, int] = (1280, 720), speed: float = 1.0, hold: float = 0.6, quality: int = 3,
                 protect: list[tuple[int, int, int, int]] | None = None) -> dict:
    """Write out/index.html, out/from.png, out/to.png, out/frames/ and out/sheet.png. Returns what was done.

    `speed` plays the effect faster than the clip (generated clips usually run slow); `hold` is how
    long the demo page rests on each state before and after. `protect` lists rectangles
    (x, y, width, height in stage pixels) that stay the page whatever the clip shows there: a
    navigation bar that smoke or cloth would otherwise drift across. They must look the same in
    both states.
    """
    need("ffmpeg")
    clip, out = Path(clip), Path(out)
    (out / "frames").mkdir(parents=True, exist_ok=True)
    for old in (out / "frames").glob("f*.jpg"):
        old.unlink()
    info = probe(clip)
    first_small, last_small = still(first_image), still(last_image)
    work = all_frames(clip, WORK)
    target = np.asarray(Image.open(first_image).convert("RGB").resize(WORK, Image.BOX))
    scale, dx, dy = find_alignment(work[0], target)
    aligned = halve(apply_alignment(work, scale, dx, dy))
    start, end = active_span(aligned, first_small, last_small)
    b = 10
    inner = (slice(b, -b), slice(b, -b))
    seam_in = float(np.abs(aligned[start][inner] - first_small[inner]).mean())
    seam_out = float(np.abs(aligned[end - 1][inner] - last_small[inner]).mean())

    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(clip), "-fps_mode", "passthrough",
                    "-vf", f"select='between(n\\,{start}\\,{end - 1})',scale={size[0]}:{size[1]}:flags=lanczos",
                    "-q:v", str(quality), "-start_number", "0", str(out / "frames" / "f%04d.jpg")], check=True)
    count = len(list((out / "frames").glob("f*.jpg")))
    Image.open(first_image).convert("RGB").resize(size, Image.LANCZOS).save(out / "from.png")
    Image.open(last_image).convert("RGB").resize(size, Image.LANCZOS).save(out / "to.png")
    k = size[0] / WORK[0]
    fx = {"count": count, "fps": round(info["fps"] * speed, 3), "hold": hold,
          "align": {"scale": round(scale, 4), "dx": round(dx * k, 1), "dy": round(dy * k, 1)},
          "protect": [list(r) for r in protect or []]}
    (out / "index.html").write_text(_PAGE % {"w": size[0], "h": size[1], "fx": json.dumps(fx)}, encoding="utf-8")
    report = {"clip": clip.name, "clip_frames": len(work), "kept": [start, end], "frames": count,
              "effect_seconds": round(count / fx["fps"], 2), "speed": speed, "alignment": fx["align"],
              "seam_in": round(seam_in, 2), "seam_out": round(seam_out, 2), "protect": fx["protect"],
              "bytes": sum(f.stat().st_size for f in (out / "frames").glob("f*.jpg"))}
    (out / "report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    contact_sheet(out, protect or [])
    return report


def contact_sheet(out: str | Path, protect: list[tuple[int, int, int, int]] = (), cell: tuple[int, int] = (640, 360)) -> Path:
    """out/sheet.png: the starting page, ten moments of the effect and the final page, to check it by eye."""
    out = Path(out)
    start, frames = Image.open(out / "from.png").convert("RGB"), sorted((out / "frames").glob("f*.jpg"))
    shots = [start]
    for i in range(10):
        frame = Image.open(frames[round(i * (len(frames) - 1) / 9)]).convert("RGB").resize(start.size)
        for x, y, w, h in protect:
            frame.paste(start.crop((x, y, x + w, y + h)), (x, y))
        shots.append(frame)
    shots.append(Image.open(out / "to.png").convert("RGB"))
    sheet = Image.new("RGB", (4 * cell[0] + 12, 3 * cell[1] + 8), (40, 44, 50))
    for i, shot in enumerate(shots):
        sheet.paste(shot.resize(cell, Image.LANCZOS), (i % 4 * (cell[0] + 4), i // 4 * (cell[1] + 4)))
    sheet.save(out / "sheet.png")
    return out / "sheet.png"
