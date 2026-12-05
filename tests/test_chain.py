"""Key states + observed order -> spec -> page: the pieces on their own, then end to end in a browser."""
import shutil

import numpy as np
import pytest

from v2ui.browser import mirror_path
from v2ui.build import compile_page, kind_of, retimed, spec_from_states
from v2ui.observe import apply_alignment, find_alignment, state_runs
from v2ui.snapshot import changed, decompose

GSAP = "https://cdnjs.cloudflare.com/ajax/libs/gsap/3.12.5/gsap.min.js"
REST = {"x": 0.0, "y": 0.0, "scaleX": 1.0, "scaleY": 1.0, "rotation": 0.0, "opacity": 1.0, "height": 40.0, "width": 80.0}


def _el(label, **over):
    return {"label": label, "origin": "50% 50%", **REST, **over}


def test_a_computed_transform_is_read_as_position_scale_and_rotation():
    assert decompose("none") == {"x": 0.0, "y": 0.0, "scaleX": 1.0, "scaleY": 1.0, "rotation": 0.0}
    got = decompose("matrix(0, 2, -2, 0, 30, -40)")              # scaled by 2, turned a quarter
    assert (got["x"], got["y"]) == (30.0, -40.0)
    assert got["scaleX"] == pytest.approx(2) and got["scaleY"] == pytest.approx(2) and got["rotation"] == pytest.approx(90)


def test_only_what_differs_between_two_states_is_reported():
    a = {"0": _el("div.card"), "1": _el("aside.drawer", x=-340.0)}
    b = {"0": _el("div.card"), "1": _el("aside.drawer")}
    assert changed(a, b) == {"1": {"x": (-340.0, 0.0)}}
    assert changed(a, a) == {}


def test_changes_are_sorted_into_arriving_leaving_and_moving():
    assert kind_of({"x": (-340.0, 0.0)}) == "enter"
    assert kind_of({"opacity": (0.0, 1.0), "scaleX": (0.92, 1.0)}) == "enter"
    assert kind_of({"x": (0.0, -340.0)}) == "exit"
    assert kind_of({"height": (68.0, 0.0), "opacity": (1.0, 0.0)}) == "exit"
    assert kind_of({"scaleX": (1.0, 1.4)}) == "move"


def _states():
    closed = {"0": _el("div.page"), "1": _el("aside.drawer", x=-340.0)}
    opened = {"0": _el("div.page", opacity=0.5), "1": _el("aside.drawer")}
    return [closed, opened]


def test_a_spec_follows_the_observed_order_and_holds_between_steps():
    runs = [{"state": 0, "start": 0.0, "end": 1.2}, {"state": 1, "start": 1.2, "end": 3.0},
            {"state": 0, "start": 3.0, "end": 4.0}]
    spec = spec_from_states(_states(), runs, (1280, 720), 4.0)
    # each step starts half its longest duration before the states switch: 1.2 - 0.45 / 2, then 3.0 - 0.45 / 2
    assert [s.description for s in spec.shots] == ["state 1 to state 2", "state 2 to state 1"]
    drawer = next(t for t in spec.tracks if (t.element, t.property) == ("1", "x"))
    assert [(k.t, k.value) for k in drawer.keyframes] == [(0.0, -340.0), (0.975, -340.0), (1.425, 0.0), (2.775, 0.0), (3.075, -340.0)]
    assert [k.ease for k in drawer.keyframes[2:]] == ["power3.out", "none", "power2.in"]
    assert {e.id: e.description for e in spec.elements} == {"0": "div.page", "1": "aside.drawer"}
    later = spec_from_states(_states(), runs, (1280, 720), 4.0, shifts=[0.1, -0.2])
    assert [s.start for s in later.shots] == [1.075, 2.575]


def test_timing_is_corrected_by_when_the_rebuilt_page_changes_state():
    observed = [{"state": 0, "start": 0.0}, {"state": 1, "start": 1.3}, {"state": 0, "start": 3.5}]
    rebuilt = [{"state": 0, "start": 0.0}, {"state": 1, "start": 1.1}, {"state": 0, "start": 3.6}]
    assert retimed([0.0, 0.0], observed, rebuilt) == [0.2, -0.1]
    assert retimed([0.0, 0.0], observed, rebuilt[:2]) is None        # a state is missing: nothing to line up


def test_frames_are_grouped_into_the_states_they_are_closest_to():
    d = np.full((48, 2), 9.0)
    d[:20, 0] = 1.0            # 20 frames nearest state 0
    d[20, 1] = 1.0             # one stray frame mid-transition
    d[21:23, 0] = 1.0
    d[23:, 1] = 1.0            # then state 1
    assert state_runs(d, 24.0) == [{"state": 0, "start": 0.0, "end": 0.958}, {"state": 1, "start": 0.958, "end": 2.0}]


