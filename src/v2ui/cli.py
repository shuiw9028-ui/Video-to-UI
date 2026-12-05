"""Command line: v2ui study | track | diff | check | render | frame | page | states | prompt | generate | build | compile | effect."""
from __future__ import annotations

import argparse
import json
import sys
from fractions import Fraction

from . import __version__


def _size(s: str | None):
    if not s:
        return None
    w, h = s.lower().split("x")
    return int(w), int(h)


def cmd_study(a) -> int:
    from .study import study
    r = study(a.video, a.out, every=a.every, cut_threshold=a.cut)
    print(f"{r['video']}: {r['width']}x{r['height']} {r['fps']} fps {r['duration']} s")
    print(f"frames: {len(r['frame_times'])} in {a.out}/frames, sheet: {a.out}/sheet.png")
    print(f"cuts:   {r['cuts'] or 'none detected'}")
    print("palette: " + "  ".join(f"{c['hex']} {c['share'] * 100:.0f}%" for c in r["palette"]))
    print(f"first/last frame diff: {r['source_loop_seam']} "
          f"({'source loops' if r['source_loops'] else 'source does not loop'})")
    return 0


def cmd_track(a) -> int:
    from .study import color_track
    for r in color_track(a.video, a.color, tolerance=a.tolerance, stage_width=a.stage_width):
        print(f"{r['frame']:4d} {r['t']:7.3f}  share {r['share']:.3f}  box {r['box']}")
    return 0


def cmd_diff(a) -> int:
    from .diff import diff
    r = diff(a.source, a.html, a.out, times=a.at, step=float(Fraction(a.every)), start=a.start, end=a.end,
             offset=a.offset, size=_size(a.size), timing=not a.no_timing)
    for row in r["rows"]:
        print(f"t={row['t']:7.3f}  diff {row['diff']:6.2f}  ssim {row['ssim']:.3f}  "
              f"{'#' * min(40, int(row['diff'] / 3))}")
    s = r["summary"]
    print(f"mean diff {s['mean_diff']}  max {s['max_diff']}  mean ssim {s['mean_ssim']}")
    print("worst: " + ", ".join(f"{w['t']} s ({w['diff']})" for w in r["worst"]))
    if "timing" in r:
        t = r["timing"]
        print(f"timing: correlation {t['correlation']} (raw {t['raw_correlation']}), "
              f"best lag {t['best_lag_frames']} frames ({t['best_lag_correlation']})")
        if t["source_step"] > 1:
            print(f"source holds each picture for {t['source_step']} frames: "
                  f"timing compared at {t['effective_fps']} fps")
    return 0


def cmd_check(a) -> int:
    from .check import check
    failed = 0
    results = []
    for path in a.html:
        res = check(path, runtime=a.runtime)
        results.append(res.to_dict())
        failed += not res.ok
        stats = "  " + "  ".join(f"{k}={v}" for k, v in res.stats.items()) if res.stats else ""
        print(f"[{'ok' if res.ok else 'FAIL'}] {path}{stats}")
        for e in res.errors:
            print(f"   error: {e}")
        for w in res.warnings:
            print(f"   warn:  {w}")
    if a.json:
        with open(a.json, "w") as f:
            json.dump(results, f, indent=1)
    return 1 if failed else 0


def cmd_render(a) -> int:
    from .render import render
    try:
        r = render(a.html, a.out, fps=a.fps, size=_size(a.size), query=a.query or "")
    except RuntimeError as e:                                # the page failed to start: its console error is the message
        raise SystemExit(f"{a.html} did not start: {e}\nRun `v2ui check --runtime {a.html}` for the page's errors.") from None
    print(f"{r['out']}: {r['frames']} frames at {r['fps']} fps, {r['width']}x{r['height']}")
    return 0


def cmd_frame(a) -> int:
    from pathlib import Path

    from .browser import browser, open_anim, serve, stage_size
    html, out = Path(a.html).resolve(), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    size = _size(a.size) or stage_size(html)
    with serve(html.parent) as base, browser() as b:
        anim = open_anim(b, html, base, html.parent, size, query="external=1" + (f"&{a.query}" if a.query else ""))
        shots: list = []
        if a.names and len(a.names) != len(a.at):
            raise SystemExit("--names needs one file name for each time in --at")
        for t in a.at:
            path = out / (a.names[len(shots)] if a.names else f"{a.name}_t{t:07.3f}.png")
            shots.append(path)
            anim.shot_png(t, path)
            print(path)
        anim.close()
    return 0


