"""The MiniMax H3 client against a fake transport: no network, no key, no cost."""
import json

import pytest

from v2ui.minimax import MiniMaxError, MiniMaxH3


class Fake:
    """Answers the three calls of a generation: create, query (running, then done), download."""

    def __init__(self, final="succeeded", create_status=200):
        self.calls, self.final, self.create_status, self.queries = [], final, create_status, 0

    def __call__(self, method, url, headers, body):
        self.calls.append((method, url, headers, body))
        if url.endswith("/v2/video_generation"):
            if self.create_status != 200:
                return self.create_status, json.dumps({"type": "error", "error": {
                    "type": "insufficient_balance_error", "message": "insufficient balance (1008)"}}).encode()
            return 200, b'{"task_id": "42"}'
        if "/v2/query/video_generation/42" in url:
            self.queries += 1
            if self.queries == 1:
                return 200, b'{"task": {"id": "42", "status": "running"}}'
            task = {"id": "42", "status": self.final, "model": "MiniMax-H3", "usage": {"output_seconds": 4}}
            if self.final == "succeeded":
                task["content"] = {"url": "https://cdn.example/clip.mp4"}
            else:
                task["error"] = {"code": "1026", "message": "sensitive content"}
            return 200, json.dumps({"task": task}).encode()
        return 200, b"mp4-bytes"


def _frames(tmp_path):
    first, last = tmp_path / "first.png", tmp_path / "last.png"
    first.write_bytes(b"png-1")
    last.write_bytes(b"png-2")
    return [str(first), str(last)]


def _provider(fake, **kw):
    return MiniMaxH3(api_key="test-key", base="https://api.test", transport=fake, sleep=lambda s: None, **kw)


def test_the_request_carries_the_prompt_and_both_frames(tmp_path):
    body = _provider(Fake()).request_body("cards rise in one after another", _frames(tmp_path), 4)
    assert body["model"] == "MiniMax-H3" and body["resolution"] == "768P" and body["duration"] == 4
    assert body["generate_audio"] is False
    text, first, last = body["content"]
    assert text == {"type": "text", "text": "cards rise in one after another"}
    assert (first["role"], last["role"]) == ("first_frame", "last_frame")
    assert first["image_url"]["url"] == "data:image/png;base64,cG5nLTE="


def test_generate_polls_then_saves_the_clip_and_its_record(tmp_path):
    fake = Fake()
    path = _provider(fake).generate("slide", _frames(tmp_path), 4, str(tmp_path / "out"))
    assert open(path, "rb").read() == b"mp4-bytes"
    assert fake.queries == 2
    assert fake.calls[0][2]["Authorization"] == "Bearer test-key"
    record = (tmp_path / "out" / "42.json").read_text(encoding="utf-8")
    assert json.loads(record)["task"]["usage"] == {"output_seconds": 4}
    assert "test-key" not in record and "cdn.example" not in record    # no key, no expiring URL


def test_failures_are_reported_with_the_reason(tmp_path):
    with pytest.raises(MiniMaxError, match="1026 sensitive content"):
        _provider(Fake(final="failed")).generate("slide", _frames(tmp_path), 4, str(tmp_path))
    with pytest.raises(MiniMaxError, match="insufficient balance"):
        _provider(Fake(create_status=402)).generate("slide", _frames(tmp_path), 4, str(tmp_path))


def test_requests_the_api_would_reject_are_stopped_before_sending(tmp_path, monkeypatch):
    monkeypatch.delenv("MINIMAX_API_KEY", raising=False)
    fake = Fake()
    frames = _frames(tmp_path)
    for prompt, refs, seconds, model in [("slide", frames, 3, "MiniMax-H3"), ("slide", frames, 4.5, "MiniMax-H3"),
                                         ("slide", frames, 4, "MiniMax-H3-Max"), ("  ", frames, 4, "MiniMax-H3"),
                                         ("slide", [], 4, "MiniMax-H3")]:
        with pytest.raises(MiniMaxError):
            _provider(fake, model=model).submit(prompt, refs, seconds)
    with pytest.raises(MiniMaxError, match="MINIMAX_API_KEY"):
        MiniMaxH3(api_key="", transport=fake).submit("slide", frames, 4)
    assert fake.calls == []