def test_a_shrunk_and_shifted_frame_is_laid_back_over_the_page():
    rng = np.random.default_rng(1)
    page = np.zeros((180, 320, 3), dtype=np.uint8)
    for _ in range(40):                                              # blocks, like UI panels
        x, y = rng.integers(0, 280), rng.integers(0, 150)
        page[y:y + rng.integers(8, 30), x:x + rng.integers(10, 40)] = rng.integers(40, 255, 3)
    from v2ui.observe import _scaled
    clip = np.roll(_scaled(page, 0.98), (-3, -5), axis=(0, 1))       # 2% smaller, moved up and left
    scale, dx, dy = find_alignment(clip, page)
    assert scale == pytest.approx(1.02, abs=0.005) and (dx, dy) == (5, 3)
    back = apply_alignment(clip[None], scale, dx, dy)[0]
    inner = (slice(12, -12), slice(12, -12))
    assert np.abs(back[inner].astype(int) - page[inner].astype(int)).mean() < np.abs(clip[inner].astype(int) - page[inner].astype(int)).mean() / 3


def test_the_compiled_page_carries_the_spec_and_the_contract():
    runs = [{"state": 0, "start": 0.0, "end": 1.2}, {"state": 1, "start": 1.2, "end": 3.0}]
    spec = spec_from_states(_states(), runs, (1280, 720), 3.0)
    html = compile_page(spec, "<!doctype html><html><body><aside data-v2ui=\"1\"></aside></body></html>")
    assert "window.anim" in html and "gsap.min.js" in html and '"property": "x"' in html and html.count("</body>") == 1
    with pytest.raises(ValueError):
        compile_page(spec, "<p>no body</p>")


PAGE = """<!doctype html><html><head><style>
body { margin: 0; background: #111 } #box { width: 100px; height: 60px; background: #3DDC97 }
</style></head><body><div id="wrap"><div id="box"></div></div>
<script src="%s"></script><script>
const tl = gsap.timeline({ paused: true });
gsap.set('#box', { x: 20, y: 30, opacity: 0.2 });
tl.to('#box', { x: 400, y: 30, opacity: 1, scale: 1.5, duration: 1, ease: 'none' }, 1).set({}, {}, 3);
window.anim = { tl, duration: 3, seek(t) { tl.pause(); tl.time(t, false); }, play() {}, pause() {} };
document.fonts.ready.then(() => { anim.seek(0); document.documentElement.dataset.ready = '1'; });
</script></body></html>""" % GSAP


@pytest.mark.browser
@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg is not installed")
@pytest.mark.skipif(mirror_path(GSAP) is None, reason="run scripts/setup_vendor.sh first")
def test_a_page_rebuilt_from_two_snapshots_ends_where_the_original_does(tmp_path):
    from v2ui.browser import browser, open_anim, serve
    from v2ui.snapshot import base_html, read_state

    (tmp_path / "src.html").write_text(PAGE, encoding="utf-8")
    with serve(tmp_path) as base, browser() as b:
        anim = open_anim(b, tmp_path / "src.html", base, tmp_path, (640, 360))
        start = read_state(anim.page)
        html = base_html(anim.page)
        anim.seek(3)
        end = read_state(anim.page)
        anim.close()
        box = next(k for k, v in start.items() if v["label"] == "#box")
        assert (start[box]["x"], end[box]["x"], end[box]["scaleX"]) == (20.0, 400.0, 1.5)
        assert "<script" not in html and 'data-v2ui="' in html

        runs = [{"state": 0, "start": 0.0, "end": 1.5}, {"state": 1, "start": 1.5, "end": 3.0}]
        spec = spec_from_states([start, end], runs, (640, 360), 3.0)
        assert sorted(t.property for t in spec.tracks) == ["opacity", "scaleX", "scaleY", "x"]     # y never changes
        (tmp_path / "index.html").write_text(compile_page(spec, html), encoding="utf-8")

        rebuilt = open_anim(b, tmp_path / "index.html", base, tmp_path, (640, 360))
        assert rebuilt.errors == []
        assert read_state(rebuilt.page)[box] == start[box]
        rebuilt.seek(3)
        assert read_state(rebuilt.page)[box] == end[box]
        rebuilt.seek(0)
        assert read_state(rebuilt.page)[box] == start[box]          # seeking back restores the first state
        rebuilt.close()


# --- fitting start, duration and ease to a clip (fit.py) ---------------------------------------

def _response():
    """A step whose picture changes fast at first: half the change in the first fifth of the motion."""
    import numpy as np
    u = np.linspace(0, 1, 41)
    return {"u": u, "q": u ** 0.43}


