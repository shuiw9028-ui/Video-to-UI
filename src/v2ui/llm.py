"""A chat model that answers in JSON. DeepSeek, over its OpenAI-compatible HTTP API.

Model names and the endpoint are as read from https://api-docs.deepseek.com on 2026-12-05.

The key is read from DEEPSEEK_API_KEY. On Windows a variable set for the user after this program's
parent started is not in the environment yet, so the user's registry value is read as a fallback.
The key is never written anywhere.
"""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from typing import Callable

BASE = "https://api.deepseek.com"
MODEL = "deepseek-flash"          # the everyday model; "deepseek-v4-pro" is the larger one

# (url, headers, body) -> (http status, response body)
Transport = Callable[[str, dict, bytes], "tuple[int, bytes]"]


class LLMError(RuntimeError):
    pass


def _http(url: str, headers: dict, body: bytes) -> tuple[int, bytes]:
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def api_key() -> str:
    key = os.environ.get("DEEPSEEK_API_KEY", "")
    if not key and sys.platform == "win32":
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
                key = str(winreg.QueryValueEx(k, "DEEPSEEK_API_KEY")[0])
        except OSError:
            key = ""
    return key.strip()


class DeepSeek:
    def __init__(self, model: str = MODEL, key: str | None = None, base: str = BASE, transport: Transport = _http):
        self.model, self.base, self.transport = model, base.rstrip("/"), transport
        self.key = api_key() if key is None else key
        self.usage: list[dict] = []          # token counts of every call, for the caller to report

    def json(self, system: str, user: str, max_tokens: int = 8000) -> dict:
        """One request, one JSON object back. Raises LLMError when the answer is not a JSON object."""
        if not self.key:
            raise LLMError("set DEEPSEEK_API_KEY in the environment")
        body = {"model": self.model, "max_tokens": max_tokens, "response_format": {"type": "json_object"},
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
        status, raw = self.transport(self.base + "/chat/completions",
                                     {"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"},
                                     json.dumps(body, ensure_ascii=False).encode("utf-8"))
        try:
            data = json.loads(raw.decode("utf-8"))
        except ValueError:
            raise LLMError(f"HTTP {status}: the API did not answer with JSON") from None
        if status >= 400 or "choices" not in data:
            raise LLMError(f"HTTP {status}: {(data.get('error') or {}).get('message', data)}")
        choice = data["choices"][0]
        self.usage.append(data.get("usage") or {})
        if choice.get("finish_reason") == "length":
            raise LLMError("the answer was cut off at max_tokens")
        try:
            answer = json.loads(choice["message"]["content"])
        except (ValueError, KeyError, TypeError):
            raise LLMError("the model's answer is not JSON") from None
        if not isinstance(answer, dict):
            raise LLMError("the model's answer is not a JSON object")
        return answer
