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