def _curve(ease, start, seconds, noise=0.0, fps=24.0, length=4.0):
    import numpy as np
    from v2ui.fit import EASES
    t = np.arange(round(length * fps)) / fps
    r = _response()
    q = np.interp(EASES[ease](np.clip((t - start) / seconds, 0, 1)), r["u"], r["q"])
    return {"t": t, "q": q + np.random.default_rng(3).normal(0, noise, len(t))}


@pytest.mark.parametrize("ease,start,seconds", [("none", 1.0, 1.7), ("power2.inOut", 1.0, 0.6), ("power3.out", 0.5, 0.9)])
def test_the_start_duration_and_ease_of_a_step_are_recovered_together(ease, start, seconds):
    from v2ui.fit import fit_step
    got = fit_step(_curve(ease, start, seconds), _response())
    assert got["ease"] == ease
    assert got["start"] == pytest.approx(start, abs=0.05) and got["seconds"] == pytest.approx(seconds, rel=0.1)
    # With noise the start and the direction of the ease survive. The duration survives for a linear
    # or symmetric ease; for an ease-out its long, nearly still tail is lost in the noise, so a
    # shorter, gentler ease-out fits as well and the duration is not pinned down.
    noisy = fit_step(_curve(ease, start, seconds, noise=0.03), _response())
    assert noisy["start"] == pytest.approx(start, abs=0.15) and noisy["ease"].split(".")[-1] == ease.split(".")[-1]
    if not ease.endswith(".out"):
        assert noisy["seconds"] == pytest.approx(seconds, rel=0.35)


def test_a_step_that_cannot_be_measured_is_left_to_the_defaults():
    from v2ui.fit import fit_steps
    assert fit_steps([None, _curve("none", 1.0, 1.0)], [_response(), None]) == [None, None]


def test_the_response_is_read_from_a_constant_speed_render():
    from v2ui.fit import calibration_timing, responses
    timing = calibration_timing(2, 8.0)
    assert timing == [{"start": 0.8, "seconds": 2.4, "ease": "none"}, {"start": 4.8, "seconds": 2.4, "ease": "none"}]
    fps, n = 24.0, 192
    t = np.arange(n) / fps
    d = np.zeros((n, 2))
    for k, (near, far) in enumerate([(0, 1), (1, 0)]):                # step 1 goes 0 -> 1, step 2 back
        i = slice(k * 96, (k + 1) * 96)
        u = np.clip((t[i] - timing[k]["start"]) / 2.4, 0, 1) ** 2     # the picture lags the motion
        d[i, near], d[i, far] = 10 * u + 0.5, 10 * (1 - u) + 0.5
    runs = [{"state": 0}, {"state": 1}, {"state": 0}]
    first, second = responses(d, runs, timing, fps)
    for found in (first, second):
        assert found["q"][0] == 0 and found["q"][-1] == 1
        assert np.interp(0.5, found["u"], found["q"]) == pytest.approx(0.25, abs=0.06)   # 0.5 squared
    assert responses(np.full((n, 2), 3.0), runs, timing, fps) == [None, None]            # nothing changes on screen


def test_a_step_can_be_given_its_start_duration_and_ease_outright():
    runs = [{"state": 0, "start": 0.0, "end": 1.2}, {"state": 1, "start": 1.2, "end": 3.0}]
    spec = spec_from_states(_states(), runs, (1280, 720), 4.0, timing=[{"start": 0.5, "seconds": 1.7, "ease": "none"}])
    assert [(s.start, s.end) for s in spec.shots] == [(0.5, 2.2)]
    for track in spec.tracks:                                         # every track of the step shares it
        assert [(k.t, k.ease) for k in track.keyframes[1:]] == [(0.5, "none"), (2.2, "none")]


def test_the_progress_between_two_states_is_read_frame_by_frame():
    from v2ui.observe import progress_curves
    n = 96
    d = np.zeros((n, 2))
    move = np.clip((np.arange(n) - 24) / 24, 0, 1)                    # frames 24..48
    d[:, 0], d[:, 1] = 8 * move + 1, 8 * (1 - move) + 1
    runs = [{"state": 0, "start": 0.0, "end": 1.5}, {"state": 1, "start": 1.5, "end": 4.0}]
    curve = progress_curves(d, runs, 24.0)[0]
    assert curve["q"][10] == pytest.approx(0) and curve["q"][60] == pytest.approx(1)
    assert 0.2 < curve["q"][36] < 0.8 and curve["t"][36] == 1.5
    assert progress_curves(np.ones((n, 2)), runs, 24.0) == [None]