def cmd_generate(a) -> int:
    import json

    images = a.images or ([a.first] + ([a.last] if a.last else []) if a.first else [])
    if not images:
        raise SystemExit("give --images, or --first (and --last)")
    if not (a.prompt or "").strip():
        raise SystemExit("the prompt is empty: nothing sent (an empty prompt would still be billed)")
    if a.backend == "jimeng":
        from .jimeng import Jimeng
        if not a.canvas:
            raise SystemExit("the jimeng backend needs --canvas")
        if a.yes and not a.credit_ceiling:
            raise SystemExit("generating needs --credit-ceiling: the quote you were given")
        # a quote spends nothing, so it needs no ceiling of its own
        provider = Jimeng(a.canvas, model=a.model or "seedance_2.5_flash", resolution=a.resolution or "720p", mode=a.mode,
                          credit_ceiling=a.credit_ceiling or 1, pad_video=a.pad)
        if not a.yes:
            node, credits = provider.save_node(a.prompt, images, a.duration, title=a.title)
            print(f"quoted {credits} credits for {a.duration} s with {provider.model} (node {node} saved on the canvas, not run)")
            print(f"nothing generated. Add --yes --credit-ceiling {credits} to generate.")
            return 0
        print(f"generating {a.duration} s with {provider.model}, at most {a.credit_ceiling} credits; this takes 3 to 5 minutes", flush=True)
        print(provider.generate(a.prompt, images, a.duration, a.out))
        return 0
    from .minimax import MiniMaxH3
    provider = MiniMaxH3(model=a.model or "MiniMax-H3", resolution=a.resolution or "768P")
    if a.dry_run or not a.yes:
        body = provider.request_body(a.prompt, images, a.duration)
        for item in body["content"]:
            if item["type"] == "image_url":
                item["image_url"]["url"] = item["image_url"]["url"][:40] + "..."
        print(f"POST {provider.base}/v2/video_generation")
        print(json.dumps(body, indent=1, ensure_ascii=False))
        print("nothing sent. Add --yes to generate (billed per second).")
        return 0
    print(provider.generate(a.prompt, images, a.duration, a.out))
    return 0


def cmd_quote(a) -> int:
    """Every way of generating the clip, cheapest first. Spends nothing."""
    import json
    import subprocess
    from pathlib import Path

    from .jimeng import DEFAULT_MODELS, QUOTE_CACHE, promotions, quote_ways
    pad = a.pad
    if not pad:                                            # the blank clip a padding discount needs, made once
        pad = QUOTE_CACHE.parent / "white_2s.mp4"
        if not pad.exists():
            pad.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=white:s=1280x720:r=24:d=2",
                            "-c:v", "libx264", "-pix_fmt", "yuv420p", str(pad)], check=True)
    models = None if a.all_models else tuple(a.models or DEFAULT_MODELS)
    got = quote_ways(a.canvas, a.first, a.last, a.duration, pad_video=str(pad), models=models,
                     resolution=a.resolution, max_age_hours=0 if a.refresh else a.max_age)
    print(f"{a.duration} s at {a.resolution}, cheapest first (quotes spend nothing):")
    for r in got:
        how = "ends pinned to the pictures" if r["mode"] == "first_last_frame" else "ends approximate, frame shifts slightly"
        flags = f"--model {r['model']} --mode {r['mode']}" + (f" --pad {Path(pad).as_posix()}" if r["pad"] else "")
        if "error" in r:
            print(f"   refused  {flags}   ({r['error'][:80]})")
        else:
            print(f"  {r['credits']:5d}{' *' if r['cached'] else '  '} {flags}   ({how})")
    if any(r.get("cached") for r in got):
        print(f"* a price remembered from the last {a.max_age:g} hours; --refresh asks again")
    offers = promotions()
    for offer in offers:                                   # the service's own words, shown as they are
        print("announced offer: " + json.dumps(offer, ensure_ascii=False)[:300])
    if not offers:
        print("no offers announced by the service; the prices above are what it would charge now")
    priced = [r for r in got if "credits" in r]
    pinned = [r for r in priced if r["mode"] == "first_last_frame"]
    if priced and pinned and priced[0]["credits"] < pinned[0]["credits"]:
        print(f"cheapest overall {priced[0]['credits']}, cheapest with pinned ends {pinned[0]['credits']}")
    return 0


