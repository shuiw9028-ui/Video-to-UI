"""The whole chain: a page in its key states + a clip -> motion spec -> page.

    capture_states   open the source page at each key state: element properties, the base document,
                     and a picture of each state
    rebuild          read the clip for the order of states, fit start, duration and ease of every
                     step (fit.py), and write spec.json and index.html

Who supplies what:

    the page     everything that is drawn: text, layout, colour, and where each element is in each state
    the clip     which states come in which order, when each step starts, how long it takes, how it eases
    defaults     only for a step the clip cannot be measured on; its start is then corrected by
                 rendering the page and comparing

The clip's durations are written into the spec as they are found. Generated clips usually run long
(about 1.4 times on the clips measured so far, but anywhere from half to six times), so a person
should expect to shorten them; nothing here does it for them.
"""
from __future__ import annotations

import io
import json
from pathlib import Path

import numpy as np
from PIL import Image

from .browser import open_anim
from .build import compile_page, retimed, spec_from_states
from .fit import calibration_timing, fit_step, fit_steps, responses
from .observe import (WORK, aligned_frames, element_regions, halve, observe, observe_frames, progress_curves,
                      region_distances, state_distances, still)
from .snapshot import base_html, changed, read_state

FPS = 24


def page_frames(b, base_url: str, root: Path, html: Path, size: tuple[int, int], seconds: float, query: str = "") -> np.ndarray:
    """Every frame of a page at observe.SIZE, taken the way the state pictures are: no video in between."""
    anim = open_anim(b, html, base_url, root, size, query="external=1" + (f"&{query}" if query else ""))
    frames = []
    for i in range(round(seconds * FPS)):
        anim.seek(i / FPS)
        shot = Image.open(io.BytesIO(anim.page.screenshot(type="jpeg", quality=92))).convert("RGB")
        frames.append(np.asarray(shot.resize(WORK, Image.BOX)))
    errors = anim.errors
    anim.close()
    if errors:
        raise RuntimeError(f"{html.name}: page errors {errors[:2]}")
    return halve(np.stack(frames))


def capture_states(b, base_url: str, root: Path, page: Path, size: tuple[int, int], times: list[float],
                   out: Path, query: str = "") -> tuple[list[dict], str, list[Path], float]:
    """The source page at each key state: the states, the base document, the state pictures, and its duration."""
    out.mkdir(parents=True, exist_ok=True)
    anim = open_anim(b, page, base_url, root, size, query="external=1" + (f"&{query}" if query else ""))
    states, images, html = [], [], ""
    for i, t in enumerate(times):
        anim.seek(t)
        states.append(read_state(anim.page))
        if i == 0:
            html = base_html(anim.page)
        images.append(out / f"state{i + 1}.png")
        anim.page.screenshot(path=str(images[-1]), type="png")
    duration = float(anim.duration)
    anim.close()
    return states, html, images, duration


def rebuild(b, base_url: str, root: Path, states: list[dict], html: str, images: list[Path], clip: Path,
            size: tuple[int, int], seconds: float, out: Path, focus: bool = True, cache: dict | None = None,
            per_element: bool = False) -> dict:
    """Write out/spec.json and out/index.html for `clip`. `out` must be inside `root`, which is being served.

    `cache`, when given, keeps each step order's constant-speed render between calls for the same page.
    With per_element=True every element that changes in a step is also timed on its own, from the
    part of the picture it occupies, so elements that arrive one after another keep their order.
    Returns what was read from the clip and how each step was timed.
    """
    out.mkdir(parents=True, exist_ok=True)
    page = out / "index.html"
    stills = [still(p) for p in images]
    seen = observe(clip, images, focus=focus)
    runs = seen["runs"]
    report = {"clip": Path(clip).name, "alignment": seen["alignment"], "order": [r["state"] + 1 for r in runs]}
    if len(runs) < 2:
        return {**report, "built": False}

    def render(**how):
        spec = spec_from_states(states, runs, size, seconds, **how)
        page.write_text(compile_page(spec, html), encoding="utf-8")
        return spec, page_frames(b, base_url, root, page, size, seconds)

    key = tuple(r["state"] for r in runs)
    cache = {} if cache is None else cache
    if key not in cache:                     # one constant-speed render per order of states
        calibration = calibration_timing(len(runs) - 1, seconds)
        cache[key] = (calibration, render(timing=calibration)[1])
    calibration, constant = cache[key]
    timing = fit_steps(seen["curves"], responses(state_distances(constant, stills, focus), runs, calibration, FPS))
    if per_element:
        _own_times(timing, states, runs, stills, size, aligned_frames(clip, images[0])[0], seen["fps"], constant, calibration)

    shifts = [0.0] * (len(runs) - 1)
    spec, frames = render(timing=timing, shifts=shifts)
    if None in timing:                       # steps the clip could not be measured on: defaults, start corrected
        for _ in range(2):
            new = retimed(shifts, runs, observe_frames(frames, stills, FPS, focus)["runs"])
            if new is None:
                break
            shifts = new
            spec, frames = render(timing=timing, shifts=shifts)
    spec.save(out / "spec.json")
    rebuilt = observe_frames(frames, stills, FPS, focus)
    report.update(built=True, elements=len(spec.elements), tracks=len(spec.tracks),
                  steps=[{"what": s.description, "start": s.start, "seconds": round(s.end - s.start, 3),
                          "ease": t["ease"] if t else None, "from_clip": t is not None, "misfit": t["error"] if t else None,
                          "own_times": {k: [v["start"], v["seconds"], v["ease"]] for k, v in (t or {}).get("elements", {}).items()}}
                         for s, t in zip(spec.shots, timing)],
                  rebuilt_order=[r["state"] + 1 for r in rebuilt["runs"]])
    (out / "report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    report["frames"] = frames                # for the caller to score; not written
    return report


def _own_times(timing: list, states: list[dict], runs: list[dict], stills: list, size: tuple[int, int],
               clip_frames: np.ndarray, clip_fps: float, constant: np.ndarray, calibration: list[dict]) -> None:
    """Adds to each fitted step the elements that can be timed on their own (timing[k]["elements"]).

    An element's own fit is kept when its part of the picture can be measured in both the clip and
    the constant-speed render, and it fits about as well as the step as a whole. A step where
    fewer than two elements qualify is left as it is: there is no order to recover.
    """
    diffs = [changed(states[a["state"]], states[b["state"]]) for a, b in zip(runs, runs[1:])]
    regions = element_regions(states, sorted({k for d in diffs for k in d}, key=int), size)
    for k, (step, diff) in enumerate(zip(timing, diffs)):
        if step is None:
            continue
        own = {}
        for key in diff:
            if key not in regions:
                continue
            curve = progress_curves(region_distances(clip_frames, stills, regions[key]), runs, clip_fps)[k]
            found = responses(region_distances(constant, stills, regions[key]), runs, calibration, FPS)[k]
            if curve is None or found is None:
                continue
            fitted = fit_step(curve, found)
            if fitted["error"] <= max(0.15, 1.5 * step["error"]):
                own[key] = fitted
        if len(own) >= 2:
            step["elements"] = own
