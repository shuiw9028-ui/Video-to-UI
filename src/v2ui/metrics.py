"""Image and motion similarity between a source video and the rendered code.

Appearance and timing are scored separately, because code that looks right in every still can
still move at the wrong moments.
"""
from __future__ import annotations

import numpy as np


def mean_abs_diff(a: np.ndarray, b: np.ndarray) -> float:
    """Mean absolute per-channel difference: 0 (identical) to 255."""
    return float(np.abs(a.astype(np.int16) - b.astype(np.int16)).mean())


def ssim(a: np.ndarray, b: np.ndarray, block: int = 8) -> float:
    """Mean structural similarity over non-overlapping blocks of the luma channel: 1 is identical."""
    def luma(x: np.ndarray) -> np.ndarray:
        x = x.astype(np.float64)
        return 0.299 * x[..., 0] + 0.587 * x[..., 1] + 0.114 * x[..., 2]

    ya, yb = luma(a), luma(b)
    h, w = (ya.shape[0] // block) * block, (ya.shape[1] // block) * block

    def blocks(y: np.ndarray) -> np.ndarray:
        return y[:h, :w].reshape(h // block, block, w // block, block).swapaxes(1, 2).reshape(-1, block * block)

    pa, pb = blocks(ya), blocks(yb)
    mu_a, mu_b = pa.mean(1), pb.mean(1)
    var_a, var_b = pa.var(1), pb.var(1)
    cov = ((pa - mu_a[:, None]) * (pb - mu_b[:, None])).mean(1)
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    score = ((2 * mu_a * mu_b + c1) * (2 * cov + c2)) / ((mu_a ** 2 + mu_b ** 2 + c1) * (var_a + var_b + c2))
    return float(score.mean())


def motion_profile(frames: np.ndarray) -> np.ndarray:
    """How much the picture changes between consecutive frames: one value per frame step."""
    f = frames.astype(np.int16)
    return np.abs(f[1:] - f[:-1]).mean(axis=(1, 2, 3))


def profile_correlation(a: np.ndarray, b: np.ndarray) -> float:
    """Pearson correlation of two motion profiles: 1 means motion happens at the same moments.

    Returns 0 when either profile is constant (nothing moves, or it moves uniformly).
    """
    n = min(len(a), len(b))
    a, b = a[:n].astype(np.float64), b[:n].astype(np.float64)
    if n < 2 or a.std() < 1e-9 or b.std() < 1e-9:
        return 0.0
    return float(np.corrcoef(a, b)[0, 1])


def best_lag(a: np.ndarray, b: np.ndarray, max_lag: int = 12) -> tuple[int, float]:
    """Shift of b against a (in frames) that best aligns the two motion profiles, and its correlation.

    A positive lag means the code moves later than the source.
    """
    best = (0, profile_correlation(a, b))
    for lag in range(-max_lag, max_lag + 1):
        if lag == 0:
            continue
        x, y = (a[:-lag], b[lag:]) if lag > 0 else (a[-lag:], b[:lag])
        score = profile_correlation(x, y)
        if score > best[1]:
            best = (lag, score)
    return best


def clip_spikes(profile: np.ndarray) -> np.ndarray:
    """Motion profile with spikes capped at 1.5 x the 75th percentile of the frames that move.

    A hard cut changes the whole picture in one frame, many times more than any eased motion, and
    would decide a Pearson correlation on its own. Capped, it counts as one more moving frame.
    """
    moving = profile[profile > 1e-6]
    return profile if len(moving) == 0 else np.minimum(profile, 1.5 * np.percentile(moving, 75))


def source_step(profile: np.ndarray, max_step: int = 4, min_moving: int = 8) -> tuple[int, int]:
    """How many frames the source holds each picture for, and the index of the first new picture.

    A clip made at 12 fps and stored at 24 fps changes on every second frame only. Its profile
    then jumps between zero and a doubled value, and correlates badly with smooth code however
    right the code is. Returns (1, 0) for a source that changes on every frame, or when too few
    frames move to tell. Held pictures must be near-identical: noise added after the frames were
    repeated hides the pattern.
    """
    positive = profile[profile > 1e-6]
    if len(positive) < min_moving:
        return 1, 0
    moving = np.flatnonzero(profile > 0.1 * np.percentile(positive, 90))
    if len(moving) < min_moving:
        return 1, 0
    for step in range(max_step, 1, -1):
        counts = np.bincount(moving % step, minlength=step)
        if counts.max() >= 0.95 * len(moving):
            # profile[i] is the change from frame i to i + 1, so the new picture is frame i + 1
            return step, int(counts.argmax() + 1) % step
    return 1, 0


def timing(source: np.ndarray, code: np.ndarray, fps: float) -> dict:
    """Timing report for two frame stacks of the same clock, both of shape (n, h, w, 3).

    `correlation` compares the two motion profiles at the rate the source really changes at, with
    hard cuts capped. `raw_correlation` is the plain frame-by-frame figure, kept for comparison.
    """
    n = min(len(source), len(code))
    source, code = source[:n], code[:n]
    raw_a, raw_b = motion_profile(source), motion_profile(code)
    step, first = source_step(raw_a)
    if step > 1:
        source, code = source[first::step], code[first::step]
    a, b = clip_spikes(motion_profile(source)), clip_spikes(motion_profile(code))
    lag, lag_score = best_lag(a, b, max_lag=max(1, round(fps / step / 2)))
    return {"fps": fps, "frames": n, "source_step": step, "effective_fps": round(fps / step, 3),
            "correlation": round(profile_correlation(a, b), 4),
            "raw_correlation": round(profile_correlation(raw_a, raw_b), 4),
            "best_lag_frames": lag * step, "best_lag_correlation": round(lag_score, 4)}
