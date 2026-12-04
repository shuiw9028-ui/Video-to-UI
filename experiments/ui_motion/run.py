"""Can a stock video model draw usable UI motion? Prepare the cases, then generate candidates.

    python experiments/ui_motion/run.py prepare
        Renders, for every case in cases.json, the first frame, the last frame and the reference
        clip (the real page, frame by frame) into out/<case>/. Costs nothing.

    python experiments/ui_motion/run.py generate --model MiniMax-H3-Lite --candidates 2
        Prints what it would send and what it would cost, and stops.
    python experiments/ui_motion/run.py generate --model MiniMax-H3-Lite --candidates 2 --yes
        Sends the requests. Needs MINIMAX_API_KEY. Clips land in out/<case>/<model>_<resolution>/.
        Clips that already exist are not generated again.

Prices are per output second, as read on the MiniMax price pages on 2026-12-04. Check them before
a large run: the script cannot see your bill.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from v2ui.browser import browser, open_anim, serve
from v2ui.minimax import MiniMaxError, MiniMaxH3
from v2ui.render import render

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
SPEC = json.loads((HERE / "cases.json").read_text(encoding="utf-8"))
PAGE = HERE / SPEC["page"]
SIZE = tuple(SPEC["stage"])
SECONDS = SPEC["seconds"]

# (model, resolution) -> (CNY per second on api.minimax.cn, USD per second on api.minimax.io)
PRICES = {
    ("MiniMax-H3", "2K"): (0.80, 0.13), ("MiniMax-H3", "768P"): (0.50, 0.08),
    ("MiniMax-H3-Highspeed", "768P"): (0.40, 0.06), ("MiniMax-H3-Highspeed", "480P"): (0.26, 0.04),
    ("MiniMax-H3-Lite", "768P"): (0.26, 0.04), ("MiniMax-H3-Lite", "480P"): (0.16, 0.025),
}


def chosen(names: list[str] | None) -> list[dict]:
    cases = [c for c in SPEC["cases"] if not names or c["name"] in names]
    if not cases:
        raise SystemExit(f"no such case; choose from {[c['name'] for c in SPEC['cases']]}")
    return cases


def prepare(a) -> int:
    with serve(HERE) as base, browser() as b:
        for case in chosen(a.case):
            d = OUT / case["name"]
            d.mkdir(parents=True, exist_ok=True)
            anim = open_anim(b, PAGE, base, HERE, SIZE, query=f"external=1&case={case['name']}")
            anim.shot_png(0, d / "first.png")
            anim.shot_png(SECONDS, d / "last.png")
            errors = anim.errors
            anim.close()
            if errors:
                raise SystemExit(f"{case['name']}: page errors {errors[:2]}")
            print(f"{case['name']}: first.png, last.png", flush=True)
    for case in chosen(a.case):
        info = render(PAGE, OUT / case["name"] / "reference.mp4", size=SIZE, query=f"case={case['name']}")
        print(f"{case['name']}: reference.mp4, {info['frames']} frames")
    return 0


def generate(a) -> int:
    cases = chosen(a.case)
    todo = []
    for case in cases:
        d = OUT / case["name"]
        if not (d / "first.png").exists():
            raise SystemExit("run `prepare` first")
        target = d / f"{a.model}_{a.resolution}"
        have = len(list(target.glob("*.mp4")))
        todo += [(case, d, target)] * max(0, a.candidates - have)
    seconds = len(todo) * SECONDS
    price = PRICES.get((a.model, a.resolution))
    cost = f"about CNY {seconds * price[0]:.2f} (or USD {seconds * price[1]:.2f} on the international platform)" \
        if price else "price not in this script: look it up"
    print(f"{len(todo)} clips of {SECONDS} s with {a.model} at {a.resolution}: {seconds} s, {cost}")
    if not a.yes:
        print("nothing sent. Add --yes to generate.")
        return 0
    provider = MiniMaxH3(model=a.model, resolution=a.resolution)
    failed = 0
    for case, d, target in todo:
        try:
            path = provider.generate(case["prompt"], [str(d / "first.png"), str(d / "last.png")], SECONDS, str(target))
            print(f"{case['name']}: {path}", flush=True)
        except MiniMaxError as e:
            failed += 1
            print(f"{case['name']}: FAILED {e}", flush=True)
            if "1004" in str(e) or "1008" in str(e) or "MINIMAX_API_KEY" in str(e):
                print("stopping: the key or the balance needs attention")
                return 1
    return 1 if failed else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("--case", nargs="*")
    p.set_defaults(fn=prepare)
    p = sub.add_parser("generate")
    p.add_argument("--case", nargs="*")
    p.add_argument("--model", default="MiniMax-H3-Lite")
    p.add_argument("--resolution", default="768P", choices=["480P", "768P", "2K"])
    p.add_argument("--candidates", type=int, default=1, help="clips wanted per case, counting ones already there")
    p.add_argument("--yes", action="store_true", help="really send the requests (this costs money)")
    p.set_defaults(fn=generate)
    a = ap.parse_args()
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
