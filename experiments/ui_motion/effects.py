"""Complex effects by the asset route: a generated clip as the effect between two real page states.

Each effect is two pictures of the demo page (where it starts, where it ends) and a prompt. The clip
is generated with its first and last frame pinned to those pictures, then `v2ui effect` turns it
into a layer of frames that plays over the page between the two states.

    python experiments/ui_motion/effects.py list
    python experiments/ui_motion/effects.py run --canvas <id> [NAME ...]
        Prints what would be generated and the most it could cost. Add --yes to generate.
        An effect that already has a clip is not generated again; its layer and sheet are rebuilt.

Out: out/fx/<name>/ with clips/, effect/ (index.html + frames), effect.mp4 (page, effect, page) and
sheet.png (twelve moments of the clip). Needs the pictures made by `run.py prepare`,
`flow.py prepare` and `e2e.py plan delete ...`.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

from run import OUT, SIZE
from v2ui.asset import build_effect
from v2ui.jimeng import Jimeng, JimengError
from v2ui.render import render
from v2ui.video import all_frames, probe

FX = OUT / "fx"
MODEL, CEILING = "seedance_2.5", {4: 80, 5: 100}       # credits quoted on 2026-12-05 at 720p

HEAD = "Screen recording of a dark web app interface, static camera, no camera movement, no zoom. "
TAIL = (" The top navigation bar stays in place and unchanged the whole time. The first half second and the last "
        "half second hold perfectly still. No cuts, no fade to black, smooth continuous motion.")
LIST, HERO = "flow/state1_list.png", "hero/last.png"

# name: (from picture, to picture, seconds, what happens)
EFFECTS = {
    "vortex": (LIST, HERO, 5,
               "A stylised transition between two screens of the same app. The whole page content below the navigation bar "
               "breaks apart into hundreds of small glowing square tiles that lift off the surface, swirl across the screen "
               "like a flock of particles with soft green light trails, and then fall back into place, assembling the second "
               "screen: a large headline, a paragraph and three cards."),
    "liquid": (LIST, HERO, 5,
               "A stylised transition between two screens of the same app. The page content below the navigation bar melts "
               "like thick glossy liquid and pours downward, pooling at the bottom of the screen; then the liquid rises "
               "back up in smooth waves and solidifies into the second screen: a large headline, a paragraph and three cards."),
    "glass": (LIST, HERO, 5,
              "A stylised transition between two screens of the same app. The page content below the navigation bar cracks "
              "and shatters like a sheet of glass; the sharp shards tumble, catch the light and fall away, revealing the "
              "second screen behind them: a large headline, a paragraph and three cards."),
    "paper": (LIST, HERO, 5,
              "A stylised transition between two screens of the same app. The page content below the navigation bar behaves "
              "like a sheet of paper: it creases and folds itself up into a small origami shape in the centre, turns over "
              "once, and unfolds again into the second screen: a large headline, a paragraph and three cards."),
    "ink": (LIST, HERO, 5,
            "A stylised transition between two screens of the same app. Clouds of dark ink bloom across the page content "
            "below the navigation bar like ink dropped in water, swirling until they cover it; then the ink thins and "
            "drifts away, revealing the second screen: a large headline, a paragraph and three cards."),
    "neon": ("hero/first.png", HERO, 5,
             "The page below the navigation bar starts empty. Thin glowing green lines of light race across it and draw "
             "the outlines of a large headline, a paragraph and three cards, like a neon sign being traced; then the "
             "outlines fill in and settle into the finished, solid interface."),
    "energy": ("progress/first.png", "progress/last.png", 5,
               "An upload card with a progress bar. Bright flowing green energy streams through the bar from left to right "
               "like liquid light, filling it; when it is full it bursts into a small shower of sparks that gather below "
               "the bar and condense into a small green Done badge."),
    "dust": (LIST, "e2e/delete/state3.png", 4,
             "The second row of the list, Brand guidelines, disintegrates into fine glowing dust that is blown away to "
             "the right and fades; the rows below then slide up smoothly to close the gap. Every other row stays sharp and unchanged."),
    "blob": (LIST, "e2e/delete/state2.png", 4,
             "The page dims. From the second row of the list a rounded blob of thick, glossy dark liquid bulges out, "
             "stretches toward the centre of the screen with elastic, gooey motion, and reshapes itself into a dialog box "
             "with a title, a line of text and two buttons."),
    "cloth": (LIST, "flow/state2_drawer.png", 4,
              "A navigation drawer unrolls from the left edge like a hanging sheet of dark fabric: it swings out with soft "
              "ripples and folds, settles, and becomes a flat panel with a list of menu items, while the page behind it dims."),
    "glitch": ("tabs/first.png", "tabs/last.png", 4,
               "The content below the tabs breaks up into digital glitch: horizontal scan lines, shifting blocks of pixels "
               "and brief flickers of colour, while the green underline snaps from the first tab to the third with a small "
               "electric spark; the glitch then resolves into the new heading and paragraph."),
}


NAV = (0, 0, 1280, 65)                 # the navigation bar of the demo page
SPILLS = {"ink", "cloth"}             # effects whose clip drifts over the bar despite the prompt


def prompt(name: str) -> str:
    return HEAD + EFFECTS[name][3] + TAIL


def sheet(clip, out) -> None:
    frames, fps = all_frames(clip, (640, 360)), probe(clip)["fps"]
    seconds = len(frames) / fps
    times = [round(i * (seconds - 0.1) / 11, 1) for i in range(12)]
    font_file = "C:/Windows/Fonts/msyh.ttc"
    font = ImageFont.truetype(font_file, 20) if os.path.exists(font_file) else ImageFont.load_default()
    img = Image.new("RGB", (4 * 644 - 4, 3 * 390), (40, 44, 50))
    draw = ImageDraw.Draw(img)
    for i, t in enumerate(times):
        c, r = i % 4, i // 4
        draw.text((c * 644 + 6, r * 390 + 3), f"{t:.1f} s", font=font, fill=(255, 220, 90))
        img.paste(Image.fromarray(frames[min(len(frames) - 1, round(t * fps))]), (c * 644, r * 390 + 28))
    img.save(out)


def run(a) -> int:
    names = a.names or list(EFFECTS)
    unknown = [n for n in names if n not in EFFECTS]
    if unknown:
        raise SystemExit(f"no such effect {unknown}; choose from {list(EFFECTS)}")
    todo = [n for n in names if not list((FX / n / "clips").glob("*.mp4"))]
    cost = sum(CEILING[EFFECTS[n][2]] for n in todo)
    print(f"to generate: {todo or 'nothing'} ({MODEL}, first and last frame), at most {cost} credits", flush=True)
    if todo and not a.yes:
        print("nothing sent. Add --yes to generate.")
        return 0
    canvas = a.canvas or os.environ.get("JIMENG_CANVAS")
    failed = []
    for name in names:
        first, last, seconds, _ = EFFECTS[name]
        d = FX / name
        d.mkdir(parents=True, exist_ok=True)
        (d / "prompt.txt").write_text(prompt(name), encoding="utf-8")
        if name in todo:
            if not canvas:
                raise SystemExit("needs --canvas (or JIMENG_CANVAS)")
            provider = Jimeng(canvas, model=MODEL, mode="first_last_frame", credit_ceiling=CEILING[seconds])
            try:
                provider.generate(prompt(name), [str(OUT / first), str(OUT / last)], seconds, str(d / "clips"))
            except JimengError as e:
                failed.append(name)
                print(f"{name}: FAILED {e}", flush=True)
                continue
        clip = sorted((d / "clips").glob("*.mp4"))[-1]
        r = build_effect(clip, OUT / first, OUT / last, d / "effect", size=SIZE, protect=[NAV] if name in SPILLS else None)
        render(d / "effect" / "index.html", d / "effect.mp4", size=SIZE)
        sheet(clip, d / "sheet.png")
        (d / "report.json").write_text(json.dumps(r, indent=1), encoding="utf-8")
        print(f"{name}: {r['frames']} of {r['clip_frames']} frames kept, {r['effect_seconds']} s, {r['bytes'] / 1e6:.1f} MB, "
              f"alignment {r['alignment']}, seams {r['seam_in']} / {r['seam_out']}", flush=True)
    return 1 if failed else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list").set_defaults(fn=lambda a: [print(f"{n:8s} {v[0]} -> {v[1]}, {v[2]} s") for n, v in EFFECTS.items()] and 0)
    p = sub.add_parser("run")
    p.add_argument("names", nargs="*")
    p.add_argument("--canvas")
    p.add_argument("--yes", action="store_true")
    p.set_defaults(fn=run)
    a = ap.parse_args()
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
