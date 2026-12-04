"""Can a stock video model draw usable UI motion? Prepare the cases, then generate candidates.

    python experiments/ui_motion/run.py prepare
        Renders, for every case in cases.json, the first frame, the last frame and the reference
        clip (the real page, frame by frame) into out/<case>/. Costs nothing.

    python experiments/ui_motion/run.py generate --canvas <id> --pad --credit-ceiling 24 --candidates 2
        Prints how many clips it would generate and the most they could cost, and stops.
    python experiments/ui_motion/run.py generate --canvas <id> --pad --credit-ceiling 24 --candidates 2 --yes
        Generates. Clips land in out/<case>/<settings>/. Clips that already exist are not made again.

Two backends:

    jimeng (default)   the dreamina-canvas command line, logged in beforehand; spends credits.
                       --canvas is the canvas (project) id, or set JIMENG_CANVAS. --credit-ceiling is
                       the most one clip may cost: a higher quote stops that clip before submitting.
                       --pad adds a 2 s blank white video as a reference, which on 2026-12-04 lowered
                       the quote of seedance_2.5_flash at 720p from 60 to 24 credits. It needs mode m2v,
                       where the frames are references named in the prompt, not hard frame slots.
    minimax            MiniMax H3 over its API; needs MINIMAX_API_KEY and is billed per second.
                       Prices below were read on the MiniMax price pages on 2026-12-04.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

from v2ui.browser import browser, open_anim, serve
from v2ui.jimeng import Jimeng, JimengError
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


def white_video() -> Path:
    """A 2 s blank white clip at the stage size, made once."""
    path = OUT / "white_2s.mp4"
    if not path.exists():
        OUT.mkdir(exist_ok=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                        f"color=c=white:s={SIZE[0]}x{SIZE[1]}:r=24:d=2", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                        str(path)], check=True)
    return path


def generate(a) -> int:
    jimeng = a.backend == "jimeng"
    model = a.model or ("seedance_2.5_flash" if jimeng else "MiniMax-H3-Lite")
    resolution = a.resolution or ("720p" if jimeng else "768P")
    settings = f"{model}_{resolution}" + (f"_{a.mode}{'_pad' if a.pad else ''}" if jimeng else "")
    todo = []
    for case in chosen(a.case):
        d = OUT / case["name"]
        if not (d / "first.png").exists():
            raise SystemExit("run `prepare` first")
        target = d / settings
        have = len(list(target.glob("*.mp4")))
        todo += [(case, d, target)] * max(0, a.candidates - have)
    seconds = len(todo) * SECONDS
    if jimeng:
        canvas = a.canvas or os.environ.get("JIMENG_CANVAS")
        if not canvas or not a.credit_ceiling:
            raise SystemExit("the jimeng backend needs --canvas (or JIMENG_CANVAS) and --credit-ceiling")
        cost = f"at most {len(todo) * a.credit_ceiling} credits ({a.credit_ceiling} a clip)"
    else:
        price = PRICES.get((model, resolution))
        cost = f"about CNY {seconds * price[0]:.2f} (or USD {seconds * price[1]:.2f} on the international platform)" \
            if price else "price not in this script: look it up"
    print(f"{len(todo)} clips of {SECONDS} s, {settings}: {cost}")
    if not a.yes:
        print("nothing sent. Add --yes to generate.")
        return 0
    if jimeng:
        provider = Jimeng(canvas, model=model, resolution=resolution, mode=a.mode, credit_ceiling=a.credit_ceiling,
                          pad_video=str(white_video()) if a.pad else None)
    else:
        provider = MiniMaxH3(model=model, resolution=resolution)
    failed = 0
    for case, d, target in todo:
        try:
            path = provider.generate(case["prompt"], [str(d / "first.png"), str(d / "last.png")], SECONDS, str(target))
            print(f"{case['name']}: {path}", flush=True)
        except (MiniMaxError, JimengError) as e:
            failed += 1
            print(f"{case['name']}: FAILED {e}", flush=True)
            if any(sign in str(e) for sign in ("1004", "1008", "MINIMAX_API_KEY", "auth login", "above the ceiling")):
                print("stopping: the key, the login, the balance or the ceiling needs attention")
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
    p.add_argument("--backend", default="jimeng", choices=["jimeng", "minimax"])
    p.add_argument("--model", help="default: seedance_2.5_flash (jimeng) or MiniMax-H3-Lite (minimax)")
    p.add_argument("--resolution", help="default: 720p (jimeng) or 768P (minimax)")
    p.add_argument("--canvas", help="jimeng: canvas (project) id; default $JIMENG_CANVAS")
    p.add_argument("--mode", default="m2v", choices=["m2v", "first_last_frame"], help="jimeng: how the frames are given")
    p.add_argument("--pad", action="store_true", help="jimeng, m2v only: add a 2 s blank white reference video")
    p.add_argument("--credit-ceiling", type=int, default=0, help="jimeng: the most credits one clip may cost")
    p.add_argument("--candidates", type=int, default=1, help="clips wanted per case, counting ones already there")
    p.add_argument("--yes", action="store_true", help="really generate (this spends money or credits)")
    p.set_defaults(fn=generate)
    a = ap.parse_args()
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
