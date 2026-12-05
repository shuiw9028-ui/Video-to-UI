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


# ---- which way is cheapest right now ----------------------------------------------------------

def _mode(name, images, video=0, lo=4, hi=15, sizes=("480p", "720p")):
    types = [{"mediaType": "image", "max": images}] + ([{"mediaType": "video", "max": video}] if video else [])
    return {"name": name, "flags": [{"flag": "--duration", "min": lo, "max": hi}, {"flag": "--resolution", "values": list(sizes)}],
            "references": {"types": types}}


CATALOGUE = [
    {"model": "full", "displayName": "Full", "modes": [_mode("first_last_frame", 2), _mode("first_last_frame", 1), _mode("m2v", 9, video=3)]},
    {"model": "flash", "displayName": "Flash", "modes": [_mode("first_last_frame", 2), _mode("m2v", 9, video=3)]},
    {"model": "other", "displayName": "Other", "modes": [_mode("m2v", 7, sizes=("720P",)), _mode("t2v", 0)]},
]


class PricedCli(FakeCli):
    """Quotes by what the node was created with, like a service with a discount on one combination."""

    PRICES = {("full", "first_last_frame", False): 80, ("full", "m2v", False): 80, ("full", "m2v", True): 80,
              ("flash", "first_last_frame", False): 60, ("flash", "m2v", False): 60, ("flash", "m2v", True): 24,
              ("other", "m2v", False): 40}

    def __call__(self, args):
        cmd = " ".join(args[:2])
        if cmd == "model ls":
            self.calls.append(args)
            return 0, json.dumps({"ok": True, "data": {"items": CATALOGUE}})
        if cmd == "node create":
            value = lambda flag: args[args.index(flag) + 1]
            self.last = (value("--model"), value("--mode"), args.count("--ref") == 3)
        if cmd == "node quote":
            self.quote = self.PRICES[self.last]
        return super().__call__(args)


def test_the_ways_come_from_the_catalogue_not_from_a_list_of_names():
    from v2ui.jimeng import ways
    got = {(w["model"], w["mode"], w["pad"]) for w in ways(CATALOGUE, 4, "720p")}
    assert got == set(PricedCli.PRICES)                    # one-image modes and text-only modes are not ways
    assert next(w for w in ways(CATALOGUE, 4, "720p") if w["model"] == "other")["resolution"] == "720P"
    assert not ways(CATALOGUE, 20, "720p")                 # longer than any model allows
    assert all(not w["pad"] for w in ways(CATALOGUE, 4, "720p", with_pad=False))


def test_quotes_every_way_cheapest_first_and_spends_nothing(tmp_path):
    from v2ui.jimeng import quote_ways
    first, last, white = _frames(tmp_path)
    cli = PricedCli()
    got = quote_ways("canvas-1", first, last, 4, pad_video=white, models=("full", "flash"), cache=tmp_path / "q.json", runner=cli)
    assert [(r["model"], r["mode"], r["pad"], r["credits"]) for r in got][:2] == [
        ("flash", "m2v", True, 24), ("flash", "first_last_frame", False, 60)]      # at one price, pinned ends first
    assert len(got) == 6 and not cli.ran("node run") and not cli.ran("node confirm")
    assert cli.uploads == 3                                # two pictures and the pad, once for all six


def test_a_remembered_quote_is_not_asked_again_until_it_is_old(tmp_path):
    from v2ui.jimeng import quote_ways
    first, last, white = _frames(tmp_path)
    cli, clock = PricedCli(), [1000.0]
    ask = lambda: quote_ways("canvas-1", first, last, 4, pad_video=white, models=("flash",), cache=tmp_path / "q.json",
                             max_age_hours=6, runner=cli, now=lambda: clock[0])
    ask()
    created = len(cli.ran("node create"))
    assert all(r["cached"] for r in ask()) and len(cli.ran("node create")) == created
    clock[0] += 7 * 3600                                   # a discount may have ended since
    cli.PRICES = {**PricedCli.PRICES, ("flash", "m2v", True): 60}
    again = ask()
    assert not any(r["cached"] for r in again) and {r["credits"] for r in again} == {60}


def test_an_unknown_model_is_an_error_and_without_a_pad_no_padded_way(tmp_path):
    from v2ui.jimeng import quote_ways
    first, last, white = _frames(tmp_path)
    with pytest.raises(JimengError, match="not in the catalogue"):
        quote_ways("canvas-1", first, last, 4, models=("nope",), cache=None, runner=PricedCli())
    got = quote_ways("canvas-1", first, last, 4, pad_video=None, models=("flash",), cache=None, runner=PricedCli())
    assert {(r["mode"], r["pad"]) for r in got} == {("first_last_frame", False), ("m2v", False)}      # no pad given, no padded way


def test_announced_offers_are_read_and_an_empty_or_broken_answer_is_no_offers():
    from v2ui.jimeng import promotions
    answer = lambda data: (lambda args: (0, json.dumps({"ok": True, "data": data})))
    assert promotions(answer({"promotions": [{"title": "half price"}]})) == [{"title": "half price"}]
    assert promotions(answer({"guidance": None, "promotions": None})) == []
    assert promotions(lambda args: (1, "not json")) == []


def test_an_empty_prompt_is_refused_before_anything_is_sent(tmp_path):
    first, last, _ = _frames(tmp_path)
    cli = FakeCli()
    with pytest.raises(JimengError, match="prompt is empty"):
        _jimeng(cli, mode="first_last_frame").generate("  ", [first, last], 4, str(tmp_path / "out"))
    assert not cli.calls
