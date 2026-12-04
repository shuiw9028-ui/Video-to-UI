import numpy as np
import pytest

from v2ui import metrics
from v2ui.browser import mirror_path
from v2ui.check import static_check
from v2ui.pipeline import Orchestrator, Outcome, PipelineError, Stage, TRANSITIONS
from v2ui.spec import Element, Keyframe, MotionSpec, SpecError, Track
from v2ui.study import palette
from v2ui.workspace import Workspace


def test_identical_frames_score_perfect():
    a = np.random.default_rng(0).integers(0, 255, (64, 96, 3), dtype=np.uint8)
    assert metrics.mean_abs_diff(a, a) == 0
    assert metrics.ssim(a, a) == pytest.approx(1.0)


def test_different_frames_score_worse():
    a = np.zeros((64, 96, 3), dtype=np.uint8)
    b = np.full((64, 96, 3), 255, dtype=np.uint8)
    assert metrics.mean_abs_diff(a, b) == 255
    assert metrics.ssim(a, b) < 0.1


def test_best_lag_finds_a_delayed_motion():
    profile = np.zeros(60)
    profile[20:25] = [1, 4, 9, 4, 1]
    late = np.roll(profile, 3)
    assert metrics.profile_correlation(profile, profile) == pytest.approx(1.0)
    assert metrics.best_lag(profile, late) == (3, pytest.approx(1.0))


def test_static_profiles_do_not_correlate():
    assert metrics.profile_correlation(np.zeros(10), np.zeros(10)) == 0.0


def _moving_block(ease, cut: bool = False, frames: int = 96) -> np.ndarray:
    """A block that slides across between frames 10 and 40, with an optional hard cut at frame 60."""
    out = np.zeros((frames, 27, 48, 3), dtype=np.uint8)
    cols = np.arange(48)
    for i in range(frames):
        x = 4 + 30 * ease(min(1.0, max(0.0, (i - 10) / 30)))
        cover = np.clip(np.minimum(cols + 1, x + 10) - np.maximum(cols, x), 0, 1)   # anti-aliased edges
        if cut and i >= 60:
            out[i] = 200
        out[i, 8:19] = np.maximum(out[i, 8:19], (cover * 255).astype(np.uint8)[None, :, None])
    return out


def _smooth(p):
    return p * p * (3 - 2 * p)


def _ease_out(p):
    return 1 - (1 - p) ** 3


def test_a_hard_cut_does_not_hide_wrong_easing():
    source = _moving_block(_smooth, cut=True)
    right = metrics.timing(source, _moving_block(_smooth, cut=True), 24)
    wrong = metrics.timing(source, _moving_block(_ease_out, cut=True), 24)
    assert right["correlation"] == pytest.approx(1.0)
    assert wrong["raw_correlation"] > 0.98      # the cut alone decides the plain correlation
    assert wrong["correlation"] < 0.8


def test_a_source_that_holds_frames_is_compared_at_its_real_rate():
    code = _moving_block(_smooth)
    held = np.repeat(code[::2], 2, axis=0)      # a 12 fps clip stored at 24 fps
    t = metrics.timing(held, code, 24)
    assert (t["source_step"], t["effective_fps"]) == (2, 12)
    assert t["raw_correlation"] < 0.8           # right code, poor plain score
    assert t["correlation"] > 0.99
    assert metrics.timing(np.repeat(code[::3], 3, axis=0), code, 24)["source_step"] == 3


def test_an_ordinary_source_is_compared_frame_by_frame():
    code = _moving_block(_smooth, cut=True)
    assert metrics.source_step(metrics.motion_profile(code)) == (1, 0)
    assert metrics.source_step(np.zeros(40)) == (1, 0)


def test_palette_reports_flat_colors_by_share():
    frame = np.zeros((10, 10, 3), dtype=np.uint8)
    frame[:, :] = (0, 123, 225)
    frame[:3, :] = (243, 222, 0)
    assert palette([frame]) == [{"hex": "#007BE1", "share": 0.7}, {"hex": "#F3DE00", "share": 0.3}]


def _spec(**kw):
    base = dict(width=1920, height=1080, duration=4, elements=[Element("card", "rect")],
                tracks=[Track("card", "x", [Keyframe(0, 0), Keyframe(1, 100, "power2.out")])])
    base.update(kw)
    return MotionSpec(**base)


def test_spec_round_trips_through_json(tmp_path):
    spec = _spec()
    spec.save(tmp_path / "spec.json")
    assert MotionSpec.load(tmp_path / "spec.json") == spec


@pytest.mark.parametrize("bad", [
    dict(tracks=[Track("ghost", "x", [])]),
    dict(tracks=[Track("card", "wobble", [])]),
    dict(tracks=[Track("card", "x", [Keyframe(2, 0), Keyframe(1, 1)])]),
    dict(tracks=[Track("card", "x", [Keyframe(0, 0), Keyframe(9, 1)])]),
    dict(elements=[Element("card", "rect"), Element("card", "circle")]),
    dict(duration=0),
])
def test_spec_rejects_inconsistent_data(bad):
    with pytest.raises(SpecError):
        _spec(**bad).validate()


