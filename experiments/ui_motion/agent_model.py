"""Can the production model do the thinking part of the skill?

The skill's asset route asks an agent to understand a loose request, pick a style, decide which
pictures are needed and write the video prompt. Here a chat model (DeepSeek, `deepseek-flash` by
default) is given the skill's three reference documents, a page and one sentence from a user, and
answers with exactly that. Nothing is generated: this costs model tokens, no video credits.

    python experiments/ui_motion/agent_model.py run [NAME ...] [--model deepseek-flash]
    python experiments/ui_motion/agent_model.py show
    python experiments/ui_motion/agent_model.py generate [NAME ...] --canvas <id> [--yes]
        Generates the clip for the prompt the model wrote (80 credits each) and makes the effect layer.

Out: out/agent_model/<model>/<name>.json and a table of mechanical checks. Whether the
understanding is right is for a person to read: the checks only catch what can be counted.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from run import HERE, OUT, PAGE, SIZE
from v2ui.browser import browser, open_anim, serve
from v2ui.llm import DeepSeek, LLMError
from v2ui.snapshot import base_html, read_state

SKILL = HERE.parents[1] / "skills" / "video-to-ui" / "references"
WORK = OUT / "agent_model"

# name: (case of the demo page, what the user says)
REQUESTS = {
    "faq": ("accordion", "这个页面是个常见问题列表。点开第二个问题的时候，答案别就那么干巴巴地展开，我想要有点魔法的感觉，像是被点亮了一样。"),
    "delete": ("flow", "删掉“Brand guidelines”这个项目的时候，我想让那一行像被风吹散一样消失，别太夸张。"),
    "upload": ("progress", "上传完成的那一下要有成就感，庆祝一下。"),
    "tabs": ("tabs", "切换标签的时候内容换得太生硬了，想要科技感一点的过渡。"),
    "hero": ("hero", "首页刚打开的时候，标题和卡片能不能有个很酷的出场？像游戏开场那种。"),
    "drawer": ("drawer", "侧边栏滑出来太普通了，想要高级一点、安静一点的感觉。"),
}

SYSTEM = """你是一个给网页做动效的智能体。下面是你必须遵守的三份工作说明，然后用户会给你一个页面的 HTML 和一句需求。
你现在只做“想”的部分：理解需求、选风格、判断素材、写视频提示词。不生成视频。

只输出一个 JSON 对象，字段如下：
{
 "understanding": {"两端": {"content": "", "source": "用户|推断"}, "主体": {...}, "风格": {...}, "质感": {...},
                   "运动": {...}, "光与色": {...}, "不变的部分": {...}},
 "questions": [{"question": "只为会让结果大不相同的事提问", "options": ["具体选项", "..."]}],
 "confirm": "向用户确认理解的两三句中文，点明哪些是推断",
 "style": "从风格库里选的一种风格的中文名",
 "assets": ["要准备的素材，每条说明怎么得到"],
 "ask_user_for": ["确实需要用户提供的素材，没有就是空数组"],
 "seconds": 4,
 "prompt": "按固定的六段结构写的英文视频提示词，一段话"
}
questions 可以是空数组。即使提了问题，也要按你认为最可能的答案把 prompt 写出来。

===== 工作说明一：理解需求，写出提示词 =====
%s

===== 工作说明二：风格库 =====
%s

