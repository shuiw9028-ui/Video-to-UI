"""End to end: a page and a sentence -> key states -> a generated clip -> a page that moves.

    python experiments/ui_motion/e2e.py plan NAME "what should happen"
        Asks the language model for the key states of the request on the demo page, writes
        out/e2e/NAME/ (plan.json, states.html, state1.png ...) and prints the video prompt.
        Needs DEEPSEEK_API_KEY. Costs a few thousand tokens.
    python experiments/ui_motion/e2e.py generate NAME --canvas <id> --pad --credit-ceiling 60
        Saves the video node on the Jimeng canvas and prints the quote. Add --yes to generate.
    python experiments/ui_motion/e2e.py build NAME
        Builds spec.json and index.html from the states and the generated clip, renders the page
        and writes side_by_side.mp4: the clip on the left, the page on the right.

The demo page is cases.html in its `flow` layout: a list of projects, with a drawer, a dialog and a
toast that are there but hidden. Nothing of that case's own timeline is used: the page is taken as
it stands at 0 s, without its script.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from run import HERE, OUT, PAGE, SIZE, white_video
from v2ui.browser import browser, open_anim, serve
from v2ui.chain import capture_states, rebuild
from v2ui.intent import Plan, check, plan, state_page, video_prompt
from v2ui.jimeng import Jimeng
from v2ui.llm import DeepSeek
from v2ui.render import render
from v2ui.snapshot import base_html

import json


def work(name: str) -> Path:
    return OUT / "e2e" / name


def load(name: str) -> Plan:
    return check(json.loads((work(name) / "plan.json").read_text(encoding="utf-8")))


def cmd_plan(a) -> int:
    d = work(a.name)
    d.mkdir(parents=True, exist_ok=True)
    with serve(HERE) as base, browser() as b:
        anim = open_anim(b, PAGE, base, HERE, SIZE, query="external=1&case=flow")
        anim.seek(0)
        from v2ui.snapshot import read_state
        read_state(anim.page)                       # tags every element with data-v2ui
        html = base_html(anim.page)
        anim.close()
        (d / "page.html").write_text(html, encoding="utf-8")
        llm = DeepSeek()
        p = plan(html, a.request, llm)
        (d / "request.txt").write_text(a.request, encoding="utf-8")
        (d / "plan.json").write_text(p.to_json(), encoding="utf-8")
        (d / "states.html").write_text(state_page(html, p), encoding="utf-8")
        page = open_anim(b, d / "states.html", base, HERE, SIZE)
        problems = page.page.evaluate("window.anim.problems")
        page.close()
        _, _, images, _ = capture_states(b, base, HERE, d / "states.html", SIZE, [float(i) for i in range(len(p.states))], d)
    print(p.summary)
    for i, s in enumerate(p.states):
        print(f"  state {i + 1} {s['name']}: {s.get('about', '')}  {json.dumps(s.get('set') or {}, ensure_ascii=False)}")
    print(f"  order {[i + 1 for i in p.order]}, {p.seconds} s, steps at {[s['at'] for s in p.steps]}")
    if problems:
        print("  PROBLEMS: " + "; ".join(problems))
    tokens = sum((u.get("total_tokens") or 0) for u in p.usage)
    print(f"  {len(p.usage)} model call(s), {tokens} tokens; pictures: {', '.join(i.name for i in images)}")
    print("\nvideo prompt:\n" + video_prompt(p))
    return 1 if problems else 0


def cmd_generate(a) -> int:
    d, p = work(a.name), load(a.name)
    canvas = a.canvas or os.environ.get("JIMENG_CANVAS")
    if not canvas or not a.credit_ceiling:
        raise SystemExit("needs --canvas (or JIMENG_CANVAS) and --credit-ceiling")
    provider = Jimeng(canvas, model=a.model, resolution="720p", mode="m2v", credit_ceiling=a.credit_ceiling,
                      pad_video=str(white_video()) if a.pad else None)
    images = [str(d / f"state{i + 1}.png") for i in range(len(p.states))]
    if not a.yes:
        node, credits = provider.save_node(video_prompt(p), images, p.seconds, title=f"e2e {a.name}")
        print(f"{a.model}, {p.seconds} s: quoted {credits} credits (node {node} saved, not run). Add --yes to generate.")
        return 0
    print(provider.generate(video_prompt(p), images, p.seconds, str(d / "clips")))
    return 0


def cmd_build(a) -> int:
    d, p = work(a.name), load(a.name)
    clips = sorted((d / "clips").glob("*.mp4"))
    if not clips:
        raise SystemExit("no clip: run `generate --yes` first")
    clip = clips[-1]
    with serve(HERE) as base, browser() as b:
        states, html, images, _ = capture_states(b, base, HERE, d / "states.html", SIZE,
                                                 [float(i) for i in range(len(p.states))], d)
        r = rebuild(b, base, HERE, states, html, images, clip, SIZE, p.seconds, d / "built")
    r.pop("frames", None)
    print(f"planned order {[i + 1 for i in p.order]}, the clip shows {r['order']}")
    if not r.get("built"):
        return 1
    for step in r["steps"]:
        print(f"  {step['what']:22s} starts {step['start']:5.2f} s, takes {step['seconds']:.2f} s, {step['ease']}")
    render(d / "built" / "index.html", d / "built.mp4", size=SIZE)
    head = Image.new("RGB", (1928, 56), (24, 28, 34))
    font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 26) if Path("C:/Windows/Fonts/msyh.ttc").exists() else ImageFont.load_default()
    draw = ImageDraw.Draw(head)
    draw.text((20, 10), "generated clip", font=font, fill=(232, 236, 241))
    draw.text((988, 10), "page built from it (code)", font=font, fill=(61, 220, 151))
    head.save(d / "_head.png")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(clip), "-i", str(d / "built.mp4"), "-loop", "1", "-i", str(d / "_head.png"),
                    "-filter_complex", "[0:v]fps=24,scale=960:540,setsar=1[a];[1:v]fps=24,scale=960:540,setsar=1[b];"
                    "[a][b]hstack=inputs=2[row];[row]pad=1928:540:0:0:color=0x181C22[rowp];[2:v][rowp]vstack=inputs=2,format=yuv420p[v]",
                    "-map", "[v]", "-an", "-t", str(p.seconds), "-c:v", "libx264", "-crf", "18", str(d / "side_by_side.mp4")], check=True)
    print(f"{d / 'built' / 'index.html'}\n{d / 'side_by_side.mp4'}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan")
    p.add_argument("name")
    p.add_argument("request")
    p.set_defaults(fn=cmd_plan)
    p = sub.add_parser("generate")
    p.add_argument("name")
    p.add_argument("--canvas")
    p.add_argument("--model", default="seedance_2.5_flash")
    p.add_argument("--pad", action="store_true")
    p.add_argument("--credit-ceiling", type=int, default=0)
    p.add_argument("--yes", action="store_true")
    p.set_defaults(fn=cmd_generate)
    p = sub.add_parser("build")
    p.add_argument("name")
    p.set_defaults(fn=cmd_build)
    a = ap.parse_args()
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
