"""From a video to a MotionSpec: track each flat-colored shape, fit its motion to named eases."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .fit import Segment, fit_track, keyframes, sample
from .spec import Element, MotionSpec, Track
from .study import color_track, palette
from .video import frame_at, probe


@dataclass
class Target:
    """A shape to follow: an id, its flat color, and whether to draw it as a rect or a circle."""
    id: str
    color: str
    kind: str = "rect"

    @classmethod
    def parse(cls, text: str) -> "Target":
        parts = text.split(":")
        if len(parts) not in (2, 3) or not parts[1].startswith("#"):
            raise ValueError(f"expected id:#RRGGBB[:rect|circle], got {text!r}")
        return cls(*parts)


def _channels(rows: list[dict]) -> tuple[dict[str, np.ndarray], np.ndarray]:
    """x, y, w and h per frame, holding the last seen value while the shape is hidden."""
    seen = np.array([r["box"] is not None for r in rows])
    out = {k: np.zeros(len(rows)) for k in "xywh"}
    last = None
    first = next((r for r in rows if r["box"]), None)
    for i, r in enumerate(rows):
        cur = r if r["box"] else (last or first)
        if cur is None:
            continue
        x0, y0, x1, y1 = cur["box"]
        out["x"][i], out["y"][i] = cur["center"]
        out["w"][i], out["h"][i] = x1 - x0, y1 - y0
        last = cur
    return out, seen


def extract(video: str | Path, targets: list[Target], stage_width: int | None = None,
            tolerance: int = 90) -> tuple[MotionSpec, dict]:
    """A MotionSpec for the targets in `video`, and a report of how well each track was fitted.

    Position comes from the centroid of the color, size from its bounding box. Rotation and
    shape changes are not recovered: a turning rectangle shows up as its bounding box changing.
    """
    video = Path(video)
    info = probe(video)
    scale = (stage_width or info["width"]) / info["width"]
    size = (round(info["width"] * scale), round(info["height"] * scale))
    small = (320, round(320 * info["height"] / info["width"]))
    colors = palette([frame_at(video, info["duration"] * (i + 0.5) / 8, small, info) for i in range(8)])
    spec = MotionSpec(width=size[0], height=size[1], duration=round(info["frames"] / info["fps"], 3),
                      fps=info["fps"], palette=[c["hex"] for c in colors])
    report: dict = {"video": video.name, "tracks": []}

    for target in targets:
        rows = color_track(video, target.color, tolerance, stage_width=size[0], work_width=info["width"])
        if not any(r["box"] for r in rows):
            raise ValueError(f"{target.id}: color {target.color} never appears in {video.name}")
        ch, seen = _channels(rows)
        t = np.arange(len(rows)) / info["fps"]
        w0, h0 = float(ch["w"][0]), float(ch["h"][0])
        attrs = {"fill": target.color}
        attrs.update({"r": round((w0 + h0) / 4, 2)} if target.kind == "circle"
                     else {"width": round(w0, 2), "height": round(h0, 2)})
        spec.elements.append(Element(target.id, target.kind, attrs=attrs))

        pixel = scale                       # one source pixel, in stage units: the box moves in these steps
        series = {"x": (ch["x"], None, 2), "y": (ch["y"], None, 2),
                  "scaleX": (ch["w"] / w0, 1.5 * pixel / w0, 4), "scaleY": (ch["h"] / h0, 1.5 * pixel / h0, 4)}
        spans, half = _visible_spans(seen), 0.5 / info["fps"]
        for prop, (values, eps, digits) in series.items():
            # fit each stretch where the shape is on screen by itself: where it went while hidden is not motion
            segments, kfs = [], None
            for i0, i1 in spans:
                part = fit_track(t[i0:i1 + 1], values[i0:i1 + 1], eps)
                # the jump to a new place happens between the last hidden frame and the first visible one
                kfs = keyframes(part, float(values[i0]), digits, start_time=max(0.0, float(t[i0]) - half), out=kfs)
                segments += part
            if len(kfs) > 1 or prop in ("x", "y"):
                spec.tracks.append(Track(target.id, prop, kfs))
            report["tracks"].append(_report(target.id, prop, t, values, kfs, segments, seen))
        if not seen.all():
            spec.tracks.append(Track(target.id, "opacity", _visibility(t, seen)))
    spec.validate()
    return spec, report


def _visible_spans(seen: np.ndarray) -> list[tuple[int, int]]:
    """Frame ranges (first, last) during which the shape is on screen."""
    edges = np.flatnonzero(np.diff(np.concatenate([[0], seen.astype(int), [0]])))
    return [(int(a), int(b) - 1) for a, b in zip(edges[::2], edges[1::2])]


def _visibility(t: np.ndarray, seen: np.ndarray):
    from .spec import Keyframe
    kfs = [Keyframe(0.0, int(seen[0]))]
    for i in np.flatnonzero(np.diff(seen.astype(int))) + 1:
        when = round(float(t[i] + t[i - 1]) / 2, 3)        # between the two frames
        kfs += [Keyframe(when, int(seen[i - 1])), Keyframe(when, int(seen[i]))]
    return kfs


def _report(element: str, prop: str, t, values, kfs, segments: list[Segment], seen: np.ndarray) -> dict:
    """How far the fitted keyframes are from the measured track, over the frames where the shape shows."""
    err = (sample(kfs, t) - values)[seen]
    span = float(np.ptp(values[seen]))
    eased = [s for s in segments if s.ease != "polyline"]
    return {"element": element, "property": prop, "keyframes": len(kfs), "frames": int(seen.sum()),
            "eased_moves": len(eased), "eased_frames": int(sum(round((s.t1 - s.t0) / (t[1] - t[0])) for s in eased)),
            "moving_frames": int(sum(round((s.t1 - s.t0) / (t[1] - t[0])) for s in segments)),
            "range": round(span, 3), "rmse": round(float(np.sqrt(np.mean(err ** 2))), 4),
            "max_error": round(float(np.abs(err).max()), 4),
            "polyline_segments": sum(s.ease == "polyline" for s in segments),
            "segments": [s.to_dict() for s in segments]}