def cmd_strip(a) -> int:
    from pathlib import Path

    from .recreate import strip
    crop = tuple(int(v) for v in a.crop.split(",")) if a.crop else None
    if crop and len(crop) != 4:
        raise SystemExit("--crop takes x,y,width,height")
    missing = [v for v in a.videos if not Path(v).is_file()]
    if missing:
        raise SystemExit(f"no such video: {', '.join(missing)}")
    r = strip(a.videos, a.out, every=a.every, start=a.start, end=a.end, crop=crop, width=a.width, offsets=a.offset,
              origin=a.origin)
    what = "one row a time, one column a video" if len(a.videos) > 1 else "left to right, top to bottom"
    print(f"{r['out']}: {len(r['times'])} moments from {r['times'][0]} s to {r['times'][-1]} s, {what}")
    return 0


def cmd_scaffold(a) -> int:
    from pathlib import Path

    from .recreate import scaffold
    r = scaffold(Path(a.page).read_text(encoding="utf-8"), a.out)
    print(f"{r['page']}: the page with the effect script attached")
    print(f"{r['script']}: " + ("already there, left as it is" if r["script_kept"] else "the effect script to fill in"))
    return 0


def _plan(path):
    import json
    from pathlib import Path

    from .intent import check
    return check(json.loads(Path(path).read_text(encoding="utf-8")))


def cmd_page(a) -> int:
    from pathlib import Path

    from .browser import READY, browser, open_page, serve, stage_size
    from .snapshot import base_html, read_state
    source, out = Path(a.page).resolve(), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    size = _size(a.size) or stage_size(source)
    with serve(source.parent) as base, browser() as b:
        page, errors, _ = open_page(b, f"{base}/{source.name}?external=1" + (f"&{a.query}" if a.query else ""), size)
        try:
            page.wait_for_function(READY, timeout=4000)          # a page under the contract says when it is drawn
            page.evaluate("window.anim && window.anim.seek && window.anim.seek(0)")
        except Exception:  # noqa: BLE001
            pass                                                 # a plain page: take it as loaded
        elements = read_state(page)                              # tags every element with data-v2ui
        (out / "page.html").write_text(base_html(page), encoding="utf-8")
        page.screenshot(path=str(out / "page.png"), type="png")
        page.close()
    print(f"{out / 'page.html'}: {len(elements)} elements, each tagged data-v2ui; scripts removed")
    print(f"{out / 'page.png'}: how it looks now ({size[0]}x{size[1]})")
    return 0


def cmd_states(a) -> int:
    from pathlib import Path

    from .browser import browser, open_anim, serve
    from .chain import capture_states
    from .intent import state_page
    plan = _plan(a.plan)
    source, out = Path(a.page).resolve(), Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    size = _size(a.size) or (1280, 720)
    (out / "states.html").write_text(state_page(source.read_text(encoding="utf-8"), plan), encoding="utf-8")
    with serve(out) as base, browser() as b:
        page = open_anim(b, out / "states.html", base, out, size)
        problems = page.page.evaluate("window.anim.problems")
        page.close()
        _, _, images, _ = capture_states(b, base, out, out / "states.html", size, [float(i) for i in range(len(plan.states))], out)
    for i, (state, image) in enumerate(zip(plan.states, images)):
        print(f"state {i + 1} {state.get('name', '')}: {image}")
    print(f"order {[i + 1 for i in plan.order]}, {plan.seconds} s, steps at {[s['at'] for s in plan.steps]}")
    print(f"{out / 'states.html'} shows state n at second n - 1")
    for problem in problems:
        print(f"PROBLEM: {problem}")
    return 1 if problems else 0


