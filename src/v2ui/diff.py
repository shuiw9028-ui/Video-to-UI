"""Compare the coded animation with the source video, frame against frame.

Two reports:
  - stills: source | code pairs at chosen times with an appearance score per time
  - timing: how well the moments of motion line up across the whole clip
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image

from . import metrics
from .browser import browser, open_anim, serve, stage_size
from .video import all_frames, frame_at, probe

SCORE_SIZE = (192, 108)  # same working size as motion2code's frame_diff, so scores are comparable


def times_between(start: float, end: float, step: float) -> list[float]:
    n = int((end - start) / step + 1e-6) + 1
    return [round(start + i * step, 4) for i in range(n)]


def diff(source: str | Path, html: str | Path, out: str | Path, times: list[float] | None = None,
         step: float = 0.5, start: float = 0.0, end: float | None = None, offset: float = 0.0,
         size: tuple[int, int] | None = None, pair_width: int = 960, timing: bool = True) -> dict:
    """Write pair images and diff.json into `out`. Returns the report.

    `offset` shifts the source clock: source time = code time + offset.
    """
    source, html, out = Path(source), Path(html).resolve(), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("pair_*.png"):
        old.unlink()
    info = probe(source)
    size = size or stage_size(html)
    score_size = (SCORE_SIZE[0], round(SCORE_SIZE[0] * size[1] / size[0]))
    pair_h = round(pair_width * size[1] / size[0] / 2) * 2
    rows = []
    report: dict = {"source": source.name, "html": html.name}

    with serve(html.parent) as base, browser() as b:
        anim = open_anim(b, html, base, html.parent, size)
        end = anim.duration if end is None else end
        times = times or times_between(start, end, step)
        for t in times:
            code = Image.fromarray(anim.shot(t))
            src_t = min(t + offset, info["duration"])
            src = Image.fromarray(frame_at(source, src_t, (pair_width, pair_h), info))
            a = np.asarray(src.resize(score_size, Image.BOX))
            c = np.asarray(code.resize(score_size, Image.BOX))
            pair = Image.new("RGB", (pair_width * 2 + 8, pair_h), (17, 17, 17))
            pair.paste(src, (0, 0))
            pair.paste(code.resize((pair_width, pair_h), Image.BOX), (pair_width + 8, 0))
            name = f"pair_t{t:07.3f}.png"
            pair.save(out / name)
            rows.append({"t": t, "diff": round(metrics.mean_abs_diff(a, c), 2),
                         "ssim": round(metrics.ssim(a, c), 4), "pair": name})
        if timing:
            report["timing"] = _timing(source, anim, info, score_size, offset)
        report["console_errors"] = anim.errors
        anim.close()

    if len(rows) > 1:
        _sheet([out / r["pair"] for r in rows], out / "sheet.png")
    diffs = [r["diff"] for r in rows]
    report.update({
        "rows": rows,
        "worst": sorted(rows, key=lambda r: -r["diff"])[:5],
        "summary": {"count": len(rows), "mean_diff": round(float(np.mean(diffs)), 2),
                    "max_diff": round(float(np.max(diffs)), 2),
                    "mean_ssim": round(float(np.mean([r["ssim"] for r in rows])), 4)},
    })
    (out / "diff.json").write_text(json.dumps(report, indent=1))
    return report


def _sheet(pairs: list[Path], out: Path, width: int = 800, columns: int = 2, padding: int = 6) -> None:
    """Tile the pair images into one overview. Done with Pillow: ffmpeg on Windows cannot glob."""
    tiles = []
    for p in pairs:
        img = Image.open(p)
        tiles.append(img.resize((width, round(width * img.height / img.width / 2) * 2), Image.BOX))
    h = tiles[0].height
    rows = (len(tiles) + columns - 1) // columns
    sheet = Image.new("RGB", (columns * width + (columns - 1) * padding, rows * h + (rows - 1) * padding))
    for i, tile in enumerate(tiles):
        sheet.paste(tile, ((i % columns) * (width + padding), (i // columns) * (h + padding)))
    sheet.save(out)


def _timing(source: Path, anim, info: dict, size: tuple[int, int], offset: float) -> dict:
    """Correlate when the source moves with when the code moves, at the source frame rate."""
    fps = info["fps"]
    src = all_frames(source, size)
    skip = round(offset * fps)
    src = src[skip:] if skip > 0 else src
    n = min(len(src), int(anim.duration * fps) + 1)
    code = np.stack([anim.shot(i / fps, size) for i in range(n)])
    a, b = metrics.motion_profile(src[:n]), metrics.motion_profile(code)
    lag, lag_score = metrics.best_lag(a, b, max_lag=round(fps / 2))
    return {"fps": fps, "frames": n, "correlation": round(metrics.profile_correlation(a, b), 4),
            "best_lag_frames": lag, "best_lag_correlation": round(lag_score, 4)}
