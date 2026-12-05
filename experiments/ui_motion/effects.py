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
# Since 2026-12-05 every new prompt also forbids photorealism (see skills/video-to-ui/references/styles.md):
# it cannot be recreated in code. The effects below were generated before that and are kept as they were sent.
NO_REAL = " Never photorealistic: no live-action footage, no realistic materials, textures or lighting."
STYLE = ("Everything is drawn in the same flat 2D style as the interface itself: clean vector shapes with crisp edges, "
         "solid colours from the page's own palette, thin lines and soft glows. It is motion-graphics animation, not "
         "live action: no photorealistic textures, no realistic smoke, fluid, glass or fabric, no 3D lighting, no depth "
         "of field. ")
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
    # Second attempts at the four that drifted, written by the counter-measures in
    # skills/video-to-ui/references/prompt-writing.md section 8: repeat the material in every phase and
    # rule out its look-alike, point at an element by its text and place, bound large effects, name the colour.
    "ink2": (LIST, HERO, 5,
             "A stylised transition between two screens of the same app. Thin wet black ink diffuses through clear water "
             "over the page content below the navigation bar: soft feathered tendrils of ink spread and curl like ink "
             "dropped into a glass of water, wet and translucent, not smoke, until the content is veiled; then the ink in "
             "the water thins, dissolves and clears, revealing the second screen: a large headline, a paragraph and three "
             "cards. The ink stays below the navigation bar."),
    "dust2": (LIST, "e2e/delete/state3.png", 4,
              "The row that reads Brand guidelines, second from the top of the list, crumbles from right to left into "
              "fine glowing green dust that drifts away to the right and fades. Only that one row is affected: the row "
              "above it, Quarterly report, and every other row stay sharp and unchanged, until the rows below slide up "
              "smoothly to close the gap. Green dust only, no other colours."),
    "blob2": (LIST, "e2e/delete/state2.png", 4,
              "The page dims. From the row that reads Brand guidelines, second from the top of the list, a smooth, wet, "
              "mirror-like droplet of dark liquid swells out and stretches toward the centre of the screen with elastic "
              "flowing motion like mercury, its surface smooth and glossy with soft green highlights, never rough or "
              "rocky, and settles into the flat rounded shape of a dialog box with a title, a line of text and two buttons."),
    "cloth2": (LIST, "flow/state2_drawer.png", 4,
               "A narrow navigation drawer unrolls from the left edge like a hanging strip of dark silk, only within the "
               "left quarter of the screen: it swings in with soft ripples and folds, settles, and becomes a flat panel "
               "with a list of menu items, while the page to the right of it dims. The fabric never covers the right three "
               "quarters of the screen or the navigation bar."),
    # Third attempts, with the style sentence (STYLE) and the materials reworded as flat shapes: the realistic
    # materials of the first two rounds looked pasted onto the flat interface.
    "liquid3": (LIST, HERO, 5,
                "A stylised transition between two screens of the same app. The page content below the navigation bar "
                "melts into smooth flat liquid shapes with rounded edges, dark grey with a thin green outline, like a "
                "vector illustration of liquid, and flows downward into a flat pool at the bottom of the screen; then "
                "the flat liquid shapes rise back up in smooth rounded waves and settle into the second screen: a large "
                "headline, a paragraph and three cards."),
    "ink3": (LIST, HERO, 5,
             "A stylised transition between two screens of the same app. Soft flat wisps, drawn as simple curved "
             "shapes in one dark tone with no texture, like a minimal vector illustration of ink spreading, grow from "
             "the centre across the page content below the navigation bar until it is covered; then the flat wisps "
             "shrink and slide away, revealing the second screen: a large headline, a paragraph and three cards."),
    "cloth3": (LIST, "flow/state2_drawer.png", 4,
               "A narrow navigation drawer swings in from the left edge as a flat dark panel with a few clean curved "
               "fold lines, like a simple vector drawing of a banner unrolling, only within the left quarter of the "
               "screen; the fold lines straighten out and it becomes a flat panel with a list of menu items, while "
               "the page to the right of it dims."),
    # One transition in six styles from skills/video-to-ui/references/styles.md: what does each style sentence give?
    "style_line": (LIST, HERO, 5,
                   "A stylised transition between two screens of the same app. The outlines of the page content below the "
                   "navigation bar come apart into separate thin glowing green line segments that drift, rotate and sweep "
                   "across the screen, and then the lines redraw the outlines of the second screen: a large headline, a "
                   "paragraph and three cards, which fill in."),
    "style_pixel": (LIST, HERO, 5,
                    "A stylised transition between two screens of the same app. The page content below the navigation bar "
                    "breaks into large square pixels that tumble down in columns and pile up at the bottom, and then the "
                    "pixels stack back up row by row into the second screen: a large headline, a paragraph and three cards."),
    "style_sketch": (LIST, HERO, 5,
                     "A stylised transition between two screens of the same app. The page content below the navigation bar "
                     "is scribbled over by quick white pencil strokes until it is hidden, the scribble is wiped away by a "
                     "sweeping hand-drawn swoosh, and the second screen is sketched in as rough pencil outlines that "
                     "tighten into: a large headline, a paragraph and three cards."),
    "style_cel": (LIST, HERO, 5,
                  "A stylised transition between two screens of the same app. A bold flat splash of green and white "
                  "animated liquid bursts across the page content below the navigation bar from left to right with "
                  "smear frames and speed lines, covers it, and snaps away to reveal the second screen: a large headline, "
                  "a paragraph and three cards."),
    "style_paper": (LIST, HERO, 5,
                    "A stylised transition between two screens of the same app. The page content below the navigation bar "
                    "splits into flat paper shapes that lift off and slide apart in layers, new dark paper layers slide in "
                    "over them from the sides, and the paper shapes settle into the second screen: a large headline, a "
                    "paragraph and three cards."),
    "style_glass": (LIST, HERO, 5,
                    "A stylised transition between two screens of the same app. Several frosted glass panels slide in over "
                    "the page content below the navigation bar, softly blurring it, overlap until the content is fully "
                    "blurred, and then slide apart to reveal the second screen: a large headline, a paragraph and three cards."),
    # The same liquid transition once more, as the skill now writes it: the flat-vector sentence from the style
    # library and the closing sentence that forbids photorealism. Does the ban hold?
    "style_flat": (LIST, HERO, 4,
                   "A stylised transition between two screens of the same app. The page content below the navigation bar "
                   "melts into smooth flat liquid shapes with rounded edges, dark grey with a thin green outline, like a "
                   "vector illustration of liquid, and flows downward into a flat pool at the bottom of the screen; then "
                   "the flat liquid shapes rise back up in smooth rounded waves and settle into the second screen: a large "
                   "headline, a paragraph and three cards."),
}
BANNED = {"style_flat"}                # prompts that end with NO_REAL
STYLE_SENTENCES = {
    "flat": "Everything is drawn in the same flat 2D style as the interface itself: clean vector shapes with crisp edges, "
            "flat solid fills with no shading or gradients, colours from the page's own palette, thin lines and soft glows. "
            "Motion-graphics animation, not live action: no photorealistic textures, no 3D lighting, no depth of field. ",
    "line": "Everything is drawn as thin glowing green line art on the dark background: outlines only, no filled shapes, like "
            "a wireframe or a blueprint being drawn and erased. 2D motion graphics, no photorealistic textures, no 3D shading. ",
    "pixel": "Everything is drawn as retro pixel art: large square pixels, a limited palette taken from the page's own colours, "
             "hard edges with no anti-aliasing or blur, movement in visible steps like a 16-bit video game. No photorealistic "
             "textures, no smooth gradients. ",
    "sketch": "Everything is drawn by hand: loose pencil and marker lines with a slightly wobbly, boiling outline, flat marker "
              "fills, animated frame by frame like a hand-drawn sketch animation. No photorealistic textures, no 3D rendering. ",
    "cel": "Everything is drawn as 2D cel animation effects in the style of hand-drawn Japanese animation: bold flat shapes "
           "with hard-edged two-tone shading, sharp graphic highlights, exaggerated stretch and smear frames, speed lines. No "
           "photorealistic textures, no 3D rendering. ",
    "paper": "Everything is made of flat layers of cut paper: simple shapes with clean cut edges, each layer a solid colour from "
             "the page's palette, soft drop shadows between layers, moving like a stop-motion paper cutout animation. No "
             "photorealistic liquids or smoke. ",
    "glass": "Everything is made of frosted glass panels in a modern interface style: translucent rounded panels that softly "
             "blur what is behind them, a thin bright line along each edge, gentle green tinted glow. Clean and minimal, no "
             "shattering, no realistic reflections of a room. ",
}
STYLED = {"liquid3", "ink3", "cloth3"}


NAV = (0, 0, 1280, 65)                 # the navigation bar of the demo page
SPILLS = {"ink", "cloth", "ink2", "cloth2", "ink3", "cloth3"} | {n for n in EFFECTS if n.startswith("style_")}             # effects whose clip drifts over the bar despite the prompt


def prompt(name: str) -> str:
    style = STYLE if name in STYLED else STYLE_SENTENCES.get(name.removeprefix("style_"), "")
    return HEAD + style + EFFECTS[name][3] + TAIL + (NO_REAL if name in BANNED else "")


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
