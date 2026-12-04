import numpy as np
import pytest

from v2ui.check import static_check
from v2ui.codegen import generate
from v2ui.eases import CANDIDATES, ease, evaluate
from v2ui.extract import Target
from v2ui.fit import fit_track, keyframes, moving_runs, sample
from v2ui.spec import Element, Keyframe, MotionSpec, SpecError, Track

T = np.arange(0, 4, 1 / 24)


def tween(t, t0, t1, v0, v1, name):
    return np.where(t < t0, v0, np.where(t > t1, v1, v0 + (v1 - v0) * evaluate(name, (t - t0) / (t1 - t0))))


@pytest.mark.parametrize("name", CANDIDATES)
def test_every_candidate_ease_starts_at_0_and_ends_at_1(name):
    assert evaluate(name, [0.0, 1.0]) == pytest.approx([0.0, 1.0], abs=1e-3)


def test_ease_names_are_parsed_like_gsap():
    assert evaluate("power1.in", 0.5) == pytest.approx(0.25)
    assert evaluate("power2", 0.5) == pytest.approx(0.875)            # no suffix means .out
    assert evaluate("back.out(2.5)", 0.5) > evaluate("back.out", 0.5) > 1
    assert evaluate("none", 0.3) == pytest.approx(0.3)
    with pytest.raises(ValueError):
        ease("wobble.out")


@pytest.mark.parametrize("name", [
    "none", "power1.in", "power2.out", "power3.inOut", "power4.in", "sine.inOut", "expo.out", "circ.out",
    "back.out(2.5)", "bounce.out", "elastic.out(1,0.3)"])
def test_fit_recovers_the_ease_and_times_of_a_noisy_move(name):
    noise = np.random.default_rng(7).normal(0, 0.05, len(T))
    segments = fit_track(T, tween(T, 0.5, 1.4, 360, 560, name) + noise)
    assert len(segments) == 1
    s = segments[0]
    assert s.ease == name
    assert (s.t0, s.t1) == pytest.approx((0.5, 1.4), abs=0.01)
    assert (s.v0, s.v1) == pytest.approx((360, 560), abs=0.2)
    assert s.nrmse < 0.002


def test_fit_finds_separate_moves_and_the_holds_between_them():
    v = tween(T, 0.3, 1.5, 400, 640, "power3.inOut") + tween(T, 2.6, 3.8, 0, -240, "power2.in")
    segments = fit_track(T, v)
    assert [(s.ease, round(s.t0, 2), round(s.t1, 2)) for s in segments] == [
        ("power3.inOut", 0.3, 1.5), ("power2.in", 2.6, 3.8)]
    kfs = keyframes(segments, v[0])
    assert [(round(k.t, 2), k.value, k.ease) for k in kfs] == [
        (0.0, 400.0, "none"), (0.3, 400.0, "none"), (1.5, 640.0, "power3.inOut"),
        (2.6, 640.0, "none"), (3.8, 400.0, "power2.in")]
    assert np.abs(sample(kfs, T) - v).max() < 0.5


def test_a_move_that_goes_out_and_back_is_split_at_the_turn():
    v = tween(T, 0.5, 1.0, 0, 100, "power2.out") - tween(T, 1.0, 1.8, 0, 100, "power2.inOut")
    segments = fit_track(T, v)
    assert [s.ease for s in segments] == ["power2.out", "power2.inOut"]
    assert segments[0].t1 == pytest.approx(1.0, abs=0.05)
    assert np.abs(sample(keyframes(segments, 0.0), T) - v).max() < 3


def test_motion_no_ease_reproduces_is_kept_as_straight_lines_and_says_so():
    v = np.where((T > 1) & (T < 2), 50 * np.abs(np.sin((T - 1) * 9 * np.pi)) + 30 * (T - 1), 0.0)
    segments = fit_track(T, v)
    assert any(s.ease == "polyline" for s in segments)
    assert np.abs(sample(keyframes(segments, 0.0), T) - v).max() < 0.2 * np.ptp(v)


def test_a_still_track_and_noise_blips_have_no_segments():
    assert fit_track(T, np.full(len(T), 5.0)) == []
    noisy = 5.0 + np.random.default_rng(3).normal(0, 0.03, len(T))
    noisy[40] += 0.4
    assert fit_track(T, noisy) == []
    assert moving_runs(np.array([0, 0, 1, 2, 2, 2, 2, 3, 3.0]), 0.5) == [(1, 3), (6, 7)]


def test_a_jump_becomes_two_keyframes_at_the_same_time():
    kfs = [Keyframe(0, 0), Keyframe(1, 0), Keyframe(1, 1), Keyframe(2, 1)]
    assert list(sample(kfs, [0.5, 0.99, 1.0, 1.5])) == [0, 0, 1, 1]


def _spec():
    return MotionSpec(width=1280, height=720, duration=4, palette=["#101418"],
                      elements=[Element("card", "rect", attrs={"width": 280, "height": 180, "fill": "#3DDC97"}),
                                Element("dot", "circle", attrs={"r": 36, "fill": "#F5F0E6"})],
                      tracks=[Track("card", "x", [Keyframe(0, 400), Keyframe(0.3, 400), Keyframe(1.5, 640, "power3.inOut")]),
                              Track("card", "y", [Keyframe(0, 360)]),
                              Track("dot", "opacity", [Keyframe(0, 1), Keyframe(2, 1), Keyframe(2, 0)])])


def test_generated_page_meets_the_contract_and_uses_named_eases():
    page = generate(_spec())
    assert 'tl.to("#card", { x: 640, duration: 1.2, ease: "power3.inOut" }, 0.3);' in page
    assert 'tl.set("#dot", { opacity: 0 }, 2);' in page
    assert page.count("tl.to(") == 1                       # the hold is not a tween
    assert '"x": 400' in page and '"y": 360' in page       # starting values


def test_generated_page_passes_the_static_check(tmp_path):
    out = tmp_path / "index.html"
    out.write_text(generate(_spec()))
    res = static_check(out)
    assert res.ok and not res.warnings


def test_generator_refuses_what_it_cannot_draw():
    spec = _spec()
    spec.tracks.append(Track("card", "fill", [Keyframe(0, "#fff"), Keyframe(1, "#000")]))
    with pytest.raises(SpecError, match="cannot generate"):
        generate(spec)


def test_target_parsing():
    assert Target.parse("dot:#F5F0E6:circle") == Target("dot", "#F5F0E6", "circle")
    assert Target.parse("card:#3DDC97").kind == "rect"
    with pytest.raises(ValueError):
        Target.parse("card")
