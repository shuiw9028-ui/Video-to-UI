"""Can the duration of a transition be taken from a clip? Three ways of setting it, on all the data.

    default   the chain as it was: duration and easing are fixed defaults, only the starts follow the clip
    fitted    start, duration and easing of each step are fitted to the clip (v2ui/fit.py)
    shrunk    fitted, then the duration divided by how much generated clips run long (learned from
              the other cases), keeping the start

    python experiments/ui_motion/durations.py fit [--cases hero modal ...]
        default and fitted, for every input of the named cases (all nine when none is named: the
        eight single transitions and `flow`). One JSON per input in out/durations/. Resumable.
    python experiments/ui_motion/durations.py shrink [--cases ...]
        shrunk, for the generated inputs; needs `fit` to have run for every case.
    python experiments/ui_motion/durations.py report
        Collects everything into durations_results.json next to this file and prints the summary.

Inputs are each case's own recording (a perfect clip, to test the method) and the generated clips.
The real page is used only to score: its frames, and the true durations written down below.
Clips are compared with the states only where the states differ from one another (focus=True).
"""
from __future__ import annotations

import argparse
import io
import json
import sys

import numpy as np
from PIL import Image

from flow import STATES as FLOW_STATES
from run import HERE, OUT, PAGE, SIZE, SPEC
from v2ui import metrics
from v2ui.browser import browser, open_anim, serve
from v2ui.build import compile_page, retimed, spec_from_states
from v2ui.fit import calibration_timing, fit_steps, responses
from v2ui.observe import halve, observe, observe_frames, state_distances
from v2ui.snapshot import base_html, read_state

FPS = 24
WORK = OUT / "durations"
# True seconds of each step, from cases.html: the longest motion of the step, staggers included.
TRUE = {"hero": [0.96], "modal": [0.40], "drawer": [0.45], "tabs": [0.45], "toast": [0.50], "accordion": [0.40],
        "swap": [0.60], "progress": [1.70], "flow": [0.45, 0.35, 0.40, 0.25, 0.40, 0.50]}
# The ease of each step's main motion in cases.html, for reading the fitted eases against.
TRUE_EASE = {"hero": ["power3.out, staggered"], "modal": ["back.out(1.4)"], "drawer": ["power3.out"],
             "tabs": ["power2.inOut, then a fade"], "toast": ["back.out(1.6)"], "accordion": ["power2.inOut"],
             "swap": ["power2.inOut"], "progress": ["none, then a pop"],
             "flow": ["power3.out", "power2.in", "back.out(1.4)", "power1.in", "power2.inOut", "back.out(1.6)"]}
TIMES = {"flow": [t for _, t in FLOW_STATES]}
SECONDS = {"flow": 10}
IMAGES = {"flow": [name for name, _ in FLOW_STATES]}


def capture(b, base: str, html, seconds: float, query: str = "") -> np.ndarray:
    """A page's frames at 640x360, straight from the browser at half scale: no video in between."""
    anim = open_anim(b, html, base, HERE, SIZE, query="external=1" + (f"&{query}" if query else ""), scale=0.5)
    frames = []
    for i in range(round(seconds * FPS)):
        anim.seek(i / FPS)
        frames.append(np.asarray(Image.open(io.BytesIO(anim.page.screenshot(type="jpeg", quality=92))).convert("RGB")))
    anim.close()
    return np.stack(frames)


def score(built: np.ndarray, truth: np.ndarray) -> dict:
    n = min(len(built), len(truth))
    per_frame = np.abs(built[:n] - truth[:n]).mean(axis=(1, 2, 3))
    return {"mean_diff": round(float(per_frame.mean()), 2), "frames_over_5": int((per_frame > 5).sum()),
            "timing": metrics.timing(truth[:n].astype(np.uint8), built[:n].astype(np.uint8), FPS)["correlation"]}