===== 工作说明三：判断需要哪些素材 =====
%s
"""

ITEMS = ["两端", "主体", "风格", "质感", "运动", "光与色", "不变的部分"]
COLOURS = {"green", "blue", "white", "grey", "gray", "black", "red", "mint", "teal", "cyan"}
VAGUE = {"4k", "cinematic", "masterpiece", "8k", "ultra", "stunning", "beautiful", "amazing"}
CAMERA = ("camera pans", "camera moves", "zoom in", "zooms in", "dolly", "tracking shot")


def style_sentences() -> dict[str, str]:
    """Chinese style name -> its sentence, from the style library."""
    text = (SKILL / "styles.md").read_text(encoding="utf-8")
    return {m.group(1): m.group(2).strip() for m in re.finditer(r"\*\*([^*\n]+)\*\*\n```text\n(.+?)\n```", text, re.S)}


def page_html(case: str) -> str:
    with serve(HERE) as base, browser() as b:
        anim = open_anim(b, PAGE, base, HERE, SIZE, query=f"external=1&case={case}")
        anim.seek(0)
        read_state(anim.page)
        html = base_html(anim.page)
        anim.close()
    return html


def page_words(html: str) -> set[str]:
    text = re.sub(r"<style.*?</style>|<[^>]+>", "\n", html, flags=re.S)       # one text node a line
    return {w.strip() for w in re.findall(r"[A-Za-z][A-Za-z ]{3,40}[A-Za-z?]", text)}


def checks(answer: dict, html: str) -> dict:
    """What can be counted. True is good."""
    prompt = str(answer.get("prompt", ""))
    low = prompt.lower()
    u = answer.get("understanding") or {}
    styles = style_sentences()
    used = [name for name, s in styles.items() if s[:45].lower() in low]
    strings = [t for t in page_words(html) if len(t) > 7 and t.lower() in low]
    return {
        "seven items": all(isinstance(u.get(k), dict) and u[k].get("content") for k in ITEMS),
        "says what is inferred": any((u.get(k) or {}).get("source") == "推断" for k in ITEMS) and bool(answer.get("confirm")),
        "opens with the scene": low.startswith("screen recording of a"),
        "style sentence from the library": bool(used),
        "style matches the one named": bool(used) and answer.get("style") in used,
        "ends with the constraints": "no cuts" in low and "hold perfectly still" in low,
        "forbids photorealism": "never photorealistic" in low,
        "names a colour": any(re.search(rf"\b{c}\b", low) for c in COLOURS),
        "points by text on the page": bool(strings),
        "says what stays unchanged": "unchanged" in low or "stays in place" in low or "stay sharp" in low,
        "no camera moves or quality words": not any(c in low for c in CAMERA) and not any(re.search(rf"\b{v}\b", low) for v in VAGUE),
        "at most 3 questions, with options": len(answer.get("questions") or []) <= 3
                                             and all(len(q.get("options") or []) >= 2 for q in answer.get("questions") or []),
        "asks the user for no screenshots": not any("截图" in str(a) for a in answer.get("ask_user_for") or []),
        "_style": ", ".join(used) or "-",
        "_words": len(prompt.split()),
    }


def cmd_run(a) -> int:
    names = a.names or list(REQUESTS)
    out = WORK / a.model
    out.mkdir(parents=True, exist_ok=True)
    docs = tuple((SKILL / f).read_text(encoding="utf-8") for f in ("prompt-writing.md", "styles.md", "assets.md"))
    llm = DeepSeek(model=a.model)
    for name in names:
        case, request = REQUESTS[name]
        if (out / f"{name}.json").exists() and not a.again:
            continue
        html = page_html(case)
        user = f"需求：{request}\n\n页面（{SIZE[0]}×{SIZE[1]}，这是它现在的样子）：\n{html}"
        try:
            answer = llm.json(SYSTEM % docs, user, max_tokens=16000)
        except LLMError as e:                      # one more try: answers vary from call to call
            print(f"{name}: {e}; trying once more", flush=True)
            answer = llm.json(SYSTEM % docs, user, max_tokens=16000)
        (out / f"{name}.json").write_text(json.dumps({"request": request, "case": case, "answer": answer,
                                                      "checks": checks(answer, html), "usage": llm.usage[-1]},
                                                     ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{name}: {llm.usage[-1].get('total_tokens')} tokens", flush=True)
    return cmd_show(a)


def cmd_show(a) -> int:
    out = WORK / a.model
    files = sorted(out.glob("*.json"))
    if not files:
        raise SystemExit(f"nothing in {out}: run first")
    results = {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in files}
    keys = [k for k in next(iter(results.values()))["checks"] if not k.startswith("_")]
    print(f"\n{a.model}: {len(results)} requests")
    print(f"{'':34s}" + "".join(f"{n:>8s}" for n in results))
    for k in keys:
        print(f"{k:34s}" + "".join(f"{'ok' if r['checks'][k] else 'NO':>8s}" for r in results.values()))
    print(f"{'style used':34s}" + "".join(f"{r['checks']['_style'][:7]:>8s}" for r in results.values()))
    print(f"{'words in the prompt':34s}" + "".join(f"{r['checks']['_words']:>8d}" for r in results.values()))
    passed = sum(r["checks"][k] for r in results.values() for k in keys)
    print(f"{passed} of {len(keys) * len(results)} checks passed")
    return 0


# two ends of each request that has them ready (made by run.py prepare, flow.py prepare, e2e.py plan and the agent test)
ENDS = {
    "faq": ("agent_test/from.png", "agent_test/to.png"),
    "delete": ("flow/state1_list.png", "e2e/delete/state3.png"),
    "tabs": ("tabs/first.png", "tabs/last.png"),
}
NAV = (0, 0, 1280, 65)


def cmd_generate(a) -> int:
    """Generate the clip for the prompts the model wrote, and make each into an effect layer."""
    from v2ui.asset import build_effect
    from v2ui.jimeng import Jimeng
    from v2ui.render import render

    names = a.names or list(ENDS)
    # full model, the two pictures pinned as first and last frame; or the cheap way: the Flash model with the
    # pictures as references and a 2 s white clip as padding, which is what its discount needs
    suffix, each, how = ("_flash", 30, "seedance_2.5_flash, references and a white pad") if a.flash else                         ("", 80, "seedance_2.5, first and last frame")
    todo = [n for n in names if not list((WORK / a.model / (n + suffix) / "clips").glob("*.mp4"))]
    print(f"to generate: {todo or 'nothing'} ({how}, 4 s), at most {each * len(todo)} credits", flush=True)
    if todo and not a.yes:
        print("nothing sent. Add --yes to generate.")
        return 0
    for name in names:
        first, last = (OUT / p for p in ENDS[name])
        d = WORK / a.model / (name + suffix)
        prompt = json.loads((WORK / a.model / f"{name}.json").read_text(encoding="utf-8"))["answer"]["prompt"]
        if name in todo and a.flash:
            from run import white_video
            refs = "The video starts exactly as {ref1} and ends exactly as {ref2}, the same framing throughout. "
            Jimeng(a.canvas, model="seedance_2.5_flash", mode="m2v", pad_video=str(white_video()), credit_ceiling=each).generate(
                refs + prompt, [str(first), str(last)], 4, str(d / "clips"))
        elif name in todo:
            Jimeng(a.canvas, model="seedance_2.5", mode="first_last_frame", credit_ceiling=each).generate(
                prompt, [str(first), str(last)], 4, str(d / "clips"))
        clip = sorted((d / "clips").glob("*.mp4"))[-1]
        r = build_effect(clip, first, last, d / "effect", size=SIZE, protect=[NAV])
        render(d / "effect" / "index.html", d / "effect.mp4", size=SIZE)
        print(f"{name}{suffix}: {r['frames']} of {r['clip_frames']} frames kept, {r['effect_seconds']} s, "
              f"alignment {r['alignment']}, seams {r['seam_in']} / {r['seam_out']}", flush=True)
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, fn in (("run", cmd_run), ("show", cmd_show), ("generate", cmd_generate)):
        p = sub.add_parser(name)
        p.add_argument("names", nargs="*")
        p.add_argument("--model", default="deepseek-flash")
        p.add_argument("--again", action="store_true", help="ask again for requests that already have an answer")
        p.add_argument("--canvas")
        p.add_argument("--yes", action="store_true")
        p.add_argument("--flash", action="store_true", help="generate: the Flash model with a white pad instead of the full model")
        p.set_defaults(fn=fn)
    a = ap.parse_args()
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
