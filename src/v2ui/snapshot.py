"""Snapshots of a page in its key states: what each element looks like, not how it got there.

A snapshot is the content half of a motion spec. Text, layout and colour stay in the page; for
every element the snapshot records the few properties motion is made of (position, scale,
rotation, opacity, size). Two snapshots of the same page differ exactly where something has to
move, so the tracks of a transition are the difference between two snapshots, and nothing has to
be read off a generated video except the order and the timing.

Elements are matched between snapshots by their position in the document, so the states must be
the same DOM in different states, not different pages.
"""
from __future__ import annotations

import math
import re

# Tags every element with its index, then reads the motion properties of each. Run in the page.
_READ = """() => {
  const all = [...document.body.querySelectorAll('*')].filter(e => !['SCRIPT', 'STYLE'].includes(e.tagName));
  const out = {};
  all.forEach((e, i) => {
    e.setAttribute('data-v2ui', i);
    const cs = getComputedStyle(e), r = e.getBoundingClientRect();
    out[i] = { box: [r.x, r.y, r.width, r.height], transform: cs.transform, origin: cs.transformOrigin, opacity: parseFloat(cs.opacity),
               height: parseFloat(cs.height), width: parseFloat(cs.width),
               label: (e.id ? '#' + e.id : e.tagName.toLowerCase() + (e.classList.length ? '.' + e.classList[0] : '')) };
  });
  return out;
}"""

MOTION = ("x", "y", "scaleX", "scaleY", "rotation", "opacity", "height", "width")


def decompose(transform: str) -> dict:
    """x, y, scaleX, scaleY and rotation (degrees) of a computed CSS transform. Skew is ignored."""
    m = re.match(r"matrix\(([^)]+)\)", transform or "")
    if not m:
        return {"x": 0.0, "y": 0.0, "scaleX": 1.0, "scaleY": 1.0, "rotation": 0.0}
    a, b, c, d, tx, ty = (float(v) for v in m.group(1).split(","))
    sx = math.hypot(a, b)
    return {"x": tx, "y": ty, "scaleX": sx, "scaleY": (a * d - b * c) / sx if sx else 0.0,
            "rotation": math.degrees(math.atan2(b, a))}


def read_state(page) -> dict:
    """Motion properties of every element of an open Playwright page, keyed by element index."""
    state = {}
    for key, raw in page.evaluate(_READ).items():
        props = decompose(raw["transform"])
        props.update(opacity=raw["opacity"], height=raw["height"], width=raw["width"])
        state[key] = {"label": raw["label"], "origin": raw["origin"], "box": [round(v, 1) for v in raw["box"]],
                      **{k: round(float(v), 3) for k, v in props.items()}}
    return state


def base_html(page) -> str:
    """The page as it stands, without its scripts: the document the compiled motion is added to."""
    html = page.evaluate("() => document.documentElement.outerHTML")
    html = re.sub(r"<script\b.*?</script>", "", html, flags=re.S)
    html = re.sub(r'\sdata-ready="1"', "", html)
    return "<!doctype html>\n" + html


def changed(a: dict, b: dict, tolerance: float = 0.01) -> dict:
    """Per element, the properties that differ between two states: {element: {property: (from, to)}}."""
    out = {}
    for key in a:
        if key not in b:
            continue
        diff = {p: (a[key][p], b[key][p]) for p in MOTION if abs(a[key][p] - b[key][p]) > tolerance}
        if diff:
            out[key] = diff
    return out
