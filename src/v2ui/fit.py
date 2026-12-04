"""Start, duration and easing of each step, fitted to a clip.

What a clip shows is how far the picture is from one key state to the next, frame by frame. That
is not the progress of the motion: a panel that slides in covers most of the picture's change in
part of its travel. So the page is first rendered once with every step played at constant speed.
That gives, for each step, the picture's change as a function of the motion's progress, the
*response* of the step. After that, what any start, duration and easing would look like is
arithmetic, and the three are chosen by least squares against the clip without rendering again.

Duration and easing have to be fitted together. On their own they trade off: a long ease-in-out
and a short linear move look alike in the middle, and fitting the duration alone under the wrong
easing gives a number that is far off while the picture looks close.
"""
from __future__ import annotations

import numpy as np


def _in_out(u: np.ndarray, power: int) -> np.ndarray:
    return np.where(u < 0.5, 2 ** (power - 1) * u ** power, 1 - (-2 * u + 2) ** power / 2)


# GSAP ease name -> progress of the motion as a function of the fraction of time elapsed
EASES = {
    "none": lambda u: u,
    "power1.out": lambda u: 1 - (1 - u) ** 2,
    "power2.out": lambda u: 1 - (1 - u) ** 3,
    "power3.out": lambda u: 1 - (1 - u) ** 4,
    "power1.in": lambda u: u ** 2,
    "power2.in": lambda u: u ** 3,
    "power1.inOut": lambda u: _in_out(u, 2),
    "power2.inOut": lambda u: _in_out(u, 3),
}
DURATIONS = np.round(np.geomspace(0.1, 3.0, 40), 3)


def calibration_timing(steps: int, duration: float) -> list[dict]:
    """Every step at constant speed in its own slot of the clip, with still time on both sides."""
    slot = duration / steps
    return [{"start": round(k * slot + 0.2 * slot, 3), "seconds": round(0.6 * slot, 3), "ease": "none"} for k in range(steps)]


def responses(distances: np.ndarray, runs: list[dict], timing: list[dict], fps: float) -> list[dict | None]:
    """From the frames of a calibration render: per step, the picture's change against the motion's progress.

    `distances` is observe.state_distances of the calibration frames, `runs` the order of states
    the steps go through, `timing` the calibration_timing the page was built with.
    Returns {"u": progress 0..1, "q": picture change 0..1} per step, None where the two states
    differ too little on screen.
    """
    out: list[dict | None] = []
    slot = len(distances) / fps / len(timing)
    for k, (a, b, when) in enumerate(zip(runs, runs[1:], timing)):
        i0, i1 = round(k * slot * fps), round((k + 1) * slot * fps)
        t = np.arange(i0, i1) / fps
        da, db = distances[i0:i1, a["state"]], distances[i0:i1, b["state"]]
        p = da / (da + db + 1e-9)
        before, after = p[t < when["start"]], p[t > when["start"] + when["seconds"]]
        if not len(before) or not len(after) or np.median(after) - np.median(before) < 0.05:
            out.append(None)
            continue
        lo, hi = float(np.median(before)), float(np.median(after))
        moving = (t >= when["start"]) & (t <= when["start"] + when["seconds"])
        u = np.concatenate([[0.0], (t[moving] - when["start"]) / when["seconds"], [1.0]])
        q = np.concatenate([[0.0], (p[moving] - lo) / (hi - lo), [1.0]])
        out.append({"u": u, "q": q})
    return out


def fit_step(curve: dict, response: dict, eases: dict | None = None) -> dict:
    """Start, duration and ease that best reproduce one step's observed curve. `error` is the RMS misfit."""
    eases = eases or EASES
    t, q = curve["t"], np.clip(curve["q"], -0.25, 1.25)
    starts = np.arange(t[0], t[-1], (t[1] - t[0]) / 2)                    # half-frame steps
    best = None
    for name, ease in eases.items():
        for seconds in DURATIONS:
            u = np.clip((t[None, :] - starts[:, None]) / seconds, 0.0, 1.0)
            predicted = np.interp(ease(u), response["u"], response["q"])
            error = ((predicted - q[None, :]) ** 2).mean(axis=1)
            i = int(error.argmin())
            if best is None or error[i] < best[0]:
                best = (float(error[i]), float(starts[i]), float(seconds), name)
    return {"start": round(best[1], 3), "seconds": round(best[2], 3), "ease": best[3], "error": round(best[0] ** 0.5, 4)}


def fit_steps(curves: list[dict | None], found: list[dict | None]) -> list[dict | None]:
    """fit_step for every step that could be measured in both the clip and the calibration render."""
    return [fit_step(c, r) if c is not None and r is not None else None for c, r in zip(curves, found)]
