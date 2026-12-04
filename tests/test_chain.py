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