def cmd_compile(a) -> int:
    from pathlib import Path

    from .build import compile_page
    from .spec import MotionSpec
    spec = MotionSpec.load(a.spec)                       # validates the edited spec
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(compile_page(spec, Path(a.page).read_text(encoding="utf-8")), encoding="utf-8")
    print(f"{out}: {len(spec.tracks)} tracks, {spec.duration} s")
    return 0


def cmd_effect(a) -> int:
    from .asset import build_effect
    protect = [tuple(int(v) for v in p.split(",")) for p in a.protect or []]
    if any(len(p) != 4 for p in protect):
        raise SystemExit("--protect takes x,y,width,height")
    r = build_effect(a.clip, a.first, a.last, a.out, size=_size(a.size) or (1280, 720), speed=a.speed, hold=a.hold,
                     protect=protect)
    print(f"kept frames {r['kept'][0]}-{r['kept'][1]} of {r['clip_frames']}: {r['frames']} frames, "
          f"{r['effect_seconds']} s at speed {r['speed']}, {r['bytes'] / 1e6:.1f} MB")
    print(f"laid over the page with {r['alignment']}")
    print(f"seams (0 is a perfect join, 2 to 4 is video noise, above 5 the clip left the page): "
          f"into the effect {r['seam_in']}, out of it {r['seam_out']}")
    print(f"{a.out}/index.html")
    print(f"{a.out}/sheet.png  (the page, ten moments of the effect, the page: look at it)")
    return 0


def cmd_prompt(a) -> int:
    from .intent import video_prompt
    print(video_prompt(_plan(a.plan)))
    return 0


