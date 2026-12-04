"""Write an animation page from a MotionSpec.

The page meets the page contract: one GSAP timeline, one tween per keyframe with its named ease.
Nothing is interpolated from per-frame tables, so the timing stays readable and editable.
"""
from __future__ import annotations

import html
import json
from pathlib import Path

from .spec import Element, MotionSpec, SpecError, Track

TRANSFORMS = {"x", "y", "scaleX", "scaleY", "rotation", "opacity"}
GSAP_URL = "https://cdnjs.cloudflare.com/ajax/libs/gsap/3.12.5/gsap.min.js"


def _shape(e: Element) -> str:
    """The SVG for one element, drawn around its own origin so GSAP x and y place its center."""
    a = e.attrs
    fill = html.escape(str(a.get("fill", "#000000")))
    if e.kind == "rect":
        w, h = a["width"], a["height"]
        inner = f'<rect x="{-w / 2:g}" y="{-h / 2:g}" width="{w:g}" height="{h:g}" rx="{a.get("rx", 0):g}" fill="{fill}"/>'
    elif e.kind == "circle":
        inner = f'<circle r="{a["r"]:g}" fill="{fill}"/>'
    elif e.kind == "text":
        inner = (f'<text text-anchor="middle" dominant-baseline="central" font-family="{html.escape(a.get("font", "sans-serif"))}" '
                 f'font-size="{a.get("size", 100):g}" font-weight="{a.get("weight", 400)}" fill="{fill}">'
                 f'{html.escape(a["text"])}</text>')
    else:
        raise SpecError(f"element {e.id}: cannot draw kind {e.kind!r}")
    return f'  <g id="{html.escape(e.id)}">{inner}</g>'


def _tweens(track: Track) -> tuple[dict, list[str]]:
    """The starting value and the timeline calls for one track."""
    if track.property not in TRANSFORMS:
        raise SpecError(f"track {track.element}.{track.property}: cannot generate this property yet")
    sel, prop, kfs = json.dumps("#" + track.element), track.property, track.keyframes
    calls = []
    for prev, cur in zip(kfs, kfs[1:]):
        if cur.value == prev.value:
            continue                                   # a hold
        if cur.t == prev.t:
            calls.append(f"tl.set({sel}, {{ {prop}: {cur.value:g} }}, {cur.t:g});")
        else:
            calls.append(f"tl.to({sel}, {{ {prop}: {cur.value:g}, duration: {cur.t - prev.t:.4g}, "
                         f"ease: {json.dumps(cur.ease)} }}, {prev.t:g});")
    return {prop: kfs[0].value}, calls


def generate(spec: MotionSpec) -> str:
    """The page for `spec` as one self-contained HTML document."""
    spec.validate()
    start: dict[str, dict] = {e.id: {"transformOrigin": "50% 50%"} for e in spec.elements}
    lines = []
    for track in spec.tracks:
        if not track.keyframes:
            continue
        first, calls = _tweens(track)
        start[track.element].update(first)
        if calls:
            lines.append(f"  // {track.element}.{track.property}")
            lines += ["  " + c for c in calls]
    background = spec.palette[0] if spec.palette else "#FFFFFF"
    shapes = "\n".join(_shape(e) for e in spec.elements)
    sets = "\n".join(f"  gsap.set({json.dumps('#' + i)}, {json.dumps(v)});" for i, v in start.items())
    shots = "\n".join(f"  {s.start:g}-{s.end:g} s  {html.escape(s.description)}" for s in spec.shots)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Stage</title>
<link rel="icon" href="data:,">
<style>
  html, body {{ margin: 0; height: 100%; background: {background}; overflow: hidden }}
  svg {{ position: absolute; inset: 0; width: 100%; height: 100%; display: block }}
</style>
</head>
<body>
<!-- Generated from a MotionSpec by v2ui gen. Edit the spec and regenerate, or edit the timeline below.
{shots}
-->
<svg id="stage" viewBox="0 0 {spec.width} {spec.height}" preserveAspectRatio="xMidYMid meet" xmlns="http://www.w3.org/2000/svg">
  <rect width="{spec.width}" height="{spec.height}" fill="{background}"/>
{shapes}
</svg>

<script src="{GSAP_URL}"></script>
<script>
(() => {{
const DUR = {spec.duration:g};
const tl = gsap.timeline({{ paused: true, repeat: {-1 if spec.loop else 0} }});

function build() {{
{sets}
{chr(10).join(lines)}
  tl.set({{}}, {{}}, DUR);   // pad the timeline to exactly DUR
}}

window.anim = {{
  tl, duration: DUR,
  seek(t) {{ tl.pause(); tl.time(Math.min(DUR, Math.max(0, t)), false); }},
  play(from = 0) {{ tl.time(from); tl.play(); }},
  pause() {{ tl.pause(); }}
}};

const qs = new URLSearchParams(location.search);
document.fonts.ready.then(() => {{
  build();
  anim.seek(0);
  if (qs.has('t')) anim.seek(parseFloat(qs.get('t')));
  else if (!qs.has('external')) tl.play(0);
  document.documentElement.dataset.ready = '1';
}});
}})();
</script>
</body>
</html>
"""


def write(spec: MotionSpec, out: str | Path) -> Path:
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(generate(spec), encoding="utf-8")
    return out
