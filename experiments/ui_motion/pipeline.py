"""First version of the chain, kept to reproduce docs/experiments/chain.md: default durations and eases.
The current chain is v2ui/chain.py (`v2ui build`); rebuild.py runs it on all the data.

The whole chain on the five-step flow: key states + a generated clip -> motion spec -> page -> check.

    python experiments/ui_motion/pipeline.py
        Needs out/flow/ from `flow.py prepare` and one generated clip from `flow.py generate --yes`.
        Writes out/flow/pipeline/: states.json, base.html, observed.json, spec.json, index.html,
        rebuilt.mp4 and report.json, and prints the comparison with the real page.

What goes in, and what does not:

    in    the page in its five key states (a snapshot of each: where every element is)
    in    the generated clip (only its order of states and the moments they change)
    out   the real page's timeline. It is used at the end, to check the result, and nowhere else.

Every generated clip under out/flow/ is run. For comparison the same chain is also run with the
real page's own recording in place of a generated clip: what the chain gives when the clip is perfect.
"""
from __future__ import annotations

import json
import sys

import numpy as np

from flow import SECONDS, STATES
from run import HERE, OUT, PAGE, SIZE
from v2ui import metrics
from v2ui.browser import browser, open_anim, serve
from v2ui.build import compile_page, retimed, spec_from_states
from v2ui.observe import observe
from v2ui.render import render
from v2ui.snapshot import base_html, read_state
from v2ui.video import all_frames

FLOW = OUT / "flow"
WORK = FLOW / "pipeline"
# The real page's transitions (start, seconds), from cases.html. Only used to check the result.
TRUTH = [("drawer in", 1.0, 0.45), ("drawer out", 3.0, 0.35), ("dialog in", 4.5, 0.40),
         ("dialog out", 6.5, 0.25), ("row removed", 6.8, 0.40), ("toast in", 8.5, 0.50)]


def snapshots() -> tuple[list[dict], str]:
    """Each key state's element properties, and the document in its first state."""
    states, html = [], ""
    with serve(HERE) as base, browser() as b:
        anim = open_anim(b, PAGE, base, HERE, SIZE, query="external=1&case=flow")
        for i, (_, t) in enumerate(STATES):
            anim.seek(t)
            states.append(read_state(anim.page))
            if i == 0:
                html = base_html(anim.page)
        anim.close()
    return states, html


ROUNDS = 3      # the first build plus two corrections of the timing


def score(d, images) -> tuple[dict, list[dict]]:
    """The rebuilt page against the real one, and the states the rebuilt page passes through."""
    small = (320, 180)
    truth, built = all_frames(FLOW / "reference.mp4", small), all_frames(d / "rebuilt.mp4", small)
    n = min(len(truth), len(built))
    per_frame = np.abs(truth[:n].astype(np.int16) - built[:n].astype(np.int16)).mean(axis=(1, 2, 3))
    return ({"mean_diff": round(float(per_frame.mean()), 2), "max_diff": round(float(per_frame.max()), 2),
             "frames_over_5": int((per_frame > 5).sum()), "frames": n,
             "timing": metrics.timing(truth[:n], built[:n], 24)["correlation"]},
            observe(d / "rebuilt.mp4", images)["runs"])


def rebuild(states, html, clip, tag: str) -> dict:
    """Observe `clip`; write the spec and the page; render it, correct the timing, and repeat."""
    images = [FLOW / name for name, _ in STATES]
    seen = observe(clip, images)
    d = WORK / tag
    d.mkdir(parents=True, exist_ok=True)
    (d / "observed.json").write_text(json.dumps({k: v for k, v in seen.items() if k != "curves"}, indent=1), encoding="utf-8")
    shifts, rounds = None, []
    for i in range(ROUNDS):
        spec = spec_from_states(states, seen["runs"], SIZE, SECONDS, shifts=shifts)
        spec.save(d / "spec.json")
        (d / "index.html").write_text(compile_page(spec, html), encoding="utf-8")
        render(d / "index.html", d / "rebuilt.mp4", size=SIZE)
        against_real, runs = score(d, images)
        rounds.append({"round": i + 1,
                       "transitions": [{"what": s.description, "start": s.start, "seconds": round(s.end - s.start, 3)}
                                       for s in spec.shots],
                       "page_vs_real": against_real, "rebuilt_states_in_order": [r["state"] + 1 for r in runs]})
        shifts = retimed(shifts or [0.0] * (len(seen["runs"]) - 1), seen["runs"], runs)
        if shifts is None:
            break
    return {"clip": str(clip.name), "alignment": seen["alignment"],
            "states_in_order": [r["state"] + 1 for r in seen["runs"]],
            "switches": [r["start"] for r in seen["runs"][1:]],
            "tracks": len(spec.tracks), "elements": len(spec.elements), "rounds": rounds}


def main() -> int:
    clips = sorted(FLOW.glob("*/*.mp4"))
    clips = [c for c in clips if c.parent.name != "pipeline" and "pipeline" not in c.parts]
    if not clips:
        raise SystemExit("no generated clip: run `flow.py generate --yes` first")
    WORK.mkdir(parents=True, exist_ok=True)
    states, html = snapshots()
    (WORK / "states.json").write_text(json.dumps(states, indent=1), encoding="utf-8")
    (WORK / "base.html").write_text(html, encoding="utf-8")

    report = {"truth": [{"what": w, "start": s, "seconds": d} for w, s, d in TRUTH],
              "from_real_recording": rebuild(states, html, FLOW / "reference.mp4", "real"),
              "from_generated_clips": [rebuild(states, html, clip, f"generated_{i + 1}") for i, clip in enumerate(clips)]}
    (WORK / "report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")

    print("real page:      " + ", ".join(f"{w} {s}+{d}" for w, s, d in TRUTH))
    results = [("real recording", report["from_real_recording"])]
    results += [(f"generated clip {i + 1}", r) for i, r in enumerate(report["from_generated_clips"])]
    for name, r in results:
        print()
        print(f"{name} ({r['clip']}, alignment {r['alignment']})")
        print(f"  states in order {r['states_in_order']}, switches at {r['switches']}")
        print(f"  spec: {r['elements']} elements, {r['tracks']} tracks")
        for rnd in r["rounds"]:
            starts = "  ".join(f"{t['start']:.2f}" for t in rnd["transitions"])
            print(f"  round {rnd['round']}: starts {starts} | against the real page {rnd['page_vs_real']} "
                  f"| states {rnd['rebuilt_states_in_order']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
