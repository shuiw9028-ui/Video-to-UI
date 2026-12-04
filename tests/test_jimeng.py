"""The Jimeng backend against a fake command line: no login, no network, no credits."""
import json

import pytest

from v2ui.jimeng import Jimeng, JimengError


class FakeCli:
    """Answers the dreamina-canvas calls of one generation with the shapes a real run returned."""

    def __init__(self, quote=24, download_failures=0, final="succeeded"):
        self.calls, self.quote, self.download_failures, self.final, self.uploads = [], quote, download_failures, final, 0

    def __call__(self, args):
        self.calls.append(args)
        cmd = " ".join(args[:2])
        ok = lambda data: (0, json.dumps({"schemaVersion": "2", "ok": True, "data": data}))
        if cmd == "resource upload":
            self.uploads += 1
            return ok({"resourceId": f"res-{self.uploads}", "mediaType": "image"})
        if cmd == "node create":
            return ok({"node": {"nodeId": "node_1", "type": "video"}})
        if cmd == "node quote":
            return ok({"items": [{"nodeId": "node_1", "maxCredits": self.quote}], "totalMaxCredits": self.quote})
        if cmd == "node confirm":
            return ok({"creditConfirmationToken": "secret-token", "creditCeiling": 24})
        if cmd == "node run":
            return ok({"items": [{"nodeId": "node_1", "submitId": "sub-1", "state": "accepted"}]})
        if cmd == "operation wait":
            return ok({"state": self.final, "resources": [{"resourceId": "out-1", "state": self.final}]})
        if cmd == "resource download":
            if self.download_failures:
                self.download_failures -= 1
                return 1, json.dumps({"ok": False, "error": {"code": 40008, "message": "The request timed out."}})
            open(args[args.index("--output") + 1], "wb").write(b"mp4-bytes")
            return ok({"resourceId": "out-1", "size": 9})
        raise AssertionError(f"unexpected call {args}")

    def ran(self, cmd):
        return [a for a in self.calls if " ".join(a[:2]) == cmd]


def _frames(tmp_path):
    files = []
    for name in ("first.png", "last.png", "white.mp4"):
        (tmp_path / name).write_bytes(name.encode())
        files.append(str(tmp_path / name))
    return files


def _jimeng(cli, **kw):
    return Jimeng("canvas-1", credit_ceiling=24, runner=cli, sleep=lambda s: None, **kw)


def test_m2v_names_the_frames_in_the_prompt_and_pads_with_the_video(tmp_path):
    first, last, white = _frames(tmp_path)
    cli = FakeCli()
    path = _jimeng(cli, pad_video=white).generate("the dialog fades in", [first, last], 4, str(tmp_path / "out"))
    assert open(path, "rb").read() == b"mp4-bytes"
    create = cli.ran("node create")[0]
    assert create[create.index("--mode") + 1] == "m2v"
    assert [create[i + 1] for i, a in enumerate(create) if a == "--ref"] == ["res:res-1", "res:res-2", "res:res-3"]
    prompt = create[create.index("--prompt") + 1]
    assert "first frame of the video is exactly {{res:res-1}}" in prompt and "{{res:res-2}}" in prompt
    assert "Ignore the blank white reference video {{res:res-3}}" in prompt and prompt.count("the dialog fades in") == 1
    record = (tmp_path / "out" / "out-1.json").read_text(encoding="utf-8")
    assert json.loads(record)["quoted_credits"] == 24 and "secret-token" not in record


def test_key_states_are_named_in_the_prompt(tmp_path):
    first, last, white = _frames(tmp_path)
    cli = FakeCli()
    _jimeng(cli).generate("starts as {ref1}, passes {ref2}, ends as {ref3}", [first, last, white], 10, str(tmp_path / "out"))
    create = cli.ran("node create")[0]
    assert create[create.index("--prompt") + 1] == "starts as {{res:res-1}}, passes {{res:res-2}}, ends as {{res:res-3}}"
    assert len([a for a in create if a == "--ref"]) == 3 and create[create.index("--duration") + 1] == "10"
    with pytest.raises(JimengError, match="image 3 is not named"):
        _jimeng(FakeCli()).generate("starts as {ref1}, ends as {ref2}", [first, last, white], 10, str(tmp_path / "out"))


def test_first_last_frame_sends_the_prompt_as_it_is(tmp_path):
    first, last, _ = _frames(tmp_path)
    cli = FakeCli()
    _jimeng(cli, mode="first_last_frame", model="seedance_2.5").generate("slide", [first, last], 4, str(tmp_path / "out"))
    create = cli.ran("node create")[0]
    assert create[create.index("--prompt") + 1] == "slide"
    assert len([a for a in create if a == "--ref"]) == 2


def test_a_quote_above_the_ceiling_submits_nothing(tmp_path):
    first, last, _ = _frames(tmp_path)
    cli = FakeCli(quote=60)
    with pytest.raises(JimengError, match="quoted 60 credits, above the ceiling of 24"):
        _jimeng(cli).generate("slide", [first, last], 4, str(tmp_path / "out"))
    assert cli.ran("node confirm") == [] and cli.ran("node run") == []


def test_a_download_that_times_out_is_repeated_without_generating_again(tmp_path):
    first, last, _ = _frames(tmp_path)
    cli = FakeCli(download_failures=2)
    _jimeng(cli).generate("slide", [first, last], 4, str(tmp_path / "out"))
    assert len(cli.ran("resource download")) == 3 and len(cli.ran("node run")) == 1


def test_a_failed_generation_is_reported_and_files_upload_once(tmp_path):
    first, last, _ = _frames(tmp_path)
    cli = FakeCli(final="failed")
    j = _jimeng(cli)
    for _ in range(2):
        with pytest.raises(JimengError, match="ended as failed"):
            j.generate("slide", [first, last], 4, str(tmp_path / "out"))
    assert cli.uploads == 2                      # two frames, uploaded once for both attempts


def test_settings_that_cannot_work_are_refused(tmp_path):
    with pytest.raises(JimengError, match="credit_ceiling"):
        Jimeng("canvas-1")
    with pytest.raises(JimengError, match="needs mode m2v"):
        Jimeng("canvas-1", credit_ceiling=24, mode="first_last_frame", pad_video="white.mp4")
