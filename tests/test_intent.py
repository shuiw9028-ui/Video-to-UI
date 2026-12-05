"""The plan a language model writes: checking it, showing its states, and prompting the video model."""
import json
import shutil

import pytest

from v2ui.browser import mirror_path
from v2ui.intent import PlanError, check, plan, state_page, video_prompt
from v2ui.llm import DeepSeek, LLMError

GOOD = {
    "summary": "open then close",
    "states": [{"name": "initial", "about": "as given", "set": {}},
               {"name": "open", "about": "box shown", "set": {"#box": {"x": 0, "opacity": 1}}}],
    "order": [0, 1, 0],
    "steps": [{"at": 1.0, "what": "The box slides in from the left."}, {"at": 3.0, "what": "The box slides back out"}],
    "seconds": 5,
}


def _with(**change):
    return {**json.loads(json.dumps(GOOD)), **change}


def test_a_sound_plan_is_accepted():
    p = check(GOOD)
    assert (p.order, p.seconds, len(p.states)) == ([0, 1, 0], 5, 2)
    assert json.loads(p.to_json())["steps"][1]["at"] == 3.0


@pytest.mark.parametrize("bad,why", [
    (_with(states=[{"name": "a", "set": {"#box": {"x": 1}}}, GOOD["states"][1]]), r"states\[0\]"),
    (_with(states=[GOOD["states"][0], {"name": "b", "set": {"#box": {"color": 3}}}]), "only numbers"),
    (_with(states=[GOOD["states"][0], {"name": "b", "set": {"#box": {"x": "10px"}}}]), "only numbers"),
    (_with(order=[1, 0]), "start with 0"),
    (_with(order=[0, 1, 1]), "twice in a row"),
    (_with(steps=GOOD["steps"][:1]), "2 entries"),
    (_with(seconds=3), "4 to 15"),
    (_with(steps=[{"at": 3.0, "what": "a"}, {"at": 1.0, "what": "b"}]), "increasing"),
])
def test_a_plan_that_breaks_a_rule_is_refused_with_the_reason(bad, why):
    with pytest.raises(PlanError, match=why):
        check(bad)


def test_the_video_prompt_names_every_state_and_every_moment():
    text = video_prompt(check(GOOD))
    assert "starts as {ref1} and holds still until 1 seconds" in text
    assert "Step 1, at 1 seconds: The box slides in from the left, reaching {ref2}." in text
    assert "Step 2, at 3 seconds: The box slides back out, reaching {ref1}." in text
    assert "5 second take with 2 steps" in text and "No camera movement" in text


class FakeModel:
    def __init__(self, answers):
        self.answers, self.asked, self.usage = list(answers), [], []

    def json(self, system, user, max_tokens=8000):
        self.asked.append(user)
        return self.answers.pop(0)


def test_a_rejected_plan_is_sent_back_once_with_the_reason():
    model = FakeModel([_with(order=[1, 0]), GOOD])
    p = plan("<html><body></body></html>", "open then close", model)
    assert p.order == [0, 1, 0] and len(model.asked) == 2
    assert "previous answer was rejected" in model.asked[1] and "start with 0" in model.asked[1]
    with pytest.raises(PlanError, match="rejected 2 times"):
        plan("<html><body></body></html>", "x", FakeModel([_with(seconds=99), _with(seconds=99)]))


def test_the_model_client_sends_the_key_and_reads_json_back():
    seen = {}

    def transport(url, headers, body):
        seen.update(url=url, auth=headers["Authorization"], body=json.loads(body))
        return 200, json.dumps({"choices": [{"finish_reason": "stop", "message": {"content": '{"ok": true}'}}],
                                "usage": {"total_tokens": 12}}).encode()

    llm = DeepSeek(key="k", transport=transport)
    assert llm.json("sys", "user") == {"ok": True} and llm.usage == [{"total_tokens": 12}]
    assert seen["url"].endswith("/chat/completions") and seen["auth"] == "Bearer k"
    assert seen["body"]["response_format"] == {"type": "json_object"} and seen["body"]["messages"][0]["role"] == "system"
    with pytest.raises(LLMError, match="DEEPSEEK_API_KEY"):
        DeepSeek(key="", transport=transport).json("s", "u")
    with pytest.raises(LLMError, match="HTTP 401"):
        DeepSeek(key="k", transport=lambda *a: (401, b'{"error": {"message": "bad key"}}')).json("s", "u")
    cut = lambda *a: (200, json.dumps({"choices": [{"finish_reason": "length", "message": {"content": "{"}}]}).encode())
    with pytest.raises(LLMError, match="cut off"):
        DeepSeek(key="k", transport=cut).json("s", "u")


PAGE = """<!doctype html><html><head><style>
body { margin: 0; background: #111 } #box { width: 100px; height: 60px; background: #3DDC97 }
</style></head><body><div id="row" style="height: 40px"></div>
<div id="box" style="transform: translate(-300px, 0px); opacity: 0;"></div></body></html>"""


@pytest.mark.browser
@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg is not installed")
def test_the_state_page_shows_each_state_and_reports_bad_selectors(tmp_path):
    from v2ui.browser import browser, open_anim, serve
    from v2ui.snapshot import read_state

    states = [GOOD["states"][0], GOOD["states"][1],
              {"name": "gone", "about": "", "set": {"#row": {"height": 0, "opacity": 0}, "#nothing": {"x": 5}}}]
    p = check(_with(states=states, order=[0, 1, 2]))
    (tmp_path / "states.html").write_text(state_page(PAGE, p), encoding="utf-8")
    with serve(tmp_path) as base, browser() as b:
        page = open_anim(b, tmp_path / "states.html", base, tmp_path, (640, 360))
        assert page.page.evaluate("window.anim.problems") == ["#nothing: matches nothing"]
        seen = []
        for t in (0, 1, 2, 0):
            page.seek(t)
            state = read_state(page.page)
            box = next(v for v in state.values() if v["label"] == "#box")
            row = next(v for v in state.values() if v["label"] == "#row")
            seen.append((box["x"], box["opacity"], row["height"]))
        page.close()
    assert seen == [(-300.0, 0.0, 40.0), (0.0, 1.0, 40.0), (-300.0, 0.0, 0.0), (-300.0, 0.0, 40.0)]
