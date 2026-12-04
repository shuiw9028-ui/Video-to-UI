"""Command line: v2ui study | track | fit | gen | diff | check | render."""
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
        print(f"{r['frame']:4d} {r['t']:7.3f}  share {r['share']:.3f}  center {r['center']}  box {r['box']}")
    return 0


def cmd_fit(a) -> int:
    from .extract import Target, extract
    spec, report = extract(a.video, [Target.parse(e) for e in a.element], stage_width=a.stage_width)
    spec.save(a.out)
    if a.report:
        with open(a.report, "w") as f:
            json.dump(report, f, indent=1)
    for tr in report["tracks"]:
        print(f"{tr['element']}.{tr['property']}: {tr['keyframes']} keyframes for {tr['frames']} frames, "
              f"rmse {tr['rmse']}, max error {tr['max_error']} (range {tr['range']})")
        for s in tr["segments"]:
            if s["ease"] == "polyline":
                print(f"    {s['t0']:6.3f}-{s['t1']:6.3f} s  no ease fits: kept as {len(s['points'])} straight-line points")
            else:
                print(f"    {s['t0']:6.3f}-{s['t1']:6.3f} s  {s['v0']:g} -> {s['v1']:g}  {s['ease']}  "
                      f"(error {s['nrmse'] * 100:.2f}% of the move)")
    print(f"spec: {a.out}")
    return 0


def cmd_gen(a) -> int:
    from .codegen import write
    from .spec import MotionSpec
    print(write(MotionSpec.load(a.spec), a.out))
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
        print(f"timing: correlation {t['correlation']}, best lag {t['best_lag_frames']} frames "
              f"({t['best_lag_correlation']})")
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

    p = sub.add_parser("fit", help="track shapes by color and fit their motion to named eases")
    p.add_argument("video")
    p.add_argument("--element", action="append", required=True, metavar="ID:#RRGGBB[:rect|circle]",
                   help="a shape to follow; repeat for several")
    p.add_argument("-o", "--out", default="out/spec.json")
    p.add_argument("--report", help="write the fit report (segments and errors) to this file")
    p.add_argument("--stage-width", type=int, help="stage width of the spec (default: the video's)")
    p.set_defaults(fn=cmd_fit)

    p = sub.add_parser("gen", help="write an animation page from a motion spec")
    p.add_argument("spec")
    p.add_argument("-o", "--out", default="out/index.html")
    p.set_defaults(fn=cmd_gen)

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

    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
