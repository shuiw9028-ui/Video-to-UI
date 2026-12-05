"""Read a generated clip for the two things it can be trusted on: which key states it passes
through, in what order, and roughly when.

The clip is first laid over the page: a generated clip is usually the page slightly scaled and
shifted as a whole. Then every frame is labelled with the key state it is closest to.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

from .video import all_frames, probe

WORK = (640, 360)      # alignment is found at this size
SIZE = (320, 180)      # frames are compared at this size
BORDER = 10            # left out on every side after aligning: the shift wraps the edges around


def _gray(x: np.ndarray) -> np.ndarray:
    g = x.astype(np.float64).mean(axis=-1)
    return g - g.mean()


def _scaled(frame: np.ndarray, scale: float) -> np.ndarray:
    """`frame` (h, w, 3 uint8) resized by `scale` about its centre, on a canvas of the same size."""
    h, w = frame.shape[:2]
    nw, nh = max(8, round(w * scale)), max(8, round(h * scale))
    img = Image.fromarray(frame).resize((nw, nh), Image.BICUBIC)
    canvas = Image.new("RGB", (w, h))
    canvas.paste(img, ((w - nw) // 2, (h - nh) // 2))
    return np.asarray(canvas)


def find_alignment(frame: np.ndarray, target: np.ndarray) -> tuple[float, int, int]:
    """Scale and whole-pixel shift (dx, dy) that best lay `frame` over `target`, by cross-correlation."""
    ft = np.fft.rfft2(_gray(target))
    norm_t = np.linalg.norm(_gray(target))
    best = (-1.0, 1.0, 0, 0)
    for scale in np.arange(0.96, 1.0401, 0.004):
        g = _gray(_scaled(frame, float(scale)))
        corr = np.fft.irfft2(ft * np.conj(np.fft.rfft2(g)), s=g.shape)
        dy, dx = np.unravel_index(int(corr.argmax()), corr.shape)
        value = float(corr.max() / (np.linalg.norm(g) * norm_t + 1e-9))
        if value > best[0]:
            h, w = g.shape
            best = (value, float(scale), int(dx - w if dx > w // 2 else dx), int(dy - h if dy > h // 2 else dy))
    return best[1], best[2], best[3]


def apply_alignment(frames: np.ndarray, scale: float, dx: int, dy: int) -> np.ndarray:
    return np.stack([np.roll(_scaled(f, scale), (dy, dx), axis=(0, 1)) for f in frames])


def halve(frames: np.ndarray) -> np.ndarray:
    """Frames at WORK size down to SIZE by averaging 2x2 blocks."""
    n, h, w, c = frames.shape
    return frames.reshape(n, h // 2, 2, w // 2, 2, c).mean(axis=(2, 4)).astype(np.int16)


def still(path: str | Path) -> np.ndarray:
    return np.asarray(Image.open(path).convert("RGB").resize(SIZE, Image.BOX)).astype(np.int16)


def aligned_frames(clip: str | Path, first_image: str | Path) -> tuple[np.ndarray, dict]:
    """The clip's frames at SIZE, laid over the page by the transform that fits its first frame."""
    frames = all_frames(clip, WORK)
    target = np.asarray(Image.open(first_image).convert("RGB").resize(WORK, Image.BOX))
    scale, dx, dy = find_alignment(frames[0], target)
    k = 1280 / WORK[0]
    return halve(apply_alignment(frames, scale, dx, dy)), {"scale": round(scale, 3), "dx": round(dx * k), "dy": round(dy * k)}


def changing(states: list[np.ndarray], threshold: int = 12) -> np.ndarray | None:
    """The pixels (inside the border) where the state images differ from one another, or None if hardly any do."""
    b = BORDER
    stack = np.stack([s[b:-b, b:-b] for s in states]).astype(np.int16)
    mask = (stack.max(axis=0) - stack.min(axis=0)).max(axis=-1) > threshold
    return mask if mask.mean() > 0.001 else None


def state_distances(frames: np.ndarray, states: list[np.ndarray], focus: bool = False) -> np.ndarray:
    """Mean absolute difference of every frame to every state image: shape (frames, states).

    With focus=True only the pixels where the states differ from one another are compared. Two
    states that differ in a small part of the picture are then told apart by that part alone,
    instead of being lost in the noise of everything that stays the same.
    """
    b = BORDER
    inner = frames[:, b:-b, b:-b]
    mask = changing(states) if focus else None
    if mask is None:
        return np.stack([np.abs(inner - s[b:-b, b:-b]).mean(axis=(1, 2, 3)) for s in states], axis=1)
    return np.stack([np.abs(inner[:, mask] - s[b:-b, b:-b][mask]).mean(axis=(1, 2)) for s in states], axis=1)


