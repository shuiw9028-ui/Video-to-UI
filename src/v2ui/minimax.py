"""MiniMax H3 as a video backend: first and last frame in, one clip out.

Uses the V2 video API (POST /v2/video_generation, then poll /v2/query/video_generation/{id}).
Written from the public API reference as read on 2026-12-04; see
docs/research/notes/09_H3接口权重与LoRA.md for the fields and their sources.

What the API cannot do, and this module therefore does not offer: clips shorter than 4 s,
a seed, a mask, or key frames between the first and the last.

The key is read from the environment and never written anywhere:

    MINIMAX_API_KEY    required
    MINIMAX_API_BASE   optional, default https://api.minimax.cn (the international platform
                       is https://api.minimax.io; keys are per platform)
"""
from __future__ import annotations

import base64
import json
import mimetypes
import os
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Callable

DEFAULT_BASE = "https://api.minimax.cn"
RESOLUTIONS = ("480P", "768P", "2K")
MIN_SECONDS = {"MiniMax-H3-Max": 5, "MiniMax-H3-Max-Turbo": 5}     # every other model: 4
MAX_SECONDS = 15
DONE = ("succeeded", "failed", "cancelled")

# (method, url, headers, body) -> (http status, response body)
Transport = Callable[[str, str, dict, "bytes | None"], "tuple[int, bytes]"]


class MiniMaxError(RuntimeError):
    pass


def _http(method: str, url: str, headers: dict, body: bytes | None) -> tuple[int, bytes]:
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def data_url(path: str | Path) -> str:
    """An image file as a data: URL, the form the API accepts for local images."""
    path = Path(path)
    mime = mimetypes.guess_type(path.name)[0] or "image/png"
    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode('ascii')}"


class MiniMaxH3:
    """A VideoProvider (see agents.py). `references` is [first frame] or [first frame, last frame]."""

    def __init__(self, model: str = "MiniMax-H3", resolution: str = "768P", api_key: str | None = None,
                 base: str | None = None, poll_seconds: float = 10, timeout_seconds: float = 1800,
                 transport: Transport = _http, sleep: Callable[[float], None] = time.sleep):
        if resolution not in RESOLUTIONS:
            raise MiniMaxError(f"resolution must be one of {RESOLUTIONS}")
        self.model, self.resolution = model, resolution
        self.api_key = api_key or os.environ.get("MINIMAX_API_KEY", "")
        self.base = (base or os.environ.get("MINIMAX_API_BASE") or DEFAULT_BASE).rstrip("/")
        self.poll_seconds, self.timeout_seconds = poll_seconds, timeout_seconds
        self.transport, self.sleep = transport, sleep

    def request_body(self, prompt: str, references: list[str], duration: float) -> dict:
        low = MIN_SECONDS.get(self.model, 4)
        if duration != int(duration) or not low <= duration <= MAX_SECONDS:
            raise MiniMaxError(f"{self.model} takes a whole number of seconds from {low} to {MAX_SECONDS}")
        if not prompt.strip():
            raise MiniMaxError("the API requires a non-empty prompt")
        if not 1 <= len(references) <= 2:
            raise MiniMaxError("give the first frame, or the first and the last frame")
        content: list[dict] = [{"type": "text", "text": prompt}]
        for path, role in zip(references, ("first_frame", "last_frame")):
            content.append({"type": "image_url", "image_url": {"url": data_url(path)}, "role": role})
        return {"model": self.model, "content": content, "resolution": self.resolution,
                "duration": int(duration), "generate_audio": False}

    def _call(self, method: str, path: str, body: dict | None = None) -> dict:
        if not self.api_key:
            raise MiniMaxError("set MINIMAX_API_KEY in the environment")
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        status, raw = self.transport(method, self.base + path, headers,
                                     json.dumps(body).encode("utf-8") if body is not None else None)
        try:
            data = json.loads(raw.decode("utf-8"))
        except ValueError:
            raise MiniMaxError(f"HTTP {status}: the API did not answer with JSON") from None
        if status >= 400 or data.get("type") == "error":
            err = data.get("error") or {}
            raise MiniMaxError(f"HTTP {status} {err.get('type', '')}: {err.get('message', data)}")
        return data

    def submit(self, prompt: str, references: list[str], duration: float) -> str:
        """Start a generation task. Returns its id. This is the call that costs money."""
        data = self._call("POST", "/v2/video_generation", self.request_body(prompt, references, duration))
        if not data.get("task_id"):
            raise MiniMaxError(f"no task_id in the answer: {data}")
        return str(data["task_id"])

    def wait(self, task_id: str) -> dict:
        """Poll until the task ends. Returns the task record; raises if it did not succeed."""
        waited = 0.0
        while True:
            task = self._call("GET", f"/v2/query/video_generation/{task_id}").get("task") or {}
            if task.get("status") in DONE:
                break
            if waited >= self.timeout_seconds:
                raise MiniMaxError(f"task {task_id} still {task.get('status')} after {waited:.0f} s")
            self.sleep(self.poll_seconds)
            waited += self.poll_seconds
        if task["status"] != "succeeded":
            err = task.get("error") or {}
            raise MiniMaxError(f"task {task_id} {task['status']}: {err.get('code', '')} {err.get('message', '')}")
        if not (task.get("content") or {}).get("url"):
            raise MiniMaxError(f"task {task_id} succeeded without a video URL")
        return task

    def generate(self, prompt: str, references: list[str], duration: float, out_dir: str) -> str:
        """Generate one clip into `out_dir`. Writes <task id>.mp4 and <task id>.json beside it."""
        out = Path(out_dir)
        out.mkdir(parents=True, exist_ok=True)
        task_id = self.submit(prompt, references, duration)
        task = self.wait(task_id)
        status, video = self.transport("GET", task["content"]["url"], {}, None)
        if status >= 400 or not video:
            raise MiniMaxError(f"HTTP {status} downloading the video of task {task_id}")
        path = out / f"{task_id}.mp4"
        path.write_bytes(video)
        record = {"provider": "minimax", "base": self.base, "model": self.model, "resolution": self.resolution,
                  "requested_seconds": int(duration), "prompt": prompt,
                  "references": [Path(r).name for r in references],
                  "task": {k: v for k, v in task.items() if k != "content"}}    # the URL expires: leave it out
        (out / f"{task_id}.json").write_text(json.dumps(record, indent=1, ensure_ascii=False), encoding="utf-8")
        return str(path)