def cmd_build(a) -> int:
    from pathlib import Path

    from .browser import browser, serve, stage_size
    from .chain import capture_states, rebuild
    source, out = Path(a.page).resolve(), Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    size = _size(a.size) or stage_size(source)
    with browser() as b:
        with serve(source.parent) as base:
            states, html, images, duration = capture_states(b, base, source.parent, source, size, a.at, out, a.query or "")
        with serve(out) as base:
            r = rebuild(b, base, out, states, html, images, Path(a.clip), size, a.seconds or duration, out,
                        per_element=a.per_element)
    print(f"clip passes through states {r['order']}, laid over the page with {r['alignment']}")
    if not r["built"]:
        print("nothing built: the clip stays in one state")
        return 1
    for step in r["steps"]:
        how = f"{step['ease']}, fitted to the clip" if step["from_clip"] else "defaults (not measurable in the clip)"
        print(f"  {step['what']:22s} starts {step['start']:6.2f} s, takes {step['seconds']:5.2f} s, {how}")
        for key, (start, seconds, ease) in step["own_times"].items():
            print(f"      element {key:>4s} starts {start:6.2f} s, takes {seconds:5.2f} s, {ease}")
    print(f"{r['elements']} elements, {r['tracks']} tracks -> {out / 'spec.json'}, {out / 'index.html'}")
    if r["rebuilt_order"] != r["order"]:
        print(f"warning: the built page passes through states {r['rebuilt_order']}, not {r['order']}")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="v2ui", description=__doc__)
    ap.add_argument("--version", action="version", version=__version__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("study", help="frames, cuts, contact sheet and palette of a source video")
    p.add_argument("video")
    p.add_argument("-o", "--out", default="out/study")
    p.add_argument("--every", type=float, default=0.25, help="seconds between saved frames")
    p.add_argument("--cut", type=float, default=0.3, help="scene-change threshold, 0 to 1")
    p.set_defaults(fn=cmd_study)

    p = sub.add_parser("track", help="bounding box of one flat color in every frame")
    p.add_argument("video")
    p.add_argument("--color", required=True, help="hex color, for example #F3DE00 (see the study palette)")
    p.add_argument("--tolerance", type=int, default=90)
    p.add_argument("--stage-width", type=int, help="report boxes in a stage of this width (default: the video's)")
    p.set_defaults(fn=cmd_track)

    p = sub.add_parser("diff", help="compare a page with the source video, stills and timing")
    p.add_argument("source")
    p.add_argument("html")
    p.add_argument("-o", "--out", default="out/diff")
    p.add_argument("--at", type=float, nargs="*", help="exact times to compare")
    p.add_argument("--every", default="0.5", help="step in seconds, fractions allowed (1/24)")
    p.add_argument("--start", type=float, default=0.0)
    p.add_argument("--end", type=float)
    p.add_argument("--offset", type=float, default=0.0, help="source time = code time + offset")
    p.add_argument("--size", help="viewport WxH (default: the svg viewBox)")
    p.add_argument("--no-timing", action="store_true", help="skip the whole-clip timing score")
    p.set_defaults(fn=cmd_diff)

    p = sub.add_parser("check", help="check pages against the page contract")
    p.add_argument("html", nargs="+")
    p.add_argument("--runtime", action="store_true", help="also open each page in headless Chromium")
    p.add_argument("--json", help="write the results to this file")
    p.set_defaults(fn=cmd_check)

    p = sub.add_parser("render", help="render a page to mp4, frame by frame")
    p.add_argument("html")
    p.add_argument("-o", "--out", default="out/render.mp4")
    p.add_argument("--fps", type=float, default=24)
    p.add_argument("--size", help="viewport WxH (default: the svg viewBox)")
    p.add_argument("--query", help="extra query string for the page, for example count=14&glow=0.7")
    p.set_defaults(fn=cmd_render)

    p = sub.add_parser("frame", help="save stills of a page at given times, for example a first and a last frame")
    p.add_argument("html")
    p.add_argument("--at", type=float, nargs="+", required=True, help="times in seconds")
    p.add_argument("-o", "--out", default="out/frames")
    p.add_argument("--name", default="frame", help="file name prefix")
    p.add_argument("--names", nargs="+", help="a file name for each time, for example from.png to.png")
    p.add_argument("--size", help="viewport WxH (default: the svg viewBox)")
    p.add_argument("--query", help="extra query string for the page, for example scene=slide")
    p.set_defaults(fn=cmd_frame)

    p = sub.add_parser("quote", help="jimeng: every way of generating a clip between two pictures, cheapest first")
    p.add_argument("--canvas", required=True)
    p.add_argument("--first", required=True)
    p.add_argument("--last", required=True)
    p.add_argument("--duration", type=int, default=5)
    p.add_argument("--resolution", default="720p")
    p.add_argument("--models", nargs="+", help="model ids to compare (default: seedance_2.5 and seedance_2.5_flash)")
    p.add_argument("--all-models", action="store_true", help="compare every video model the service lists")
    p.add_argument("--pad", help="the blank clip for padded ways (default: a 2 s white clip, made once)")
    p.add_argument("--max-age", type=float, default=6, help="hours a remembered price is trusted")
    p.add_argument("--refresh", action="store_true", help="ask for every price again")
    p.set_defaults(fn=cmd_quote)

    p = sub.add_parser("page", help="a page as a static, tagged document to plan key states on")
    p.add_argument("page")
    p.add_argument("-o", "--out", default="out/plan")
    p.add_argument("--size", help="viewport WxH (default: the svg viewBox, else 1920x1080)")
    p.add_argument("--query", help="extra query string for the page")
    p.set_defaults(fn=cmd_page)

    p = sub.add_parser("strip", help="timed frames of a clip on one sheet; two clips side by side at the same times")
    p.add_argument("videos", nargs="+")
    p.add_argument("-o", "--out", default="out/strip.png")
    p.add_argument("--every", type=float, default=0.2, help="seconds between frames")
    p.add_argument("--start", type=float, default=0.0)
    p.add_argument("--end", type=float)
    p.add_argument("--crop", help="x,y,width,height of the part to look at, in the video's pixels")
    p.add_argument("--width", type=int, default=640, help="width of each frame on the sheet")
    p.add_argument("--offset", type=float, nargs="+",
                   help="one number a video, in the order given: seconds added to the time asked of that video")
    p.add_argument("--origin", type=float, default=0.0,
                   help="label times from this second of the video (0.6 for a rendered page: seconds into the effect)")
    p.set_defaults(fn=cmd_strip)

    p = sub.add_parser("scaffold", help="a tagged page -> index.html + effect.js, an effect script to fill in")
    p.add_argument("page", help="page.html written by `v2ui page`")
    p.add_argument("-o", "--out", default="out/code")
    p.set_defaults(fn=cmd_scaffold)

    p = sub.add_parser("states", help="a tagged page + a plan of key states -> states.html and a picture of each state")
    p.add_argument("page", help="page.html written by `v2ui page`")
    p.add_argument("plan", help="plan.json: states, order, steps, seconds (see skills/video-to-ui/SKILL.md)")
    p.add_argument("-o", "--out", default="out/plan")
    p.add_argument("--size", help="viewport WxH (default 1280x720)")
    p.set_defaults(fn=cmd_states)

    p = sub.add_parser("effect", help="asset route: a clip as the effect between two page states -> frames + index.html")
    p.add_argument("--clip", required=True)
    p.add_argument("--first", required=True, help="picture of the state the effect starts from (the clip's first frame)")
    p.add_argument("--last", required=True, help="picture of the state it ends in (the clip's last frame)")
    p.add_argument("-o", "--out", default="out/effect")
    p.add_argument("--size", help="stage WxH (default 1280x720)")
    p.add_argument("--speed", type=float, default=1.0, help="play the effect this many times faster than the clip")
    p.add_argument("--hold", type=float, default=0.6, help="seconds the demo rests on each state")
    p.add_argument("--protect", nargs="*", metavar="X,Y,W,H",
                   help="rectangles that stay the page whatever the clip shows there, for example 0,0,1280,64 for a top bar")
    p.set_defaults(fn=cmd_effect)

    p = sub.add_parser("compile", help="an edited spec.json + the tagged page -> index.html")
    p.add_argument("spec")
    p.add_argument("page", help="page.html written by `v2ui page`")
    p.add_argument("-o", "--out", default="out/build/index.html")
    p.set_defaults(fn=cmd_compile)

    p = sub.add_parser("prompt", help="the video prompt for a plan, naming state n as {refN}")
    p.add_argument("plan")
    p.set_defaults(fn=cmd_prompt)

    p = sub.add_parser("generate", help="generate a clip from state pictures; without --yes only quotes. Costs credits or money")
    p.add_argument("--backend", default="jimeng", choices=["jimeng", "minimax"])
    p.add_argument("--images", nargs="+", help="state pictures in order; name each in the prompt as {ref1}, {ref2}, ... (jimeng)")
    p.add_argument("--first", help="first frame image (instead of --images)")
    p.add_argument("--last", help="last frame image")
    p.add_argument("--prompt", required=True)
    p.add_argument("--duration", type=int, default=4, help="whole seconds, 4 to 15")
    p.add_argument("--model", help="default: seedance_2.5_flash (jimeng) or MiniMax-H3 (minimax)")
    p.add_argument("--resolution", help="default: 720p (jimeng) or 768P (minimax)")
    p.add_argument("--canvas", help="jimeng: canvas (project) id")
    p.add_argument("--mode", default="m2v", choices=["m2v", "first_last_frame"], help="jimeng: how the pictures are given")
    p.add_argument("--pad", help="jimeng, m2v: a short blank video added as a reference (lowers the price of some models)")
    p.add_argument("--credit-ceiling", type=int, default=0, help="jimeng: the most credits the clip may cost; needed with --yes, set it to the quote")
    p.add_argument("--title", default="v2ui", help="jimeng: title of the node on the canvas")
    p.add_argument("-o", "--out", default="out/generated")
    p.add_argument("--dry-run", action="store_true", help="minimax: print the request and send nothing (the default without --yes)")
    p.add_argument("--yes", action="store_true", help="really generate")
    p.set_defaults(fn=cmd_generate)

    p = sub.add_parser("build", help="a page in its key states + a clip -> spec.json and index.html")
    p.add_argument("page", help="the source page, under the page contract")
    p.add_argument("--at", type=float, nargs="+", required=True, help="times at which the page is in each key state")
    p.add_argument("--clip", required=True, help="the clip to take order and timing from")
    p.add_argument("-o", "--out", default="out/build")
    p.add_argument("--query", help="extra query string for the source page, for example case=modal")
    p.add_argument("--size", help="viewport WxH (default: the svg viewBox)")
    p.add_argument("--seconds", type=float, help="length of the built animation (default: the source page's)")
    p.add_argument("--per-element", action="store_true",
                   help="also time each element on its own: keeps the order of elements that arrive one after another; "
                        "use with a clean clip, it is less robust on generated ones")
    p.set_defaults(fn=cmd_build)

    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
