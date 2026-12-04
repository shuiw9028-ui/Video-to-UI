"""Read videos through ffmpeg: metadata, single frames as arrays or PNG files."""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import numpy as np


class ToolMissing(RuntimeError):
    pass


def need(tool: str) -> None:
    if not shutil.which(tool):
        raise ToolMissing(f"`{tool}` not found on PATH (install ffmpeg)")


def probe(path: str | Path) -> dict:
    """Width, height, fps, duration (seconds) and frame count of the first video stream."""
    need("ffprobe")
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
         "stream=width,height,r_frame_rate,nb_frames:format=duration", "-of", "json", str(path)],
        capture_output=True, text=True, check=True).stdout
    data = json.loads(out)
    stream = data["streams"][0]
    num, den = (stream.get("r_frame_rate") or "24/1").split("/")
    fps = float(num) / float(den or 1)
    duration = float(data["format"]["duration"])
    frames = stream.get("nb_frames")
    return {"width": int(stream["width"]), "height": int(stream["height"]), "fps": round(fps, 3),
            "duration": round(duration, 3),
            "frames": int(frames) if frames and frames.isdigit() else round(duration * fps)}


def _seek_args(video: str | Path, t: float, info: dict) -> tuple[list[str], bool]:
    """ffmpeg input arguments for time t. At or past the end, read the last frame instead."""
    if t >= info["duration"] - 1.5 / info["fps"]:
        return ["-sseof", "-0.5", "-i", str(video)], True
    return ["-ss", f"{max(0.0, t):.4f}", "-i", str(video), "-frames:v", "1"], False


def frame_at(video: str | Path, t: float, size: tuple[int, int], info: dict | None = None) -> np.ndarray:
    """Frame of `video` at time t, scaled to size (w, h), as a uint8 array of shape (h, w, 3)."""
    need("ffmpeg")
    info = info or probe(video)
    w, h = size
    args, last = _seek_args(video, t, info)
    raw = subprocess.run(["ffmpeg", "-v", "error", *args, "-vf", f"scale={w}:{h}:flags=area",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    n = w * h * 3
    if len(raw) < n:
        raise RuntimeError(f"could not decode a frame of {video} at t={t}")
    chunk = raw[-n:] if last else raw[:n]
    return np.frombuffer(chunk, dtype=np.uint8).reshape(h, w, 3)


def save_frame(video: str | Path, t: float, out: str | Path, width: int | None = None,
               info: dict | None = None) -> None:
    """Write the frame of `video` at time t as an image file."""
    need("ffmpeg")
    info = info or probe(video)
    args, last = _seek_args(video, t, info)
    scale = ["-vf", f"scale={width}:-2"] if width else []
    update = ["-update", "1"] if last else []
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args, *update, *scale, str(out)], check=True)


def all_frames(video: str | Path, size: tuple[int, int]) -> np.ndarray:
    """Every frame of `video`, scaled to size (w, h), as a uint8 array of shape (n, h, w, 3)."""
    need("ffmpeg")
    w, h = size
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-vf", f"scale={w}:{h}:flags=area",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    n = len(raw) // (w * h * 3)
    return np.frombuffer(raw[: n * w * h * 3], dtype=np.uint8).reshape(n, h, w, 3)
