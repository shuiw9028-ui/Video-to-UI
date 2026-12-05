"""First version of the chain, kept to reproduce docs/experiments/chain.md: default durations and eases.
The current chain is v2ui/chain.py (`v2ui build`); rebuild.py runs it on all the data.

The chain on every single-transition case: two key states + a generated clip -> spec -> page -> check.

    python experiments/ui_motion/chain_cases.py
        For every clip under out/<case>/<settings>/ of the eight single-transition cases, and for
        each case's own recording, builds the page from the first and the last state and the clip,
        and compares it with the real page. Writes chain_results.json next to this file.

The two key states are the page at 0 s and at 4 s. Nothing else of the real page is used to build;
its recording is used at the end to check, and as the "perfect clip" input for comparison.

What the comparison can and cannot show: with only two states the content of both ends is right by
construction, so the numbers are about the path in between. A case whose real motion is not a
straight change between the two states (elements arriving one after another, an overshoot, a
cross-fade in two parts) will differ there however good the clip is.
"""
from __future__ import annotations

import json
import sys

import numpy as np

from run import HERE, OUT, PAGE, SECONDS, SIZE, SPEC
from v2ui import metrics
from v2ui.browser import browser, open_anim, serve
from v2ui.build import compile_page, retimed, spec_from_states
from v2ui.observe import observe
from v2ui.render import render
from v2ui.snapshot import base_html, read_state
from v2ui.video import all_frames

ROUNDS = 3
SMALL = (320, 180)


def snapshots(b, base: str, case: str):
    anim = open_anim(b, PAGE, base, HERE, SIZE, query=f"external=1&case={case}")
    anim.seek(0)
    first = read_state(anim.page)
    html = base_html(anim.page)
    anim.seek(SECONDS)
    last = read_state(anim.page)
    anim.close()
    return [first, last], html


def chain(states, html, clip, case_dir, work) -> dict:
    images = [case_dir / "first.png", case_dir / "last.png"]
    seen = observe(clip, images)
    order = [r["state"] + 1 for r in seen["runs"]]
    row = {"order": order, "switch": [r["start"] for r in seen["runs"][1:]], "alignment": seen["alignment"]}
    if order != [1, 2]:
        return {**row, "built": False}                 # the clip does not simply go from the first state to the last
    work.mkdir(parents=True, exist_ok=True)
    truth = all_frames(case_dir / "reference.mp4", SMALL)
    shifts = None
    for _ in range(ROUNDS):
        spec = spec_from_states(states, seen["runs"], SIZE, SECONDS, shifts=shifts)
        spec.save(work / "spec.json")
        (work / "index.html").write_text(compile_page(spec, html), encoding="utf-8")
        render(work / "index.html", work / "rebuilt.mp4", size=SIZE)
        runs = observe(work / "rebuilt.mp4", images)["runs"]
        shifts = retimed(shifts or [0.0] * (len(seen["runs"]) - 1), seen["runs"], runs)
        if shifts is None:
            break
    built = all_frames(work / "rebuilt.mp4", SMALL)
    n = min(len(truth), len(built))
    per_frame = np.abs(truth[:n].astype(np.int16) - built[:n].astype(np.int16)).mean(axis=(1, 2, 3))
    return {**row, "built": True, "tracks": len(spec.tracks), "elements": len(spec.elements),
            "start": spec.shots[0].start if spec.shots else None,
            "seconds": round(spec.shots[0].end - spec.shots[0].start, 3) if spec.shots else None,
            "mean_diff": round(float(per_frame.mean()), 2), "max_diff": round(float(per_frame.max()), 2),
            "frames_over_5": int((per_frame > 5).sum()),
            "timing": metrics.timing(truth[:n], built[:n], 24)["correlation"]}


def main() -> int:
    results = []
    with serve(HERE) as base, browser() as b:
        prepared = {c["name"]: snapshots(b, base, c["name"]) for c in SPEC["cases"]}
    for case in SPEC["cases"]:
        name = case["name"]
        case_dir = OUT / name
        states, html = prepared[name]
        inputs = [("real recording", case_dir / "reference.mp4")]
        inputs += [(clip.parent.name, clip) for clip in sorted(case_dir.glob("*/*.mp4")) if clip.parent.name != "chain"]
        for i, (settings, clip) in enumerate(inputs):
            row = {"case": name, "input": settings, "clip": clip.name, **chain(states, html, clip, case_dir, case_dir / "chain" / f"{i}")}
            results.append(row)
            tail = (f"start {row['start']} takes {row['seconds']}  tracks {row['tracks']}  mean {row['mean_diff']} "
                    f"max {row['max_diff']}  over5 {row['frames_over_5']}  timing {row['timing']}") if row["built"] else "not built"
            print(f"{name:10s} {settings:36s} order {row['order']}  switch {row['switch']}  {tail}", flush=True)
    (HERE / "chain_results.json").write_text(json.dumps(results, indent=1), encoding="utf-8")
    print(f"{len(results)} inputs, wrote {HERE / 'chain_results.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