def element_regions(states: list[dict], keys: list[str], stage: tuple[int, int]) -> dict[str, np.ndarray]:
    """For each element, the pixels it accounts for: everywhere its box is in any state.

    Masks are in the cropped frame state_distances compares (SIZE minus BORDER on every side).
    Where boxes overlap, a pixel goes to the smallest element, so a panel sliding over a dimming
    page is read on its own pixels and the page on the rest. Elements left with almost no pixels
    are dropped.
    """
    b = BORDER
    h, w = SIZE[1] - 2 * b, SIZE[0] - 2 * b
    sx, sy = SIZE[0] / stage[0], SIZE[1] / stage[1]
    covers, areas = {}, {}
    for key in keys:
        mask = np.zeros((h, w), dtype=bool)
        for state in states:
            x, y, bw, bh = state[key]["box"]
            x0, y0 = int(np.floor(x * sx)) - b, int(np.floor(y * sy)) - b
            x1, y1 = int(np.ceil((x + bw) * sx)) - b, int(np.ceil((y + bh) * sy)) - b
            mask[max(0, y0):max(0, y1), max(0, x0):max(0, x1)] = True
        covers[key], areas[key] = mask, int(mask.sum())
    owner = np.full((h, w), -1)
    order = sorted(keys, key=lambda k: -areas[k])              # smallest painted last, so it wins
    for n, key in enumerate(order):
        owner[covers[key]] = n
    regions = {key: owner == n for n, key in enumerate(order)}
    return {key: m for key, m in regions.items() if m.sum() >= 12}


def region_distances(frames: np.ndarray, states: list[np.ndarray], region: np.ndarray) -> np.ndarray:
    """state_distances over one region only (a mask from element_regions)."""
    b = BORDER
    inner = frames[:, b:-b, b:-b]
    return np.stack([np.abs(inner[:, region] - s[b:-b, b:-b][region]).mean(axis=(1, 2)) for s in states], axis=1)


def state_runs(distances: np.ndarray, fps: float, shortest: float = 0.15) -> list[dict]:
    """Stretches of time during which one state is the closest: [{state, start, end}], in order.

    Stretches shorter than `shortest` seconds are frames in the middle of a transition that happen
    to resemble some other state; they are given to the stretch before them.
    """
    labels = distances.argmin(axis=1)
    runs: list[list[int]] = []                     # [state, first frame, end frame]
    for i, label in enumerate(labels):
        if runs and runs[-1][0] == label:
            runs[-1][2] = i + 1
        else:
            runs.append([int(label), i, i + 1])
    kept: list[list[int]] = []
    for state, a, b in runs:
        if kept and ((b - a) / fps < shortest or kept[-1][0] == state):
            kept[-1][2] = b
        else:
            kept.append([state, a, b])
    return [{"state": s, "start": round(a / fps, 3), "end": round(b / fps, 3)} for s, a, b in kept]


def progress_curves(distances: np.ndarray, runs: list[dict], fps: float) -> list[dict | None]:
    """For each step between runs, how far the picture is from one state to the next, frame by frame.

    {"t": seconds, "q": 0 at the first state to 1 at the next}, over the two runs the step joins.
    The way is measured on the picture (distance to the two state images), not on any property.
    None where the two states differ too little on screen to tell.
    """
    out: list[dict | None] = []
    for a, b in zip(runs, runs[1:]):
        i0, i1 = round(a["start"] * fps), round(b["end"] * fps)
        da, db = distances[i0:i1, a["state"]], distances[i0:i1, b["state"]]
        p = da / (da + db + 1e-9)
        na = max(1, round((a["end"] - a["start"]) * fps))
        if na >= len(p):
            out.append(None)
            continue
        lo, hi = float(np.median(p[:na])), float(np.median(p[na:]))
        if hi - lo < 0.05:
            out.append(None)
            continue
        out.append({"t": (i0 + np.arange(len(p))) / fps, "q": (p - lo) / (hi - lo)})
    return out


def observe_frames(frames: np.ndarray, states: list[np.ndarray], fps: float, focus: bool = False) -> dict:
    """Runs and spans of frames already at SIZE and already laid over the page."""
    distances = state_distances(frames, states, focus)
    runs = state_runs(distances, fps)
    return {"fps": fps, "closest": [round(float(v), 2) for v in distances.min(axis=0)],
            "runs": runs, "curves": progress_curves(distances, runs, fps)}


def observe(clip: str | Path, state_images: list[str | Path], focus: bool = False) -> dict:
    """Order and timing of the key states in a clip. The first image is the state the clip starts in."""
    info = probe(clip)
    frames, alignment = aligned_frames(clip, state_images[0])
    seen = observe_frames(frames, [still(p) for p in state_images], info["fps"], focus)
    return {**seen, "seconds": info["duration"], "alignment": alignment}