class Case:
    """One case opened once: its key states, its real frames, and the tools to rebuild and measure."""

    def __init__(self, b, base: str, name: str):
        self.b, self.base, self.name = b, base, name
        self.seconds = SECONDS.get(name, SPEC["seconds"])
        self.times = TIMES.get(name, [0.0, float(self.seconds)])
        self.dir = OUT / name
        self.images = [self.dir / f for f in IMAGES.get(name, ["first.png", "last.png"])]
        anim = open_anim(b, PAGE, base, HERE, SIZE, query=f"external=1&case={name}")
        self.states = []
        for i, t in enumerate(self.times):
            anim.seek(t)
            self.states.append(read_state(anim.page))
            if i == 0:
                self.html = base_html(anim.page)
        anim.close()
        self.truth = halve(capture(b, base, PAGE, self.seconds, f"case={name}"))
        self.stills = [self.truth[min(len(self.truth) - 1, round(t * FPS))] for t in self.times]
        self.page = WORK / f"_{name}.html"

        self._responses: dict[tuple, list] = {}

    def render(self, runs: list[dict], **how):
        """Build the page for `runs` with the given shifts or timing; its spec, frames and what it shows."""
        spec = spec_from_states(self.states, runs, SIZE, self.seconds, **how)
        self.page.write_text(compile_page(spec, self.html), encoding="utf-8")
        frames = halve(capture(self.b, self.base, self.page, self.seconds))
        return spec, frames, observe_frames(frames, self.stills, FPS, focus=True)

    def result(self, spec, frames, rebuilt, timing=None) -> dict:
        return {"starts": [s.start for s in spec.shots], "seconds": [round(s.end - s.start, 3) for s in spec.shots],
                "eases": [t and t["ease"] for t in timing] if timing else None,
                "misfit": [t and t["error"] for t in timing] if timing else None,
                "rebuilt_order": [r["state"] + 1 for r in rebuilt["runs"]], **score(frames, self.truth)}

    def default(self, seen: dict, rounds: int = 3) -> dict:
        """Fixed durations and eases; only the starts are corrected, by rendering and comparing."""
        shifts = [0.0] * (len(seen["runs"]) - 1)
        for i in range(rounds):
            spec, frames, rebuilt = self.render(seen["runs"], shifts=shifts)
            new = retimed(shifts, seen["runs"], rebuilt["runs"]) if i < rounds - 1 else None
            if new is None:
                break
            shifts = new
        return self.result(spec, frames, rebuilt)

    def response(self, runs: list[dict]) -> list:
        """The picture's response to each step of this order of states, from one constant-speed render."""
        key = tuple(r["state"] for r in runs)
        if key not in self._responses:
            timing = calibration_timing(len(runs) - 1, self.seconds)
            _, frames, _ = self.render(runs, timing=timing)
            self._responses[key] = responses(state_distances(frames, self.stills, focus=True), runs, timing, FPS)
        return self._responses[key]

    def fitted(self, seen: dict, shrink: float = 1.0, timing=None) -> tuple[dict, list]:
        """Start, duration and ease of every step fitted to the clip, then rendered once to score."""
        timing = timing or fit_steps(seen["curves"], self.response(seen["runs"]))
        used = [t and {**t, "seconds": round(max(0.08, t["seconds"] / shrink), 3)} for t in timing]
        spec, frames, rebuilt = self.render(seen["runs"], timing=used)
        return self.result(spec, frames, rebuilt, used), timing

    def inputs(self):
        clips = sorted(c for c in self.dir.glob("*/*.mp4") if c.parent.name.startswith("seedance"))
        return [("real", self.dir / "reference.mp4")] + [(c.parent.name, c) for c in clips]


def names(a) -> list[str]:
    return a.cases or [c["name"] for c in SPEC["cases"]] + ["flow"]


