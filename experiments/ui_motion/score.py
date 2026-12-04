"""Score the generated clips of the UI motion experiment against the real pages.

    python experiments/ui_motion/score.py            # every clip under out/<case>/<settings>/
        Prints one line per clip, writes results.json next to this file and, for each clip,
        <clip>_sheet.png: the reference above the generated clip at eight moments.

What is measured, all on 320 px wide frames (differences are mean absolute, 0 to 255):

    anchor_first, anchor_last   the clip's first frame against the given first frame, and its last
                                against the given last frame. `floor_*` is the same for the reference
                                clip: what video encoding alone costs.
    static_drift                over the pixels that never change in the reference, how far the clip
                                is from the given first frame, averaged over time: text and layout
                                that should have stayed put.
    static_flicker              over the same pixels, how much the clip changes from frame to frame.
    start, seconds              when the transition starts and how long it takes, from the progress
                                between the two given frames: from the last frame within 10% of the start
                                to the last frame short of 90% of the way. `ref_*` is the
                                same for the reference.
    overshoot                   how far progress goes past the end state before settling (0 = none).
    cuts                        frames where the whole picture jumps.
    timing                      v2ui's timing correlation with the reference; below about 0.95 means
                                the motion happens at different moments (see docs/experiments/metric_ceiling.md).

    align, aligned              a generated clip is usually the page slightly scaled and shifted as a
                                whole. `align` is the scale and shift (in pixels of the 1280 px stage)
                                that best lays its first frame over the given first frame; `aligned`
                                repeats the anchors, the static drift and the transition after applying
                                them to every frame, leaving out a border. What remains is difference in
                                content: blur, colour, things that should not be there.

None of this says whether a clip looks right. It says where it differs from the page it was asked
to animate; a person still has to look at the sheets.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from v2ui import metrics
from v2ui.video import all_frames, probe

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
SIZE = (320, 180)
CUT = 25.0            # a frame-to-frame change this large over the whole picture is a cut
STATIC = 6            # a reference pixel that varies less than this over the clip counts as static
BORDER = 10           # pixels left out on every side after aligning: the shift wraps the edges around


def still(path: Path) -> np.ndarray:
    return np.asarray(Image.open(path).convert("RGB").resize(SIZE, Image.BOX)).astype(np.int16)


def transition(frames: np.ndarray, first: np.ndarray, last: np.ndarray, fps: float) -> dict:
    """Start, length and overshoot of the move from `first` to `last`, read off the frames."""
    d_first = np.abs(frames - first).mean(axis=(1, 2, 3))
    d_last = np.abs(frames - last).mean(axis=(1, 2, 3))
    raw = d_first / (d_first + d_last + 1e-9)
    half = max(1, int(fps / 2))
    lo, hi = float(np.median(raw[:half])), float(np.median(raw[-half:]))
    if hi - lo < 0.05:
        return {"start": None, "seconds": None, "overshoot": 0.0}
    p = (raw - lo) / (hi - lo)
    # The last frame still at the start and the last frame not yet at the end: a first crossing
    # would be set off by noise when the two given frames differ little.
    before, unfinished = np.flatnonzero(p <= 0.1), np.flatnonzero(p < 0.9)
    begin = int(before[-1]) + 1 if len(before) else 0
    end = int(unfinished[-1]) + 1 if len(unfinished) else 0
    start = float(begin / fps) if begin < len(p) else None
    seconds = float((end - begin) / fps) if start is not None and end > begin else None
    return {"start": None if start is None else round(start, 2),
            "seconds": None if seconds is None else round(seconds, 2),
            "overshoot": round(max(0.0, float(p.max()) - 1.0), 2)}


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
    best = (-1.0, 1.0, 0, 0)
    for scale in np.arange(0.96, 1.0401, 0.004):
        g = _gray(_scaled(frame, float(scale)))
        corr = np.fft.irfft2(ft * np.conj(np.fft.rfft2(g)), s=g.shape)
        dy, dx = np.unravel_index(int(corr.argmax()), corr.shape)
        value = float(corr.max() / (np.linalg.norm(g) * np.linalg.norm(_gray(target)) + 1e-9))
        if value > best[0]:
            h, w = g.shape
            best = (value, float(scale), int(dx - w if dx > w // 2 else dx), int(dy - h if dy > h // 2 else dy))
    return best[1], best[2], best[3]


def apply_alignment(frames: np.ndarray, scale: float, dx: int, dy: int) -> np.ndarray:
    return np.stack([np.roll(_scaled(f, scale), (dy, dx), axis=(0, 1)) for f in frames])


def halve(frames: np.ndarray) -> np.ndarray:
    """Frames at 640x360 down to SIZE by averaging 2x2 blocks."""
    n, h, w, c = frames.shape
    return frames.reshape(n, h // 2, 2, w // 2, 2, c).mean(axis=(2, 4)).astype(np.int16)


def aligned_scores(clip: Path, case_dir: Path, ref: np.ndarray, fps: float) -> tuple[dict, dict]:
    big = (SIZE[0] * 2, SIZE[1] * 2)
    gen = all_frames(clip, big)
    first_big = np.asarray(Image.open(case_dir / "first.png").convert("RGB").resize(big, Image.BOX))
    scale, dx, dy = find_alignment(gen[0], first_big)
    gen = halve(apply_alignment(gen, scale, dx, dy))
    first, last = still(case_dir / "first.png"), still(case_dir / "last.png")
    b = BORDER
    inner = (slice(None), slice(b, -b), slice(b, -b))
    static = ((ref.max(axis=0) - ref.min(axis=0)).max(axis=-1) < STATIC)[b:-b, b:-b]
    g, f, l = gen[inner], first[b:-b, b:-b], last[b:-b, b:-b]
    out = {"anchor_first": round(float(np.abs(g[0] - f).mean()), 2),
           "anchor_last": round(float(np.abs(g[-1] - l).mean()), 2),
           "static_drift": round(float(np.abs(g - f)[:, static].mean()), 2)}
    out.update(transition(g, f, l, fps))
    k = 1280 / big[0]
    return {"scale": round(scale, 3), "dx": round(dx * k), "dy": round(dy * k)}, out


def score_clip(clip: Path, case_dir: Path) -> dict:
    info, ref_info = probe(clip), probe(case_dir / "reference.mp4")
    gen = all_frames(clip, SIZE).astype(np.int16)
    ref = all_frames(case_dir / "reference.mp4", SIZE).astype(np.int16)
    first, last = still(case_dir / "first.png"), still(case_dir / "last.png")
    static = (ref.max(axis=0) - ref.min(axis=0)).max(axis=-1) < STATIC
    moved = np.abs(gen[1:] - gen[:-1])
    n = min(len(gen), len(ref))
    row = {
        "size": [info["width"], info["height"]], "frames": len(gen), "fps": info["fps"],
        "anchor_first": round(float(np.abs(gen[0] - first).mean()), 2),
        "anchor_last": round(float(np.abs(gen[-1] - last).mean()), 2),
        "floor_first": round(float(np.abs(ref[0] - first).mean()), 2),
        "floor_last": round(float(np.abs(ref[-1] - last).mean()), 2),
        "static_share": round(float(static.mean()), 3),
        "static_drift": round(float(np.abs(gen - first)[:, static].mean()), 2),
        "static_flicker": round(float(moved[:, static].mean()), 2),
        "cuts": int((moved.mean(axis=(1, 2, 3)) > CUT).sum()),
        "timing": metrics.timing(ref[:n].astype(np.uint8), gen[:n].astype(np.uint8), ref_info["fps"])["correlation"],
    }
    row.update(transition(gen, first, last, info["fps"]))
    row.update({f"ref_{k}": v for k, v in transition(ref, first, last, ref_info["fps"]).items() if k != "overshoot"})
    row["align"], row["aligned"] = aligned_scores(clip, case_dir, ref, info["fps"])
    sheet(clip, case_dir, info, ref_info)
    return row


def sheet(clip: Path, case_dir: Path, info: dict, ref_info: dict, width: int = 480, moments: int = 8) -> None:
    """Reference (top row) and generated clip (bottom row) at the same moments, around the transition."""
    w, h = width, round(width * 9 / 16)
    gen, ref = all_frames(clip, (w, h)), all_frames(case_dir / "reference.mp4", (w, h))
    times = np.linspace(0.9, 2.6, moments)
    out = Image.new("RGB", (moments * (w + 4), 2 * h + 4), (70, 70, 70))
    for i, t in enumerate(times):
        out.paste(Image.fromarray(ref[min(len(ref) - 1, round(t * ref_info["fps"]))]), (i * (w + 4), 0))
        out.paste(Image.fromarray(gen[min(len(gen) - 1, round(t * info["fps"]))]), (i * (w + 4), h + 4))
    out.save(clip.with_name(clip.stem + "_sheet.png"))


def main() -> int:
    results = []
    for clip in sorted(OUT.glob("*/*/*.mp4")):
        case_dir = clip.parent.parent
        if not (case_dir / "reference.mp4").exists():
            continue
        row = {"case": case_dir.name, "settings": clip.parent.name, "clip": clip.name, **score_clip(clip, case_dir)}
        results.append(row)
        print(f"{row['case']:10s} {row['settings']:34s} first {row['anchor_first']:5.2f} last {row['anchor_last']:5.2f}  "
              f"drift {row['static_drift']:5.2f} flicker {row['static_flicker']:4.2f}  "
              f"start {row['start']} (ref {row['ref_start']})  takes {row['seconds']} (ref {row['ref_seconds']})  "
              f"overshoot {row['overshoot']}  cuts {row['cuts']}  timing {row['timing']}", flush=True)
        print(f"{'':45s} aligned {row['align']}: first {row['aligned']['anchor_first']:5.2f} "
              f"last {row['aligned']['anchor_last']:5.2f}  drift {row['aligned']['static_drift']:5.2f}  "
              f"start {row['aligned']['start']}  takes {row['aligned']['seconds']}", flush=True)
    (HERE / "results.json").write_text(json.dumps(results, indent=1), encoding="utf-8")
    print(f"{len(results)} clips, wrote {HERE / 'results.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
