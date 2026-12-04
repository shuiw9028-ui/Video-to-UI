"""Render an animation page to a video, frame by frame through anim.seek, so no frame is dropped."""
from __future__ import annotations

import subprocess
from pathlib import Path

from .browser import browser, open_anim, serve, stage_size
from .video import need


def render(html: str | Path, out: str | Path, fps: float = 24, size: tuple[int, int] | None = None,
           query: str = "") -> dict:
    """Write the whole animation as an H.264 mp4 at `fps`. Returns size, fps and frame count.

    `query` is added to the page URL, for pages that pick a scene from the query string.
    """
    need("ffmpeg")
    html, out = Path(html).resolve(), Path(out)
    size = size or stage_size(html)
    out.parent.mkdir(parents=True, exist_ok=True)
    with serve(html.parent) as base, browser() as b:
        anim = open_anim(b, html, base, html.parent, size, query="external=1" + (f"&{query}" if query else ""))
        n = round(anim.duration * fps)
        ff = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-framerate", str(fps), "-i", "-",
             "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16",
             str(out)], stdin=subprocess.PIPE)
        for i in range(n):
            ff.stdin.write(anim.shot_png(i / fps))
        ff.stdin.close()
        if ff.wait() != 0:
            raise RuntimeError("ffmpeg failed while encoding the render")
        anim.close()
    return {"out": str(out), "width": size[0], "height": size[1], "fps": fps, "frames": n}
