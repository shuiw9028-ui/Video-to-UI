"""Check an animation page against the page contract.

Static checks read the file. Runtime checks open it in headless Chromium.
Ported from motion2code's check_anim.py (MIT, Lovis Odin).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlparse

from . import metrics
from .browser import READY, browser, open_anim, open_page, serve, stage_size

SCRIPT_ALLOW = ("https://cdnjs.cloudflare.com/ajax/libs/gsap/3.", "https://cdn.jsdelivr.net/npm/flubber@")
HOST_ALLOW = {"cdnjs.cloudflare.com", "cdn.jsdelivr.net", "fonts.googleapis.com", "fonts.gstatic.com",
              "127.0.0.1", "localhost"}
RASTER = [
    (r"<img\b", "<img>"), (r"<video\b", "<video>"), (r"<image\b", "SVG <image>"),
    (r"\bdrawImage\s*\(", "canvas drawImage"),
    (r"url\(\s*['\"]?[^)'\"]+\.(png|jpe?g|webp|gif|avif)", "CSS url() raster"),
    (r"data:image/(png|jpe?g|webp|gif|avif)", "embedded raster data URI"),
]
IMPURE = [(r"Math\.random\s*\(", "Math.random()"), (r"Date\.now\s*\(", "Date.now()"),
          (r"performance\.now\s*\(", "performance.now()")]


@dataclass
class CheckResult:
    path: str
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    stats: dict = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return not self.errors

    def to_dict(self) -> dict:
        return {"path": self.path, "ok": self.ok, "errors": self.errors, "warnings": self.warnings,
                "stats": self.stats}


def static_check(path: str | Path) -> CheckResult:
    """Contract, script allowlist and no embedded raster or video, from the file alone."""
    res = CheckResult(str(path))
    text = Path(path).read_text(encoding="utf-8", errors="ignore")
    for src in re.findall(r"<script[^>]+src=[\"']([^\"']+)", text, flags=re.I):       # the page's own script files are part of it
        local = Path(path).parent / src
        if not src.startswith(("http:", "https:", "//")) and local.is_file():
            text += " " + local.read_text(encoding="utf-8", errors="ignore")
    code = re.sub(r"<!--.*?-->|/\*.*?\*/", "", text, flags=re.S)
    err, warn = res.errors, res.warnings
    if "window.anim" not in code:
        err.append("window.anim is not defined")
    for key in ("duration", "seek", "play", "pause"):
        if not re.search(rf"\b{key}\b", code):
            err.append(f"window.anim.{key} not found")
    if not re.search(r"dataset\.ready|data-ready", code):
        err.append("data-ready is never set on <html> (renderers wait for it)")
    if "external" not in code:
        err.append("?external=1 is not handled (renderers need the page not to autoplay)")
    if not re.search(r"""(get|has)\(\s*['"]t['"]\s*\)""", code):
        warn.append("?t= (freeze at a time) is not handled")
    # one clock: a GSAP timeline, or a page that draws every frame itself from t and loads no GSAP at all
    if "gsap" in code.lower() and not re.search(r"gsap\.timeline|gsap\.to|gsap\.fromTo", code):
        err.append("GSAP is loaded but there is no timeline: GSAP must be the single clock")
    if re.search(r"requestAnimationFrame\s*\(\s*(loop|tick|animate|render)\b", code):
        warn.append("a requestAnimationFrame loop drives something besides GSAP: it will ignore seek(t)")
    if re.search(r"\bsetInterval\s*\(", code):
        warn.append("setInterval timing does not follow seek(t)")
    for src in re.findall(r"<script[^>]+src=[\"']([^\"']+)", code, flags=re.I):
        if src.startswith(("http:", "https:", "//")) and not src.startswith(SCRIPT_ALLOW):
            err.append(f"external script not allowed: {src}")
    for href in re.findall(r"<link[^>]+href=[\"']([^\"']+)", code, flags=re.I):
        if href.startswith(("http:", "https:", "//")):
            host = urlparse("https:" + href if href.startswith("//") else href).hostname
            if host not in ("fonts.googleapis.com", "fonts.gstatic.com"):
                err.append(f"external stylesheet/link not allowed: {href}")
    for pattern, name in RASTER:
        if re.search(pattern, code, flags=re.I):
            err.append(f"raster/video asset in the animation: {name} (redraw it as flat SVG shapes)")
    for pattern, name in IMPURE:
        if re.search(pattern, code):
            warn.append(f"{name} found: seed and precompute it so seek(t) is a pure function of t")
    return res


def runtime_check(path: str | Path, fps: float = 24, seam: float = 1.0, seam_step: float = 8.0,
                  size: tuple[int, int] | None = None, res: CheckResult | None = None) -> CheckResult:
    """Console errors, network allowlist, loop seam, deterministic seek and autoplay, in a browser."""
    path = Path(path).resolve()
    res = res or CheckResult(str(path))
    size = size or stage_size(path)
    small = (192, round(192 * size[1] / size[0]))
    err, warn = res.errors, res.warnings
    with serve(path.parent) as base, browser() as b:
        try:
            anim = open_anim(b, path, base, path.parent, size)
        except RuntimeError as e:
            err.append(str(e))
            return res
        dur = anim.duration
        if not isinstance(dur, (int, float)) or dur <= 0:
            err.append("window.anim.duration is not a positive number")
            return res
        missing = anim.page.evaluate("() => ['seek','play','pause'].filter(k => typeof window.anim[k] !== 'function')")
        if missing:
            err.append(f"window.anim functions missing: {missing}")
            return res
        f0, f_end = anim.shot(0, small), anim.shot(dur, small)
        f_last, f_mid = anim.shot(dur - 1 / fps, small), anim.shot(dur * 0.5, small)
        moving = max(metrics.mean_abs_diff(f0, anim.shot(dur * k, small)) for k in (0.25, 0.4, 0.6, 0.75))
        loops = anim.page.evaluate("window.anim.loop !== false")       # a transition says loop: false
        anim.seek(dur * 0.83)
        anim.seek(dur * 0.11)
        f_mid2 = anim.shot(dur * 0.5, small)
        res.stats = {"duration": dur,
                     "seam_end": round(metrics.mean_abs_diff(f0, f_end), 2),
                     "seam_last_frame": round(metrics.mean_abs_diff(f0, f_last), 2),
                     "determinism": round(metrics.mean_abs_diff(f_mid, f_mid2), 2),
                     "start_vs_mid": round(max(moving, metrics.mean_abs_diff(f0, f_mid)), 2)}
        s = res.stats
        if loops and s["seam_end"] > seam:
            err.append(f"loop seam: frame at t=duration differs from t=0 (mean diff {s['seam_end']} > {seam})")
        if loops and s["seam_last_frame"] > seam_step:
            err.append("loop jump: last frame before the wrap differs from t=0 "
                       f"(mean diff {s['seam_last_frame']} > {seam_step})")
        if s["determinism"] > 0.5:
            err.append(f"seek is not deterministic: same t, different image after other seeks ({s['determinism']})")
        if s["start_vs_mid"] < 0.05:
            warn.append("no frame along the way differs from frame 0: is anything animating?")
        errors, requests = anim.errors, anim.requests
        anim.close()

        # opened without parameters, the page must play on its own
        page, errors, requests = open_page(b, f"{base}/{path.name}", size, errors, requests)
        try:
            page.wait_for_function(READY, timeout=20000)
            t1 = page.evaluate("window.anim.tl ? window.anim.tl.time() : null")
            page.wait_for_timeout(600)
            t2 = page.evaluate("window.anim.tl ? window.anim.tl.time() : null")
            if t1 is not None and t1 == t2:
                err.append("opened without parameters the timeline does not play")
        except Exception as e:  # noqa: BLE001
            err.append(f"autoplay page failed: {str(e).splitlines()[0]}")
        page.close()
    err.extend(f"console error: {e[:200]}" for e in errors)
    for url in requests:
        if url.startswith(("http:", "https:")) and urlparse(url).hostname not in HOST_ALLOW:
            err.append(f"request outside the allowlist: {url}")
    return res


def check(path: str | Path, runtime: bool = False, **kw) -> CheckResult:
    res = static_check(path)
    if runtime and res.ok:
        runtime_check(path, res=res, **kw)
    return res
