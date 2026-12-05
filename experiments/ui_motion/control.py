"""What does the clip add? The same key states, with order and timing given in five ways.

    order only          the states in order, nothing about time: steps spread evenly, default durations and eases
    text, starts        the order and the start of each step as the prompt states it
    text, starts+durs   and the duration of each step as the prompt states it
    generated clip      the chain reads order, start, duration and ease from a generated clip
    real recording      the chain reads them from the real page's own recording (a perfect clip)

    python experiments/ui_motion/control.py
        Builds and scores the three text conditions for every case; takes the two clip conditions
        from rebuild_results.json (run rebuild.py first). Writes control_results.json.

How to read the result. The real pages were written from the same timings the prompts state, so
"text" here means a user who already knows the order and the moments and says them; it wins by
construction wherever the prompt's numbers are the page's numbers. The comparison shows how much
of that a generated clip keeps, and what the clip adds that the text does not give (the ease, and
durations the prompt only rounds). It does not show whether a clip helps a person who cannot say
what they want: that needs people, not this script.
"""
from __future__ import annotations

import json
import sys

import numpy as np

from flow import STATES as FLOW_STATES
from rebuild import RESULTS, score
from run import HERE, OUT, PAGE, SIZE, SPEC
from v2ui.browser import browser, serve
from v2ui.build import DEFAULTS, compile_page, spec_from_states
from v2ui.chain import capture_states, page_frames

# What the prompts say. Starts and durations in seconds; the order as indices into the key states.
TEXT = {
    "hero": {"starts": [1.0], "seconds": [1.0]}, "modal": {"starts": [1.0], "seconds": [0.5]},
    "drawer": {"starts": [1.0], "seconds": [0.5]}, "tabs": {"starts": [1.0], "seconds": [0.5]},
    "toast": {"starts": [1.0], "seconds": [0.5]}, "accordion": {"starts": [1.0], "seconds": [0.5]},
    "swap": {"starts": [1.0], "seconds": [0.5]}, "progress": {"starts": [1.0], "seconds": [1.5]},
    # The flow prompt gives five steps; its fourth (dialog out, then the row goes) is two changes of
    # state, the second taken to follow the first after the half second the prompt gives a step.
    "flow": {"order": [0, 1, 0, 2, 0, 3, 4], "starts": [1.0, 3.0, 4.5, 6.5, 7.0, 8.5], "seconds": [0.5] * 6},
}
TIMES = {"flow": [t for _, t in FLOW_STATES]}


def conditions(name: str, seconds: float) -> dict[str, list[dict]]:
    text = TEXT[name]
    n = len(text["starts"])
    slot, typical = seconds / n, DEFAULTS["move"][0]
    return {
        "order only": [{"start": round(k * slot + (slot - typical) / 2, 3)} for k in range(n)],
        "text, starts": [{"start": s} for s in text["starts"]],
        "text, starts+durs": [{"start": s, "seconds": d} for s, d in zip(text["starts"], text["seconds"])],
    }


def main() -> int:
    clips = json.loads(RESULTS.read_text(encoding="utf-8"))
    rows = []
    with serve(HERE) as base, browser() as b:
        for name in [c["name"] for c in SPEC["cases"]] + ["flow"]:
            d = OUT / name / "control"
            query = f"case={name}"
            times = TIMES.get(name, [0.0, float(SPEC["seconds"])])
            states, html, _, seconds = capture_states(b, base, HERE, PAGE, SIZE, times, d / "states", query)
            truth = page_frames(b, base, HERE, PAGE, SIZE, seconds, query)
            order = TEXT[name].get("order", [0, 1])
            runs = [{"state": s, "start": 0.0, "end": 0.0} for s in order]      # times are not used: timing is given
            for label, timing in conditions(name, seconds).items():
                spec = spec_from_states(states, runs, SIZE, seconds, timing=timing)
                page = d / (label.replace(", ", "_").replace(" ", "_").replace("+", "_") + ".html")
                page.write_text(compile_page(spec, html), encoding="utf-8")
                row = {"case": name, "condition": label, "starts": [s.start for s in spec.shots],
                       "seconds": [round(s.end - s.start, 3) for s in spec.shots],
                       **score(page_frames(b, base, HERE, page, SIZE, seconds), truth)}
                rows.append(row)
                print(f"{name:10s} {label:18s} timing {row['timing']:.3f}  mean {row['mean_diff']}  over5 {row['frames_over_5']}", flush=True)
            for r in clips:
                if r["case"] == name and r.get("built"):
                    label = "real recording" if r["input"] == "real" else "generated clip"
                    rows.append({"case": name, "condition": label, "clip": r["clip"], "model": r["input"],
                                 "starts": [s["start"] for s in r["steps"]], "seconds": [s["seconds"] for s in r["steps"]],
                                 **{k: r[k] for k in ("mean_diff", "max_diff", "frames_over_5", "frames", "timing")}})
    (HERE / "control_results.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    print()
    for label in ("order only", "text, starts", "text, starts+durs", "generated clip", "real recording"):
        sel = [r for r in rows if r["condition"] == label]
        per_case = {}
        for r in sel:
            per_case.setdefault(r["case"], []).append(r["timing"])
        means = [np.mean(v) for v in per_case.values()]          # every case counts once
        print(f"{label:18s} {len(sel):3d} results  timing, mean over cases {np.mean(means):.3f}  "
              f"mean diff {np.mean([r['mean_diff'] for r in sel]):.2f}  "
              f"frames over 5: {sum(r['frames_over_5'] for r in sel)} of {sum(r['frames'] for r in sel)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
