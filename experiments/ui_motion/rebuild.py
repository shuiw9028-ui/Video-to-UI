"""The current chain (v2ui/chain.py) on all the data, scored against the real pages.

    python experiments/ui_motion/rebuild.py [--cases hero modal ...]
        For each case (the eight single transitions and `flow`), builds a page from its key states
        and each input clip: the case's own recording and every generated clip. Writes
        out/<case>/rebuilt/<n>/ (spec.json, index.html, report.json) and rebuild_results.json next
        to this file. Cases already in rebuild_results.json are kept unless named.

The real page supplies the key states (as any source page would) and, separately, the frames the
result is scored against. Its timeline is not used to build.
"""
from __future__ import annotations

import argparse
import json
import sys

import numpy as np

from flow import STATES as FLOW_STATES
from run import HERE, OUT, PAGE, SIZE, SPEC
from v2ui import metrics
from v2ui.browser import browser, serve
from v2ui.chain import FPS, capture_states, page_frames, rebuild

TIMES = {"flow": [t for _, t in FLOW_STATES]}
RESULTS = HERE / "rebuild_results.json"


def score(built: np.ndarray, truth: np.ndarray) -> dict:
    n = min(len(built), len(truth))
    per_frame = np.abs(built[:n] - truth[:n]).mean(axis=(1, 2, 3))
    return {"mean_diff": round(float(per_frame.mean()), 2), "max_diff": round(float(per_frame.max()), 2),
            "frames_over_5": int((per_frame > 5).sum()), "frames": n,
            "timing": metrics.timing(truth[:n].astype(np.uint8), built[:n].astype(np.uint8), FPS)["correlation"]}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cases", nargs="*")
    ap.add_argument("--per-element", action="store_true", help="also time each element on its own; results go to rebuild_results_per_element.json")
    a = ap.parse_args()
    names = a.cases or [c["name"] for c in SPEC["cases"]] + ["flow"]
    target = HERE / "rebuild_results_per_element.json" if a.per_element else RESULTS
    sub = "rebuilt_per_element" if a.per_element else "rebuilt"
    kept = [r for r in json.loads(target.read_text(encoding="utf-8"))] if target.exists() else []
    results = [r for r in kept if r["case"] not in names]
    with serve(HERE) as base, browser() as b:
        for name in names:
            d = OUT / name
            query = f"case={name}"
            times = TIMES.get(name, [0.0, float(SPEC["seconds"])])
            states, html, images, seconds = capture_states(b, base, HERE, PAGE, SIZE, times, d / sub / "states", query)
            truth = page_frames(b, base, HERE, PAGE, SIZE, seconds, query)
            clips = sorted(c for c in d.glob("*/*.mp4") if c.parent.name.startswith("seedance"))
            cache: dict = {}
            for i, (kind, clip) in enumerate([("real", d / "reference.mp4")] + [(c.parent.name, c) for c in clips]):
                r = rebuild(b, base, HERE, states, html, images, clip, SIZE, seconds, d / sub / str(i), cache=cache,
                            per_element=a.per_element)
                frames = r.pop("frames", None)
                row = {"case": name, "input": kind, **r, **(score(frames, truth) if frames is not None else {})}
                results.append(row)
                steps = "  ".join(f"{s['start']:.2f}+{s['seconds']:.2f} {s['ease']}" + (f" ({len(s['own_times'])} own)" if s["own_times"] else "")
                                  for s in row.get("steps", []))
                print(f"{name:10s} {kind[:30]:30s} order {row['order']}  {steps}  "
                      f"timing {row.get('timing')}  mean {row.get('mean_diff')}  over5 {row.get('frames_over_5')}", flush=True)
            target.write_text(json.dumps(results, indent=1), encoding="utf-8")
    for label, pick in (("real recording", lambda r: r["input"] == "real"), ("generated clips", lambda r: r["input"] != "real")):
        sel = [r for r in results if pick(r) and r.get("built")]
        if sel:
            print(f"{label}: {len(sel)} built, timing mean {np.mean([r['timing'] for r in sel]):.3f}, "
                  f"mean diff {np.mean([r['mean_diff'] for r in sel]):.2f}, "
                  f"frames over 5: {sum(r['frames_over_5'] for r in sel)} of {sum(r['frames'] for r in sel)}")
    print(f"{len(results)} inputs, wrote {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
