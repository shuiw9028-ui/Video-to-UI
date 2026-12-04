"""Turn a source video into things an agent can look at: frames, cuts, a contact sheet, a palette.

Ported from motion2code's study_video.py and palette.py (MIT, Lovis Odin).
"""
from __future__ import annotations

import json
import math
import re
import subprocess
from pathlib import Path

import numpy as np

from .metrics import mean_abs_diff
from .video import frame_at, need, probe, save_frame


def palette(frames: list[np.ndarray], merge: float = 26.0, min_share: float = 0.004, top: int = 12) -> list[dict]:
    """The flat colors of the frames as hex with their share of the picture, largest first.

    Pixels are binned to 5 bits per channel, near bins are merged, and each cluster reports its
    real mean color. Anti-aliased edge pixels fall under `min_share` and are dropped.
    """
    px = np.concatenate([f.reshape(-1, 3) for f in frames]).astype(np.int64)
    keys = (px[:, 0] >> 3) << 10 | (px[:, 1] >> 3) << 5 | (px[:, 2] >> 3)
    uniq, inverse, counts = np.unique(keys, return_inverse=True, return_counts=True)
    sums = np.zeros((len(uniq), 3), dtype=np.int64)
    np.add.at(sums, inverse, px)
    groups: list[list] = []  # [count, sum_rgb]
    for i in np.argsort(-counts):
        mean = sums[i] / counts[i]
        for g in groups:
            if np.linalg.norm(mean - g[1] / g[0]) < merge:
                g[0] += counts[i]
                g[1] = g[1] + sums[i]
                break
        else:
            groups.append([int(counts[i]), sums[i].copy()])
    out = []
    for count, total in sorted(groups, key=lambda g: -g[0]):
        share = count / len(px)
        if share >= min_share:
            r, g, b = (round(float(v)) for v in total / count)
            out.append({"hex": f"#{r:02X}{g:02X}{b:02X}", "share": round(share, 4)})
    return out[:top]


def detect_cuts(video: Path, threshold: float) -> list[float]:
    """Times of hard changes, from ffmpeg's scene score."""
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", str(video), "-vf",
                        f"select='gt(scene,{threshold})',showinfo", "-f", "null", "-"],
                       capture_output=True, text=True)
    return [round(float(m), 3) for m in re.findall(r"pts_time:([\d.]+)", r.stderr)]


def study(video: str | Path, out: str | Path, every: float = 0.25, width: int = 960,
          cut_threshold: float = 0.3, sheet_every: float = 0.5) -> dict:
    """Write frames/, cuts/, sheet.png and study.json for `video` into `out`. Returns the study."""
    need("ffmpeg")
    video, out = Path(video), Path(out)
    info = probe(video)
    frames_dir, cuts_dir = out / "frames", out / "cuts"
    frames_dir.mkdir(parents=True, exist_ok=True)
    cuts_dir.mkdir(exist_ok=True)
    for old in [*frames_dir.glob("*.png"), *cuts_dir.glob("*.png")]:
        old.unlink()

    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-vf",
                    f"fps=1/{every}:round=down,scale={width}:-2", str(frames_dir / "_f%05d.png")], check=True)
    times = []
    for i, f in enumerate(sorted(frames_dir.glob("_f*.png"))):
        t = i * every
        if t > info["duration"]:
            f.unlink()
            continue
        f.rename(frames_dir / f"t{t:07.2f}.png")
        times.append(round(t, 3))
    # the very last frame, for the loop seam
    save_frame(video, info["duration"], frames_dir / f"t{info['duration']:07.2f}_last.png", width, info)

    cuts = detect_cuts(video, cut_threshold)
    for c in cuts:
        save_frame(video, max(0, c - 1 / info["fps"]), cuts_dir / f"cut{c:07.2f}_before.png", width, info)
        save_frame(video, c, cuts_dir / f"cut{c:07.2f}_after.png", width, info)

    cols = 6
    rows = math.ceil(max(1, int(info["duration"] / sheet_every)) / cols)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-vf",
                    f"fps=1/{sheet_every}:round=down,scale=320:-2,"
                    f"tile={cols}x{rows}:padding=4:margin=4:color=0x111111",
                    "-frames:v", "1", str(out / "sheet.png")], check=True)

    small = (320, round(320 * info["height"] / info["width"]))
    pal = palette([frame_at(video, info["duration"] * (i + 0.5) / 12, small, info) for i in range(12)])
    seam = round(mean_abs_diff(frame_at(video, 0, small, info), frame_at(video, info["duration"], small, info)), 2)

    result = {"video": video.name, **info, "frames_every": every, "frame_times": times, "cuts": cuts,
              "sheet": {"cols": cols, "rows": rows, "every": sheet_every}, "palette": pal,
              "source_loop_seam": seam, "source_loops": seam < 6.0}
    (out / "study.json").write_text(json.dumps(result, indent=1))
    return result


def color_track(video: str | Path, color: str, tolerance: int = 90, stage_width: int | None = None,
                work_width: int = 854) -> list[dict]:
    """Bounding box of one flat color in every frame, in stage pixels.

    This is how positions, sizes and timing are measured instead of estimated by eye: one row per
    frame with the time, the box [x0, y0, x1, y1] and the centroid [x, y] of all pixels within
    `tolerance` (sum of absolute channel differences) of `color`. Both are None when the color
    covers under 30 pixels.
    """
    from .video import all_frames
    info = probe(video)
    size = (work_width, round(work_width * info["height"] / info["width"]))
    scale = (stage_width or info["width"]) / work_width
    rgb = np.array([int(color.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)])
    rows = []
    for i, frame in enumerate(all_frames(video, size).astype(np.int16)):
        ys, xs = np.where(np.abs(frame - rgb).sum(2) < tolerance)
        box = center = None
        if len(xs) >= 30:
            box = [round(float(v) * scale, 2) for v in (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)]
            # the centroid is steadier than the box: it moves by fractions of a pixel
            center = [round((float(xs.mean()) + 0.5) * scale, 3), round((float(ys.mean()) + 0.5) * scale, 3)]
        rows.append({"frame": i, "t": round(i / info["fps"], 4), "box": box, "center": center,
                     "share": round(len(xs) / (size[0] * size[1]), 4)})
    return rows
