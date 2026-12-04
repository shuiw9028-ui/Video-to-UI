"""Open an animation page in headless Chromium and drive it through the page contract.

The page contract (shared with motion2code):

    window.anim = { tl, duration, seek(t), play(from), pause() }   // seek(t) is a pure function of t
    <html data-ready="1"> once fonts are loaded and frame 0 is drawn
    ?external=1 does not autoplay, ?t=6.5 freezes at 6.5 s, no parameter plays and loops

Pages load GSAP and flubber from public CDNs. `vendor/` holds local copies (scripts/setup_vendor.sh)
that are served in their place, so rendering does not depend on the network.
"""
from __future__ import annotations

import functools
import http.server
import io
import os
import re
import socketserver
import threading
from contextlib import contextmanager
from pathlib import Path

import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[2]
READY = "document.documentElement.dataset.ready === '1'"

# CDN URL pattern -> path under the vendor directory
MIRRORS = [
    (re.compile(r"^https://cdnjs\.cloudflare\.com/ajax/libs/gsap/([\d.]+)/([\w.-]+\.js)$"), "gsap-{0}/dist/{1}"),
    (re.compile(r"^https://cdn\.jsdelivr\.net/npm/flubber@([\d.]+)/(build/[\w.-]+\.js)$"), "flubber-{0}/{1}"),
]


def vendor_dir() -> Path:
    return Path(os.environ.get("V2UI_VENDOR", REPO_ROOT / "vendor"))


def mirror_path(url: str) -> Path | None:
    """Local file that stands in for a CDN URL, or None when there is no local copy."""
    for pattern, template in MIRRORS:
        m = pattern.match(url)
        if m:
            path = vendor_dir() / template.format(*m.groups())
            return path if path.is_file() else None
    return None


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@contextmanager
def serve(directory: str | Path):
    """Serve `directory` on a free local port. Yields the base URL."""
    handler = functools.partial(_Quiet, directory=str(directory))
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{httpd.server_address[1]}"
    finally:
        httpd.shutdown()
        httpd.server_close()


def _launch(p):
    """Chromium from V2UI_CHROMIUM, else Playwright's own, else the pre-installed one."""
    env = os.environ.get("V2UI_CHROMIUM")
    errors = []
    for exe in ([env] if env else [None, "/opt/pw-browsers/chromium"]):
        try:
            return p.chromium.launch(**({"executable_path": exe} if exe else {}))
        except Exception as e:  # noqa: BLE001
            errors.append(str(e).splitlines()[0])
    raise RuntimeError("could not launch Chromium: " + " | ".join(errors))


@contextmanager
def browser():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = _launch(p)
        try:
            yield b
        finally:
            b.close()


def stage_size(html: str | Path) -> tuple[int, int]:
    """Stage size from the first <svg viewBox> of the page (1920x1080 when there is none)."""
    text = Path(html).read_text(encoding="utf-8", errors="ignore")
    m = re.search(r'<svg[^>]*viewBox="\s*[-\d.]+[\s,]+[-\d.]+[\s,]+([\d.]+)[\s,]+([\d.]+)', text)
    return (int(float(m.group(1))), int(float(m.group(2)))) if m else (1920, 1080)


class AnimPage:
    """An opened animation page. `errors` and `requests` collect what the page did."""

    def __init__(self, page, duration, errors: list[str], requests: list[str]):
        self.page, self.duration, self.errors, self.requests = page, duration, errors, requests

    def seek(self, t: float) -> None:
        self.page.evaluate("t => window.anim.seek(t)", t)
        self.page.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")

    def shot_png(self, t: float, path: str | Path | None = None) -> bytes:
        self.seek(t)
        return self.page.screenshot(path=str(path) if path else None, type="png")

    def shot(self, t: float, size: tuple[int, int] | None = None) -> np.ndarray:
        """Frame at time t as a uint8 array of shape (h, w, 3), optionally scaled to size (w, h)."""
        img = Image.open(io.BytesIO(self.shot_png(t))).convert("RGB")
        if size:
            img = img.resize(size, Image.BOX)
        return np.asarray(img)

    def close(self) -> None:
        self.page.close()


def open_page(b, url: str, size: tuple[int, int], errors: list[str] | None = None,
              requests: list[str] | None = None, *, scale: float = 1):
    """New page at `url` with CDN mirroring and error/request capture. Does not wait for readiness."""
    errors = [] if errors is None else errors
    requests = [] if requests is None else requests
    page = b.new_page(viewport={"width": size[0], "height": size[1]}, device_scale_factor=scale)
    page.on("console", lambda m: m.type == "error" and errors.append(m.text))
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("request", lambda r: requests.append(r.url))

    def route(r):
        local = mirror_path(r.request.url)
        if local:
            r.fulfill(path=str(local), content_type="application/javascript")
        else:
            r.continue_()

    page.route(re.compile(r"^https://(cdnjs\.cloudflare\.com|cdn\.jsdelivr\.net)/"), route)
    page.goto(url, wait_until="load")
    return page, errors, requests


def open_anim(b, html: Path, base_url: str, root: Path, size: tuple[int, int],
              query: str = "external=1", timeout_ms: int = 20000, scale: float = 1) -> AnimPage:
    """Open an animation page served from `root` and wait until it reports ready."""
    rel = html.resolve().relative_to(root.resolve()).as_posix()
    page, errors, requests = open_page(b, f"{base_url}/{rel}" + (f"?{query}" if query else ""), size, scale=scale)
    try:
        page.wait_for_function(READY, timeout=timeout_ms)
    except Exception as e:  # noqa: BLE001
        detail = "; ".join(errors[:3]) or str(e).splitlines()[0]
        page.close()
        raise RuntimeError(f"{html.name} never set data-ready: {detail}") from e
    return AnimPage(page, page.evaluate("window.anim && window.anim.duration"), errors, requests)
