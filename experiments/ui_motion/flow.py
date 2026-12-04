"""One long clip for a whole flow: five UI transitions in 10 s, with the key states as references.

A generated clip does not start on exactly the frame it was given, so short clips cannot be joined
end to end. This asks for the whole flow in one clip instead: the page at each key state is given
as a reference image and the prompt says in which order, and when, the clip passes through them.

    python experiments/ui_motion/flow.py prepare
        Renders the key states and the reference clip of the `flow` case into out/flow/. Free.
    python experiments/ui_motion/flow.py generate --canvas <id> --pad --credit-ceiling 60
        Saves the node on the canvas and prints the quote. Nothing is generated.
    python experiments/ui_motion/flow.py generate --canvas <id> --pad --credit-ceiling 60 --yes
        Generates one clip into out/flow/<settings>/.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from run import HERE, OUT, PAGE, SIZE, white_video
from v2ui.browser import browser, open_anim, serve
from v2ui.jimeng import Jimeng
from v2ui.render import render

SECONDS = 10
# (file, time in the reference at which the page is in this state)
STATES = [("state1_list.png", 0.0), ("state2_drawer.png", 2.0), ("state3_dialog.png", 5.5),
          ("state4_row_removed.png", 8.0), ("state5_toast.png", 10.0)]

PROMPT = (
    "Screen recording of a web app interface on a dark theme, static camera, flat UI design. One continuous "
    "10 second take with five steps, in this order. "
    "It starts as {ref1} and holds still for the first second. "
    "Step 1, at 1 second: a navigation drawer slides in from the left edge while the page behind dims, reaching {ref2}; "
    "it stays open until 3 seconds. "
    "Step 2, at 3 seconds: the drawer slides back out to the left and the page brightens, back to {ref1}. "
    "Step 3, at 4.5 seconds: the page dims and a dialog fades in at the centre, reaching {ref3}; it stays until 6.5 seconds. "
    "Step 4, at 6.5 seconds: the dialog fades out, the page brightens, then the second row of the list, Brand guidelines, "
    "collapses and disappears while the rows below it slide up, reaching {ref4}. "
    "Step 5, at 8.5 seconds: a notification card drops in from above the top right corner, reaching {ref5}, "
    "and everything holds still until the end. "
    "Each step takes about half a second and the interface is perfectly still between steps. All text stays sharp, "
    "legible and unchanged. No camera movement, no zoom, no cuts, no new elements, nothing else moves."
)


def prepare(a) -> int:
    d = OUT / "flow"
    d.mkdir(parents=True, exist_ok=True)
    with serve(HERE) as base, browser() as b:
        anim = open_anim(b, PAGE, base, HERE, SIZE, query="external=1&case=flow")
        for name, t in STATES:
            anim.shot_png(t, d / name)
            print(f"{name} at {t} s")
        errors = anim.errors
        anim.close()
    if errors:
        raise SystemExit(f"page errors {errors[:2]}")
    info = render(PAGE, d / "reference.mp4", size=SIZE, query="case=flow")
    print(f"reference.mp4, {info['frames']} frames")
    return 0


def generate(a) -> int:
    d = OUT / "flow"
    canvas = a.canvas or os.environ.get("JIMENG_CANVAS")
    if not canvas or not a.credit_ceiling:
        raise SystemExit("needs --canvas (or JIMENG_CANVAS) and --credit-ceiling")
    settings = f"{a.model}_{a.resolution}_m2v{'_pad' if a.pad else ''}"
    provider = Jimeng(canvas, model=a.model, resolution=a.resolution, mode="m2v", credit_ceiling=a.credit_ceiling,
                      pad_video=str(white_video()) if a.pad else None)
    images = [str(d / name) for name, _ in STATES]
    if not a.yes:
        node, credits = provider.save_node(PROMPT, images, SECONDS, title=f"flow {settings}")
        print(f"{settings}, {SECONDS} s: quoted {credits} credits (node {node} saved, not run). Add --yes to generate.")
        return 0
    print(provider.generate(PROMPT, images, SECONDS, str(d / settings)))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("prepare").set_defaults(fn=prepare)
    p = sub.add_parser("generate")
    p.add_argument("--canvas", help="canvas (project) id; default $JIMENG_CANVAS")
    p.add_argument("--model", default="seedance_2.5_flash")
    p.add_argument("--resolution", default="720p")
    p.add_argument("--pad", action="store_true", help="add a 2 s blank white reference video")
    p.add_argument("--credit-ceiling", type=int, default=0, help="the most credits the clip may cost")
    p.add_argument("--yes", action="store_true", help="really generate (this spends credits)")
    p.set_defaults(fn=generate)
    a = ap.parse_args()
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
