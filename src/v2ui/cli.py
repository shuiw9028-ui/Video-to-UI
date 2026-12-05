"""Command line: v2ui study | track | diff | check | render | frame | generate | build."""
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
    r = render(a.html, a.out, fps=a.fps, size=_size(a.size))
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
        for t in a.at:
            path = out / f"{a.name}_t{t:07.3f}.png"
            anim.shot_png(t, path)
            print(path)
        anim.close()
    return 0


def cmd_generate(a) -> int:
    import json

    from .minimax import MiniMaxH3
    provider = MiniMaxH3(model=a.model, resolution=a.resolution)
    references = [a.first] + ([a.last] if a.last else [])
    if a.dry_run:
        body = provider.request_body(a.prompt, references, a.duration)
        for item in body["content"]:
            if item["type"] == "image_url":
                item["image_url"]["url"] = item["image_url"]["url"][:40] + "..."
        print(f"POST {provider.base}/v2/video_generation")
        print(json.dumps(body, indent=1, ensure_ascii=False))
        return 0
    print(provider.generate(a.prompt, references, a.duration, a.out))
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
    p.set_defaults(fn=cmd_render)

    p = sub.add_parser("frame", help="save stills of a page at given times, for example a first and a last frame")
    p.add_argument("html")
    p.add_argument("--at", type=float, nargs="+", required=True, help="times in seconds")
    p.add_argument("-o", "--out", default="out/frames")
    p.add_argument("--name", default="frame", help="file name prefix")
    p.add_argument("--size", help="viewport WxH (default: the svg viewBox)")
    p.add_argument("--query", help="extra query string for the page, for example scene=slide")
    p.set_defaults(fn=cmd_frame)

    p = sub.add_parser("generate", help="generate a clip with MiniMax H3 from a first (and last) frame; costs money")
    p.add_argument("--first", required=True, help="first frame image")
    p.add_argument("--last", help="last frame image")
    p.add_argument("--prompt", required=True)
    p.add_argument("--duration", type=int, default=4, help="whole seconds, 4 to 15")
    p.add_argument("--model", default="MiniMax-H3")
    p.add_argument("--resolution", default="768P", choices=["480P", "768P", "2K"])
    p.add_argument("-o", "--out", default="out/generated")
    p.add_argument("--dry-run", action="store_true", help="print the request and send nothing")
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
