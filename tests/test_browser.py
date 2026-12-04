"""End to end on the template page: needs ffmpeg, Chromium and the vendored GSAP."""
import shutil
from pathlib import Path

import pytest

from v2ui.browser import mirror_path

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "templates" / "index.html"
GSAP = "https://cdnjs.cloudflare.com/ajax/libs/gsap/3.12.5/gsap.min.js"

pytestmark = [
    pytest.mark.browser,
    pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg is not installed"),
    pytest.mark.skipif(mirror_path(GSAP) is None, reason="run scripts/setup_vendor.sh first"),
]


def test_template_meets_the_contract_in_a_browser():
    from v2ui.check import check
    res = check(TEMPLATE, runtime=True)
    assert res.errors == []
    assert res.stats["seam_end"] == 0 and res.stats["determinism"] == 0
    assert res.stats["start_vs_mid"] > 1


def test_a_render_matches_the_page_it_came_from(tmp_path):
    from v2ui.diff import diff
    from v2ui.render import render
    from v2ui.study import color_track, study

    video = tmp_path / "render.mp4"
    info = render(TEMPLATE, video)
    assert info["frames"] == 96

    report = diff(video, TEMPLATE, tmp_path / "diff", step=1.0)
    assert report["summary"]["max_diff"] < 2          # only video compression noise
    assert report["timing"]["correlation"] > 0.99
    assert report["timing"]["best_lag_frames"] == 0
    assert (tmp_path / "diff" / "sheet.png").exists()

    s = study(video, tmp_path / "study")
    assert (s["width"], s["height"], s["duration"]) == (1280, 720, 4.0)
    assert s["source_loops"]
    assert s["palette"][0]["share"] > 0.8

    track = color_track(video, "#3DDC97")
    assert len(track) == 96
    x0, _, x1, _ = track[0]["box"]
    assert abs((x0 + x1) / 2 - 400) < 6               # the card starts at x = 400
    x0, _, x1, _ = track[48]["box"]
    assert abs((x0 + x1) / 2 - 640) < 6               # and is at x = 640 two seconds in


def test_a_shifted_copy_is_reported_as_late(tmp_path):
    """The timing score must notice code that moves at the wrong moment."""
    from v2ui.diff import diff
    from v2ui.render import render

    late = tmp_path / "late.html"
    late.write_text(TEMPLATE.read_text().replace("}, 0.3)", "}, 0.55)").replace("}, 0.5)", "}, 0.75)")
                    .replace("}, 1.6)", "}, 1.85)"))
    video = tmp_path / "render.mp4"
    render(TEMPLATE, video)
    report = diff(video, late, tmp_path / "diff", step=1.0)
    assert report["timing"]["correlation"] < 0.9
    assert report["timing"]["best_lag_frames"] > 0


def test_python_eases_match_gsap(tmp_path):
    """The fitter's ease formulas are only useful if they are GSAP's."""
    import numpy as np
    from v2ui.browser import browser, open_page, serve
    from v2ui.eases import CANDIDATES, evaluate

    names = CANDIDATES + ["power2.inOut", "back.inOut(2)", "bounce.inOut", "elastic.in(1,0.3)", "elastic.inOut(1,0.45)"]
    (tmp_path / "e.html").write_text(f'<script src="{GSAP}"></script>')
    ps = [i / 40 for i in range(41)]
    with serve(tmp_path) as base, browser() as b:
        page, errors, _ = open_page(b, f"{base}/e.html", (200, 200))
        theirs = page.evaluate("([names, ps]) => names.map(n => ps.map(gsap.parseEase(n)))", [names, ps])
        page.close()
    assert errors == []
    for name, expected in zip(names, theirs):
        assert np.abs(evaluate(name, ps) - np.array(expected)).max() < 1e-6, name


def test_fit_recovers_the_template_eases_from_a_render(tmp_path):
    from v2ui.extract import Target, extract
    from v2ui.render import render

    video = tmp_path / "render.mp4"
    render(TEMPLATE, video)
    spec, report = extract(video, [Target("card", "#3DDC97"), Target("dot", "#F5F0E6", "circle")])
    found = {(t["element"], t["property"]): [(s["ease"], round(s["t0"], 1), round(s["t1"], 1)) for s in t["segments"]]
             for t in report["tracks"]}
    # what templates/index.html says, in its own words
    assert found[("card", "x")] == [("power3.inOut", 0.3, 1.5), ("power3.inOut", 2.6, 3.8)]
    assert found[("dot", "y")] == [("bounce.out", 0.5, 1.3), ("power2.out", 2.8, 3.7)]
    assert ("back.out(2.5)", 1.6, 2.4) in found[("card", "scaleY")]
    assert found[("dot", "x")] == [] and found[("card", "y")] == []
    x = next(t for t in report["tracks"] if (t["element"], t["property"]) == ("card", "x"))
    assert x["keyframes"] <= 6 and x["max_error"] < 1.0


def test_spec_to_page_to_video_and_back(tmp_path):
    """Generate a page from a spec, film it, fit the film: the spec that comes back is the one that went in."""
    from v2ui.check import check
    from v2ui.codegen import write
    from v2ui.diff import diff
    from v2ui.extract import Target, extract
    from v2ui.render import render
    from v2ui.spec import Element, Keyframe, MotionSpec, Track

    K = Keyframe
    spec = MotionSpec(
        width=1280, height=720, duration=5, palette=["#101418"],
        elements=[Element("card", "rect", attrs={"width": 240, "height": 160, "fill": "#3DDC97"}),
                  Element("dot", "circle", attrs={"r": 40, "fill": "#F5F0E6"})],
        tracks=[Track("card", "x", [K(0, 300), K(0.4, 300), K(1.4, 900, "expo.out"), K(3.0, 900), K(4.2, 300, "power2.inOut")]),
                Track("card", "y", [K(0, 200)]),
                Track("card", "scaleX", [K(0, 1), K(1.8, 1), K(2.6, 1.5, "elastic.out(1,0.3)"), K(3.0, 1.5), K(3.6, 1, "power1.in")]),
                Track("dot", "x", [K(0, 640)]),
                Track("dot", "y", [K(0, 520), K(0.5, 520), K(1.5, 360, "back.out(2.5)"), K(2.5, 360), K(3.5, 520, "bounce.out")])])
    page = write(spec, tmp_path / "a" / "index.html")
    assert check(page, runtime=True).errors == []

    video = tmp_path / "a.mp4"
    render(page, video)
    back, report = extract(video, [Target("card", "#3DDC97"), Target("dot", "#F5F0E6", "circle")])

    def moves(s, element, prop):
        kfs = next(t for t in s.tracks if (t.element, t.property) == (element, prop)).keyframes
        return [(round(a.t, 1), round(b.t, 1), b.ease) for a, b in zip(kfs, kfs[1:]) if a.value != b.value]

    for element, prop in [("card", "x"), ("card", "scaleX"), ("dot", "y")]:
        assert moves(back, element, prop) == moves(spec, element, prop), (element, prop)
    assert all(t["polyline_segments"] == 0 for t in report["tracks"])

    again = write(back, tmp_path / "b" / "index.html")
    result = diff(video, again, tmp_path / "diff", step=0.5)
    assert result["summary"]["max_diff"] < 2
    assert result["timing"]["correlation"] > 0.99