def test_workspace_versions_and_links_artifacts(tmp_path):
    ws = Workspace(tmp_path / "run")
    src, folder = ws.new("source", note="first take")
    (folder / "clip.mp4").write_bytes(b"x")
    study, _ = ws.new("study", parents=[src.ref])
    src2, _ = ws.new("source")
    assert (src.ref, study.ref, src2.ref) == ("source/v001", "study/v001", "source/v002")
    reopened = Workspace(tmp_path / "run")
    assert reopened.latest("source").ref == "source/v002"
    assert reopened.get("study/v001").parents == ["source/v001"]
    assert (reopened.path("source/v001") / "clip.mp4").exists()
    with pytest.raises(KeyError):
        ws.new("spec", parents=["study/v009"])
    with pytest.raises(ValueError):
        ws.new("notes")


def test_every_stage_can_reach_delivery():
    reach = {Stage.DELIVER}
    while True:
        more = {s for s, nxt in TRANSITIONS.items() if reach & set(nxt)} - reach
        if not more:
            break
        reach |= more
    assert reach == set(Stage)


def test_orchestrator_follows_back_edges_then_delivers(tmp_path):
    verify_results = iter([Stage.CODE, Stage.SPEC, Stage.DELIVER])
    forward = {Stage.INTENT: Stage.GENERATE, Stage.GENERATE: Stage.STUDY, Stage.STUDY: Stage.SPEC,
               Stage.SPEC: Stage.CODE, Stage.CODE: Stage.VERIFY}
    handlers = {s: (lambda ws, hist, n=n: Outcome(n)) for s, n in forward.items()}
    handlers[Stage.VERIFY] = lambda ws, hist: Outcome(next(verify_results), "worst frame at 3.5 s")
    steps = Orchestrator(Workspace(tmp_path), handlers).run()
    assert [s.stage for s in steps] == [
        Stage.INTENT, Stage.GENERATE, Stage.STUDY, Stage.SPEC, Stage.CODE, Stage.VERIFY,
        Stage.CODE, Stage.VERIFY, Stage.SPEC, Stage.CODE, Stage.VERIFY]


def test_orchestrator_refuses_moves_the_state_machine_does_not_allow(tmp_path):
    handlers = {Stage.INTENT: lambda ws, hist: Outcome(Stage.CODE)}
    with pytest.raises(PipelineError, match="intent may not go to code"):
        Orchestrator(Workspace(tmp_path), handlers).run()


def test_orchestrator_stops_a_loop_that_never_delivers(tmp_path):
    handlers = {Stage.CODE: lambda ws, hist: Outcome(Stage.VERIFY),
                Stage.VERIFY: lambda ws, hist: Outcome(Stage.CODE)}
    with pytest.raises(PipelineError, match="without delivering"):
        Orchestrator(Workspace(tmp_path), handlers, max_steps=6).run(Stage.CODE)


def test_cdn_urls_map_to_vendored_files(tmp_path, monkeypatch):
    monkeypatch.setenv("V2UI_VENDOR", str(tmp_path))
    local = tmp_path / "gsap-3.12.5" / "dist" / "gsap.min.js"
    local.parent.mkdir(parents=True)
    local.write_text("//")
    assert mirror_path("https://cdnjs.cloudflare.com/ajax/libs/gsap/3.12.5/gsap.min.js") == local
    assert mirror_path("https://cdnjs.cloudflare.com/ajax/libs/gsap/3.12.5/Flip.min.js") is None
    assert mirror_path("https://example.com/gsap.min.js") is None


PAGE = """<html><body><svg viewBox="0 0 100 100"></svg>
<script src="https://cdnjs.cloudflare.com/ajax/libs/gsap/3.12.5/gsap.min.js"></script>
<script>const tl = gsap.timeline(); const qs = new URLSearchParams(location.search);
window.anim = { tl, duration: 1, seek(t) {}, play() {}, pause() {} };
if (qs.has('t')) {} else if (!qs.has('external')) {} document.documentElement.dataset.ready = '1';%s
</script></body></html>"""


def test_static_check_accepts_a_page_that_meets_the_contract(tmp_path):
    page = tmp_path / "index.html"
    page.write_text(PAGE % "")
    res = static_check(page)
    assert res.ok and not res.warnings


@pytest.mark.parametrize("extra, message", [
    ('</script><video src="a.mp4"></video><script>', "<video>"),
    ('</script><script src="https://evil.example/x.js"></script><script>', "external script not allowed"),
    ("ctx.drawImage(frame, 0, 0);", "canvas drawImage"),
])
def test_static_check_rejects_embedded_video_and_unknown_scripts(tmp_path, extra, message):
    page = tmp_path / "index.html"
    page.write_text(PAGE % extra)
    res = static_check(page)
    assert not res.ok and any(message in e for e in res.errors)


def test_static_check_warns_about_unseeded_randomness(tmp_path):
    page = tmp_path / "index.html"
    page.write_text(PAGE % "const r = Math.random();")
    res = static_check(page)
    assert res.ok and any("Math.random()" in w for w in res.warnings)
