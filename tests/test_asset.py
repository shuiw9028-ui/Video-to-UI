"""The asset route: a clip kept as the effect between two page states."""
import shutil
import subprocess

import numpy as np
import pytest
from PIL import Image

from v2ui.asset import active_span, build_effect


def _state(colour, size=(320, 180)):
    img = np.zeros((size[1], size[0], 3), dtype=np.int16)
    img[40:140, 60:260] = colour
    return img


def test_only_the_part_of_the_clip_where_something_happens_is_kept():
    a, b = _state((40, 200, 150)), _state((230, 230, 60))
    frames = np.stack([a] * 12 + [(a * (1 - k / 9) + b * (k / 9)).astype(np.int16) for k in range(10)] + [b] * 14)
    start, end = active_span(frames, a, b, margin=0)
    assert 11 <= start <= 13 and 20 <= end <= 22          # the cross-fade is frames 12..21
    wide = active_span(frames, a, b, margin=2)
    assert wide == (start - 2, end + 2)
    assert active_span(np.stack([a] * 5), a, a) == (0, 5)  # nothing happens: keep it all rather than nothing


@pytest.mark.browser
@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg is not installed")
def test_an_effect_page_rests_on_the_page_states_and_plays_the_clip_between(tmp_path):
    from v2ui.browser import browser, open_anim, serve

    size = (320, 180)
    a = np.zeros((180, 320, 3), dtype=np.uint8)
    a[40:140, 60:160] = (40, 200, 150)
    b = np.zeros((180, 320, 3), dtype=np.uint8)
    b[40:140, 160:260] = (230, 230, 60)
    Image.fromarray(a).save(tmp_path / "a.png")
    Image.fromarray(b).save(tmp_path / "b.png")
    mid = np.zeros((180, 320, 3), dtype=np.uint8)
    mid[20:160, 100:220] = (255, 80, 200)                  # something that is in neither state
    for i, frame in enumerate([a] * 6 + [mid] * 12 + [b] * 6):
        Image.fromarray(frame).save(tmp_path / f"in{i:03d}.png")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", "24", "-i", str(tmp_path / "in%03d.png"),
                    "-c:v", "libx264", "-pix_fmt", "yuv444p", "-crf", "8", str(tmp_path / "clip.mp4")], check=True)

    out = tmp_path / "fx"
    r = build_effect(tmp_path / "clip.mp4", tmp_path / "a.png", tmp_path / "b.png", out, size=size, hold=0.5)
    assert r["clip_frames"] == 24 and 12 <= r["frames"] <= 18                 # the still ends are dropped
    assert r["alignment"] == {"scale": 1.0, "dx": 0.0, "dy": 0.0}
    assert len(list((out / "frames").glob("f*.jpg"))) == r["frames"]

    with serve(out) as base, browser() as bw:
        page = open_anim(bw, out / "index.html", base, out, size)
        assert page.errors == [] and page.duration == pytest.approx(1.0 + r["frames"] / 24, abs=0.01)
        start, middle, end = page.shot(0.0), page.shot(0.5 + r["frames"] / 48), page.shot(page.duration)
        page.close()
    assert np.abs(start.astype(int) - a).mean() < 2 and np.abs(end.astype(int) - b).mean() < 2   # the page's own states
    assert np.abs(middle.astype(int) - mid).mean() < 12                                           # the clip, in between

    # a protected rectangle stays the page even where the clip shows something else
    build_effect(tmp_path / "clip.mp4", tmp_path / "a.png", tmp_path / "b.png", out, size=size, hold=0.5,
                 protect=[(0, 0, 320, 60)])
    with serve(out) as base, browser() as bw:
        page = open_anim(bw, out / "index.html", base, out, size)
        middle = page.shot(0.5 + r["frames"] / 48)
        page.close()
    assert np.abs(middle[:60].astype(int) - a[:60]).mean() < 2                   # the top band: the page
    assert np.abs(middle[70:].astype(int) - mid[70:]).mean() < 12                # below it: the clip