def cmd_fit(a) -> int:
    WORK.mkdir(parents=True, exist_ok=True)
    with serve(HERE) as base, browser() as b:
        for name in names(a):
            case = Case(b, base, name)
            for i, (kind, clip) in enumerate(case.inputs()):
                out = WORK / f"{name}__{i}.json"
                if out.exists():
                    continue
                seen = observe(clip, case.images, focus=True)
                row = {"case": name, "input": kind, "clip": clip.name, "order": [r["state"] + 1 for r in seen["runs"]]}
                if len(seen["runs"]) - 1 == len(TRUE[name]):
                    row["default"] = case.default(seen)
                    row["fitted"], row["timing"] = case.fitted(seen)
                    if None in row["timing"]:          # a step could not be measured: the chain falls back to the defaults
                        row["fitted"] = {**row["default"], "fallback": True}
                out.write_text(json.dumps(row, indent=1), encoding="utf-8")
                d, f = row.get("default"), row.get("fitted")
                print(f"{name:10s} {kind[:28]:28s} "
                      + (f"default {d['seconds']} t={d['timing']} | fitted {f['seconds']} {f['eases']} t={f['timing']}"
                         if f else "not built"), flush=True)
    return 0


def rows() -> list[dict]:
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(WORK.glob("*__*.json"))]


def stretch(all_rows: list[dict], leave_out: str) -> float:
    """How many times too long generated clips run: median fitted/true over the other cases' clips."""
    ratios = [s / t for r in all_rows if r["case"] != leave_out and r["input"] != "real" and "fitted" in r
              for s, t in zip(r["fitted"]["seconds"], TRUE[r["case"]])]
    return round(float(np.median(ratios)), 3)


def cmd_shrink(a) -> int:
    done = rows()
    with serve(HERE) as base, browser() as b:
        for name in names(a):
            k = stretch(done, name)
            case = Case(b, base, name)
            for i, (kind, clip) in enumerate(case.inputs()):
                out = WORK / f"{name}__{i}.json"
                row = json.loads(out.read_text(encoding="utf-8"))
                if kind == "real" or "fitted" not in row or "shrunk" in row or None in row["timing"]:
                    continue
                seen = observe(clip, case.images, focus=True)
                shrunk, _ = case.fitted(seen, shrink=k, timing=row["timing"])
                row["shrunk"] = {"stretch": k, **shrunk}
                out.write_text(json.dumps(row, indent=1), encoding="utf-8")
                print(f"{name:10s} {kind[:28]:28s} /{k}: {row['shrunk']['seconds']} t={row['shrunk']['timing']}", flush=True)
    return 0


def cmd_report(a) -> int:
    done = rows()
    (HERE / "durations_results.json").write_text(json.dumps(done, indent=1), encoding="utf-8")
    for group, pick in (("real recording", lambda r: r["input"] == "real"), ("generated clips", lambda r: r["input"] != "real")):
        sel = [r for r in done if pick(r) and "fitted" in r]
        print(f"\n{group}: {len(sel)} inputs")
        for way in ("default", "fitted", "shrunk"):
            have = [r for r in sel if way in r]
            if not have:
                continue
            ratio = [s / t for r in have for s, t in zip(r[way]["seconds"], TRUE[r["case"]])]
            err = [abs(s - t) for r in have for s, t in zip(r[way]["seconds"], TRUE[r["case"]])]
            print(f"  {way:8s} duration/true median {np.median(ratio):.2f}  abs error mean {np.mean(err):.2f} s  "
                  f"timing mean {np.mean([r[way]['timing'] for r in have]):.3f}  "
                  f"mean diff {np.mean([r[way]['mean_diff'] for r in have]):.2f}  "
                  f"frames over 5: {sum(r[way]['frames_over_5'] for r in have)}")
    print(f"\n{len(done)} inputs, wrote {HERE / 'durations_results.json'}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, fn in (("fit", cmd_fit), ("shrink", cmd_shrink), ("report", cmd_report)):
        p = sub.add_parser(name)
        p.add_argument("--cases", nargs="*")
        p.set_defaults(fn=fn)
    a = ap.parse_args()
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
