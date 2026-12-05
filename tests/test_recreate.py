"""Recreating an effect in code: the timed sheet, the scaffold, and what the contract check accepts."""
import subprocess

import numpy as np
import pytest
from PIL import Image

from v2ui.check import static_check
from v2ui.recreate import EFFECT_JS, scaffold, strip
import shutil


def have(tool):
    return shutil.which(tool) is not None

PAGE = '<!doctype html><html data-ready="1"><body><div data-v2ui="0">Row</div>\n</body></html>'


def _clip(path, colour, seconds=1):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c={colour}:s=320x180:r=10:d={seconds}",
                    "-pix_fmt", "yuv420p", str(path)], check=True)
    return path


def test_scaffold_attaches_the_script_and_never_overwrites_one_being_written(tmp_path):
    r = scaffold(PAGE, tmp_path / "code")
    html = (tmp_path / "code" / "index.html").read_text(encoding="utf-8")
    assert '<script src="effect.js"></script>' in html and "data-ready" not in html      # the script says when it is ready
    assert not r["script_kept"] and (tmp_path / "code" / "effect.js").read_text(encoding="utf-8") == EFFECT_JS
    (tmp_path / "code" / "effect.js").write_text("// my effect", encoding="utf-8")
    assert scaffold(PAGE, tmp_path / "code")["script_kept"]
    assert (tmp_path / "code" / "effect.js").read_text(encoding="utf-8") == "// my effect"
    with pytest.raises(ValueError):
        scaffold("<p>no body", tmp_path / "bad")


def test_the_scaffold_meets_the_page_contract_as_written(tmp_path):
    scaffold(PAGE, tmp_path)
    res = static_check(tmp_path / "index.html")              # reads effect.js too: it is part of the page
    assert res.ok and not res.warnings, (res.errors, res.warnings)


def test_a_page_that_loads_gsap_must_still_drive_it_from_a_timeline(tmp_path):
    scaffold(PAGE, tmp_path)
    page = tmp_path / "index.html"
    page.write_text(page.read_text(encoding="utf-8").replace(
        "<body>", '<body><script src="https://cdnjs.cloudflare.com/ajax/libs/gsap/3.12.5/gsap.min.js"></script>'), encoding="utf-8")
    assert any("single clock" in e for e in static_check(page).errors)


@pytest.mark.skipif(not have("ffmpeg"), reason="needs ffmpeg")
def test_strip_lays_out_one_clip_in_reading_order_and_two_clips_side_by_side(tmp_path):
    red, blue = _clip(tmp_path / "a.mp4", "red"), _clip(tmp_path / "b.mp4", "blue")
    one = strip([red], tmp_path / "one.png", every=0.25, width=160)
    assert one["times"] == [0.0, 0.25, 0.5, 0.75, 1.0] and one["cell"] == [160, 90]
    two = strip([red, blue], tmp_path / "two.png", every=0.5, width=160)
    sheet = np.asarray(Image.open(tmp_path / "two.png"))
    assert sheet.shape[:2] == (3 * (90 + 20 + 4) - 4, 2 * 164 - 4) and len(two["times"]) == 3      # a 20 px label band a row
    left, right = sheet[150, 80], sheet[150, 164 + 80]
    assert left[0] > 180 and left[2] < 60 and right[2] > 180 and right[0] < 60      # the first clip left, the second right


@pytest.mark.skipif(not have("ffmpeg"), reason="needs ffmpeg")
def test_strip_crops_to_the_part_asked_for_and_shifts_a_clip_that_starts_later(tmp_path):
    red = _clip(tmp_path / "a.mp4", "red", seconds=2)
    r = strip([red], tmp_path / "c.png", every=0.5, crop=(0, 0, 160, 45), width=160)
    assert r["cell"] == [160, 46] or r["cell"] == [160, 44]
    r = strip([red, red], tmp_path / "o.png", every=0.5, offsets=[0, 1.0])
    assert r["times"][-1] == 1.0                                # the shifted clip ends a second sooner
    with pytest.raises(ValueError):
        strip([red, red], tmp_path / "bad.png", offsets=[0])


@pytest.mark.skipif(not have("ffmpeg"), reason="needs ffmpeg")
def test_strip_labels_sit_above_the_picture_never_on_it(tmp_path):
    red = _clip(tmp_path / "a.mp4", "red")
    strip([red], tmp_path / "s.png", every=0.5, width=160, origin=0.5)
    sheet = np.asarray(Image.open(tmp_path / "s.png"))
    assert sheet[:20, :160].max(axis=2).min() == 0 or (sheet[:20, :160, 2] < 120).all()      # the band: black with yellow text
    picture = sheet[20:110, :160]
    assert (picture[..., 0] > 180).all() and (picture[..., 2] < 60).all()                    # all of the frame is still red