@pytest.mark.browser
@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg is not installed")
@pytest.mark.skipif(mirror_path(GSAP) is None, reason="run scripts/setup_vendor.sh first")
def test_the_chain_recovers_when_how_long_and_how_a_recorded_step_moves(tmp_path):
    """Source page -> its recording -> states + recording -> spec: the step comes back as it was made."""
    from v2ui.browser import browser, open_anim, serve
    from v2ui.chain import capture_states, rebuild
    from v2ui.render import render
    from v2ui.snapshot import read_state
    from v2ui.spec import MotionSpec

    (tmp_path / "src.html").write_text(PAGE, encoding="utf-8")          # the box moves from 1 s to 2 s, linearly
    render(tmp_path / "src.html", tmp_path / "clip.mp4", size=(640, 360))
    out = tmp_path / "built"
    with serve(tmp_path) as base, browser() as b:
        states, html, images, seconds = capture_states(b, base, tmp_path, tmp_path / "src.html", (640, 360), [0.0, 3.0], out)
        assert seconds == 3 and [p.name for p in images] == ["state1.png", "state2.png"]
        report = rebuild(b, base, tmp_path, states, html, images, tmp_path / "clip.mp4", (640, 360), seconds, out)
        assert report["order"] == [1, 2] == report["rebuilt_order"] and report["built"]
        step = report["steps"][0]
        assert step["from_clip"] and step["ease"] == "none"
        assert step["start"] == pytest.approx(1.0, abs=0.1) and step["seconds"] == pytest.approx(1.0, rel=0.15)

        spec = MotionSpec.load(out / "spec.json")
        assert {t.property for t in spec.tracks} == {"x", "opacity", "scaleX", "scaleY"}
        page = open_anim(b, out / "index.html", base, tmp_path, (640, 360))
        page.seek(3)
        box = next(k for k, v in states[1].items() if v["label"] == "#box")
        assert read_state(page.page)[box] == states[1][box]
        page.close()


# --- elements timed on their own within a step ---------------------------------------------------

def test_overlapping_elements_each_get_their_own_part_of_the_picture():
    from v2ui.observe import BORDER, SIZE, element_regions
    page = {**_el("div.backdrop"), "box": [0, 0, 1280, 720]}
    hidden = {**_el("aside.drawer"), "box": [-340, 64, 340, 656]}          # off screen in the first state
    shown = {**_el("aside.drawer"), "box": [0, 64, 340, 656]}
    dot = {**_el("i.dot"), "box": [600, 300, 4, 4]}                        # too small to measure
    states = [{"0": page, "1": hidden, "2": dot}, {"0": page, "1": shown, "2": dot}]
    regions = element_regions(states, ["0", "1", "2"], (1280, 720))
    assert set(regions) == {"0", "1"}
    h, w = SIZE[1] - 2 * BORDER, SIZE[0] - 2 * BORDER
    assert regions["1"].shape == (h, w) and not (regions["0"] & regions["1"]).any()
    assert regions["1"][100, 30] and not regions["1"][100, 200]            # the drawer is the left 340 px, below the bar
    assert regions["0"][100, 200] and regions["0"][2, 30]                  # the page is everything else


def test_elements_of_a_step_can_keep_their_own_times():
    runs = [{"state": 0, "start": 0.0, "end": 1.2}, {"state": 1, "start": 1.2, "end": 3.0}]
    timing = [{"start": 1.0, "seconds": 0.8, "ease": "power2.out",
               "elements": {"1": {"start": 1.3, "seconds": 0.5, "ease": "power3.out"}}}]
    spec = spec_from_states(_states(), runs, (1280, 720), 4.0, timing=timing)
    drawer = next(t for t in spec.tracks if t.element == "1")
    page = next(t for t in spec.tracks if t.element == "0")
    assert [(k.t, k.ease) for k in drawer.keyframes[1:]] == [(1.3, "none"), (1.8, "power3.out")]    # its own
    assert [(k.t, k.ease) for k in page.keyframes[1:]] == [(1.0, "none"), (1.8, "power2.out")]      # the step's
    assert [(s.start, s.end) for s in spec.shots] == [(1.0, 1.8)]


def test_a_step_given_only_its_start_keeps_the_default_durations_and_eases():
    runs = [{"state": 0, "start": 0.0, "end": 1.2}, {"state": 1, "start": 1.2, "end": 3.0}]
    spec = spec_from_states(_states(), runs, (1280, 720), 4.0, timing=[{"start": 2.0}])
    drawer = next(t for t in spec.tracks if t.element == "1")
    assert [(k.t, k.ease) for k in drawer.keyframes[1:]] == [(2.0, "none"), (2.45, "power3.out")]   # an entrance
    timed = spec_from_states(_states(), runs, (1280, 720), 4.0, timing=[{"start": 2.0, "seconds": 1.0}])
    assert [(k.t, k.ease) for k in next(t for t in timed.tracks if t.element == "1").keyframes[1:]] == [(2.0, "none"), (3.0, "power3.out")]
