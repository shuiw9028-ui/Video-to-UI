"""Fit measured motion to named eases.

A track is one number per frame: the x of a shape, its width, and so on. Fitting finds when the
value moves, and for each move the GSAP ease, start time and end time that reproduce it best.
The result is a short list of keyframes a person can read and retime, instead of a table with
one number per frame.

A move that no ease reproduces is split in two at the best frame; if that does not help either
it is kept as straight-line keyframes and marked "polyline", so nothing is silently made up.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np

from .eases import CANDIDATES, evaluate
from .spec import Keyframe

GOOD_FIT = 0.03      # error, as a share of the distance moved, under which an ease is accepted


@dataclass
class Segment:
    t0: float
    t1: float
    v0: float
    v1: float
    ease: str            # a GSAP ease name, or "polyline"
    rmse: float          # in the track's own units
    nrmse: float         # rmse as a share of the distance moved
    points: list | None = None   # [t, v] corners, for polyline segments only

    def to_dict(self) -> dict:
        d = asdict(self)
        return {k: (round(v, 4) if isinstance(v, float) else v) for k, v in d.items() if v is not None}


def moving_runs(v: np.ndarray, eps: float, merge_gap: int = 2) -> list[tuple[int, int]]:
    """Frame ranges (first, last) between which the value changes. Short pauses are bridged."""
    moving = np.abs(np.diff(v)) > eps
    runs: list[list[int]] = []
    for i in np.flatnonzero(moving):
        if runs and i - runs[-1][1] <= merge_gap:
            runs[-1][1] = i + 1
        else:
            runs.append([i, i + 1])
    return [(a, b) for a, b in runs]


def _model(t, t0, t1, v0, v1, name):
    return v0 + (v1 - v0) * evaluate(name, (t - t0) / max(t1 - t0, 1e-9))


def _search(t, v, v0, v1, starts, ends, name):
    """Lowest-error (rmse, ease, t0, t1) for one ease over the start and end times given."""
    best = (np.inf, name, float(starts[0]), float(ends[0]))
    for t0 in starts:
        for t1 in ends:
            if t1 - t0 < 1e-6:
                continue
            err = float(np.sqrt(np.mean((_model(t, t0, t1, v0, v1, name) - v) ** 2)))
            if err < best[0]:
                best = (err, name, float(t0), float(t1))
    return best


def _fit_move(t, v, a, b, v0, v1, lo, hi, dt, free_start=True, free_end=True) -> Segment:
    """Fit one move between frames a and b. lo and hi bound the frames that belong to it."""
    w0, w1 = max(lo, a - 8), min(hi, b + 12)
    tt, vv = t[w0:w1 + 1], v[w0:w1 + 1]
    half = dt / 2
    starts = np.arange(max(t[lo], t[a] - 8 * dt), t[a] + 4 * dt + 1e-9, half) if free_start else [t[a]]
    ends = np.arange(t[b] - 6 * dt, min(t[hi], t[b] + 12 * dt) + 1e-9, half) if free_end else [t[b]]
    coarse = sorted(_search(tt, vv, v0, v1, starts, ends, name) for name in CANDIDATES)
    # refine the times of the leading eases to a tenth of a frame, then compare them
    step = np.arange(-half, half + 1e-9, dt / 10)
    fine = [_search(tt, vv, v0, v1, t0 + step if free_start else [t0], t1 + step if free_end else [t1], name)
            for _, name, t0, t1 in coarse[:8]]
    lowest = min(f[0] for f in fine)
    span = abs(v1 - v0)
    # the simplest ease that fits about as well as the best one
    close = [f for f in fine if f[0] <= max(lowest * 1.15, lowest + 0.002 * span)]
    err, name, t0, t1 = min(close, key=lambda f: CANDIDATES.index(f[1]))
    return Segment(t0, t1, float(v0), float(v1), name, err, err / span if span else np.inf)


def _polyline(t, v, a, b, tol) -> list[list[float]]:
    """Corners of the straight-line path through frames a..b that stays within tol of the data."""
    keep = [a, b]
    stack = [(a, b)]
    while stack:
        i, j = stack.pop()
        if j - i < 2:
            continue
        line = v[i] + (v[j] - v[i]) * (t[i:j + 1] - t[i]) / (t[j] - t[i])
        k = int(np.argmax(np.abs(v[i:j + 1] - line)))
        if abs(v[i + k] - line[k]) > tol:
            keep.append(i + k)
            stack += [(i, i + k), (i + k, j)]
    return [[float(t[i]), float(v[i])] for i in sorted(set(keep))]


def fit_track(t, v, eps: float | None = None) -> list[Segment]:
    """Segments that reproduce the track v sampled at times t (seconds, evenly spaced).

    `eps` is the change between two frames that counts as movement; the default suits values
    measured to a fraction of a pixel.
    """
    t, v = np.asarray(t, dtype=float), np.asarray(v, dtype=float)
    if len(v) < 3:
        return []
    dt = float(t[1] - t[0])
    if eps is None:
        # movement must stand clear of the frame-to-frame noise seen while the value is at rest
        rest = float(np.percentile(np.abs(np.diff(v)), 25))
        eps = max(0.15, 0.001 * float(np.ptp(v)), min(5 * rest, 0.01 * float(np.ptp(v))))
    runs = [(a, b) for a, b in moving_runs(v, eps) if np.ptp(v[a:b + 1]) > 3 * eps]
    segments: list[Segment] = []
    for n, (a, b) in enumerate(runs):
        lo = runs[n - 1][1] if n else 0
        hi = runs[n + 1][0] if n + 1 < len(runs) else len(v) - 1
        # the values at rest on either side: a few frames clear of the move, where eased tails have settled
        s0, s1 = max(lo, a - 6), min(hi, b + 6)
        v0 = float(np.median(v[s0:min(s0 + 3, a + 1)]))
        v1 = float(np.median(v[max(s1 - 2, b):s1 + 1]))
        if b - a <= 3 and abs(v1 - v0) <= 2 * eps:
            continue                                  # a blip that comes straight back is noise
        tol = max(2 * eps, GOOD_FIT * float(np.ptp(v[a:b + 1])))
        whole = _fit_move(t, v, a, b, v0, v1, lo, hi, dt) if abs(v1 - v0) > 2 * eps else None
        if whole and whole.nrmse <= GOOD_FIT:
            segments.append(whole)
            continue
        pair = _split(t, v, a, b, v0, v1, lo, hi, dt, eps)
        if pair and all(s.nrmse <= GOOD_FIT * 1.5 for s in pair):
            segments += pair
            continue
        pts = _polyline(t, v, a, b, tol)
        line = np.interp(t[a:b + 1], [p[0] for p in pts], [p[1] for p in pts])
        err = float(np.sqrt(np.mean((line - v[a:b + 1]) ** 2)))
        span = float(np.ptp(v[a:b + 1])) or 1.0
        segments.append(Segment(float(t[a]), float(t[b]), float(v[a]), float(v[b]), "polyline", err, err / span, pts))
    return segments


def _split(t, v, a, b, v0, v1, lo, hi, dt, eps):
    """Two eased moves that meet inside a..b, or None. Tried at turning points and velocity dips."""
    if b - a < 6:
        return None
    speed = np.abs(np.diff(v[a:b + 1]))
    inner = np.arange(3, b - a - 2)
    if len(inner) == 0:
        return None
    turning = [a + i for i in inner if (v[a + i] - v[a + i - 1]) * (v[a + i + 1] - v[a + i]) < 0]
    slow = [a + int(i) for i in inner[np.argsort(speed[inner])[:3]]]
    best = None
    for k in dict.fromkeys(turning + slow):
        vk = float(v[k])
        if abs(vk - v0) <= 2 * eps or abs(v1 - vk) <= 2 * eps:
            continue
        first = _fit_move(t, v, a, k, v0, vk, lo, k, dt, free_end=False)
        second = _fit_move(t, v, k, b, vk, v1, k, hi, dt, free_start=False)
        score = max(first.nrmse, second.nrmse)
        if best is None or score < best[0]:
            best = (score, [first, second])
    return best[1] if best else None


def keyframes(segments: list[Segment], start_value: float, digits: int = 2, start_time: float = 0.0,
              out: list[Keyframe] | None = None) -> list[Keyframe]:
    """Keyframes for a MotionSpec track: a hold up to each move, then the move with its ease.

    Pass `out` and `start_time` to continue an earlier stretch of the same track: the value then
    jumps to `start_value` at `start_time` (two keyframes at the same time).
    """
    def add(t, value, ease="none"):
        t, value = round(max(t, out[-1].t), 3), round(value, digits)
        if t == out[-1].t and value == out[-1].value:
            return
        out.append(Keyframe(t, value, ease))

    if out is None:
        out = [Keyframe(round(start_time, 3), round(start_value, digits))]
    else:
        add(start_time, out[-1].value)
        add(start_time, start_value)
    for s in segments:
        if s.ease == "polyline":
            for pt, pv in s.points:
                add(pt, pv)
            continue
        add(s.t0, out[-1].value)          # hold until the move starts
        if abs(s.v0 - out[-1].value) > 0.02 * abs(s.v1 - s.v0):
            add(s.t0, s.v0)               # a jump: two keyframes at the same time
        add(s.t1, s.v1, s.ease)
    return out


def sample(kfs: list[Keyframe], t) -> np.ndarray:
    """The value of a keyframe track at times t, as GSAP would play it."""
    t = np.asarray(t, dtype=float)
    out = np.full(t.shape, float(kfs[0].value))
    for prev, cur in zip(kfs, kfs[1:]):
        after = t >= cur.t
        out[after] = cur.value
        if cur.t > prev.t:
            during = (t >= prev.t) & (t < cur.t)
            p = (t[during] - prev.t) / (cur.t - prev.t)
            out[during] = prev.value + (cur.value - prev.value) * evaluate(cur.ease, p)
    return out
