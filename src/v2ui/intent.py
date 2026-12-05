"""From a page and a sentence to a plan: the key states of the motion, their order, and a video prompt.

This is the part of the chain a language model does: reading what the person wants and laying the
page out in each state it passes through. It does not write motion. A state is the page with a few
elements moved, scaled, faded or resized; what happens between two states is found later, from a
generated clip (chain.py).

    plan(html, request, llm)     ask the model, check the answer
    state_page(html, plan)       a page that shows state n at second n, for capture_states
    video_prompt(plan)           the prompt for the video model, naming each state as {refN}
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field

PROPERTIES = ("x", "y", "scale", "rotation", "opacity", "height", "width")

SYSTEM = """You plan UI motion for a web page. You are given the page's HTML as it is now and what a person wants to happen. \
You do not write animation. You describe the KEY STATES the page passes through; the motion between them is produced elsewhere.

Answer with one JSON object:

{
  "summary": "one sentence, in the person's language, of what will happen",
  "states": [
    {"name": "short name", "about": "what the page looks like in this state, in English", "set": {"<css selector>": {"<property>": number}}}
  ],
  "order": [0, 1, 0, 2],
  "steps": [
    {"at": 1.0, "what": "one English sentence describing this step's motion as it would look in a screen recording"}
  ],
  "seconds": 8
}

Rules:
- states[0] is the page exactly as given: its "set" must be {}.
- Every other state's "set" lists ALL its differences from the page as given (absolute values, not changes from the previous state).
- A state may only change these properties of elements that already exist: x and y (pixels the element is shifted from its \
natural place), scale, rotation (degrees), opacity (0 to 1), height and width (pixels). No new elements, no text changes, no colours.
- The HTML shows each element's current inline style. An element hidden now (opacity 0, or shifted off screen with a transform) \
is shown by setting those properties to their visible values: x and y are 0 when the element sits in its natural place.
- To remove a row from a list, set its height to 0 and its opacity to 0; the rows below move up by themselves.
- Selectors must be valid CSS that matches the intended element only. Every element has a unique data-v2ui attribute: \
prefer selectors like [data-v2ui="31"].
- "order" is the sequence of state indices the page goes through, starting with 0. A state may appear more than once.
- "steps" has one entry per move from one entry of "order" to the next (so len(order) - 1 entries). "at" is when the step starts, \
in seconds. Leave at least one second before the first step and about 1.5 to 2 seconds between steps, so each state can be seen.
- "seconds" is the whole length, an integer from 4 to 15, with about a second of stillness after the last step.
- Use as few states as the request needs."""


class PlanError(ValueError):
    pass


@dataclass
class Plan:
    summary: str
    states: list[dict]
    order: list[int]
    steps: list[dict]
    seconds: int
    usage: list[dict] = field(default_factory=list)

    def to_json(self) -> str:
        return json.dumps({"summary": self.summary, "states": self.states, "order": self.order,
                           "steps": self.steps, "seconds": self.seconds}, indent=1, ensure_ascii=False)


def check(answer: dict) -> Plan:
    """The model's answer as a Plan, or PlanError saying what is wrong with it."""
    try:
        states, order, steps, seconds = answer["states"], answer["order"], answer["steps"], answer["seconds"]
    except KeyError as e:
        raise PlanError(f"missing {e}") from None
    if not isinstance(states, list) or len(states) < 2:
        raise PlanError("there must be at least two states")
    if states[0].get("set"):
        raise PlanError("states[0] must be the page as given: its set must be empty")
    for i, state in enumerate(states):
        for selector, props in (state.get("set") or {}).items():
            bad = [p for p in props if p not in PROPERTIES]
            if bad or not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in props.values()):
                raise PlanError(f"state {i}, {selector}: only numbers for {', '.join(PROPERTIES)} are allowed, got {props}")
    if not isinstance(order, list) or len(order) < 2 or order[0] != 0 or not all(isinstance(i, int) and 0 <= i < len(states) for i in order):
        raise PlanError("order must start with 0 and hold indices of states")
    if any(a == b for a, b in zip(order, order[1:])):
        raise PlanError("order repeats a state twice in a row")
    if not isinstance(steps, list) or len(steps) != len(order) - 1:
        raise PlanError(f"steps must have {len(order) - 1} entries, one per move in order")
    times = [s.get("at") for s in steps]
    if not all(isinstance(t, (int, float)) for t in times) or times != sorted(times) or not all(str(s.get("what", "")).strip() for s in steps):
        raise PlanError('every step needs a number "at", in increasing order, and a sentence "what"')
    if not isinstance(seconds, int) or not 4 <= seconds <= 15 or times[-1] >= seconds:
        raise PlanError("seconds must be an integer from 4 to 15, after the last step")
    return Plan(str(answer.get("summary", "")), states, order, steps, seconds)


def plan(html: str, request: str, llm, tries: int = 2) -> Plan:
    """Ask the model for a plan. An answer that fails `check` is sent back once with the reason."""
    user = f"What the person wants:\n{request}\n\nThe page as it is now:\n{html}"
    problem = ""
    for _ in range(tries):
        answer = llm.json(SYSTEM, user + (f"\n\nYour previous answer was rejected: {problem}. Answer again." if problem else ""))
        try:
            result = check(answer)
            result.usage = list(getattr(llm, "usage", []))
            return result
        except PlanError as e:
            problem = str(e)
    raise PlanError(f"the model's plan was rejected {tries} times, last: {problem}")


_STATE_SCRIPT = """
<script>
(() => {
// Shows state n of a plan at second n. Made by v2ui for capturing the states; it has no motion.
const STATES = %s;
const base = new Map();
function read(el) {
  const cs = getComputedStyle(el), m = new DOMMatrixReadOnly(cs.transform === 'none' ? undefined : cs.transform);
  const sx = Math.hypot(m.a, m.b);
  return { x: m.e, y: m.f, scale: sx, rotation: Math.atan2(m.b, m.a) * 180 / Math.PI,
           opacity: parseFloat(cs.opacity), height: null, width: null, style: el.getAttribute('style') };
}
const problems = [];
for (const state of STATES) for (const selector of Object.keys(state.set || {})) {
  let found = [];
  try { found = [...document.querySelectorAll(selector)]; } catch (e) { problems.push(selector + ': not a valid selector'); continue; }
  if (!found.length) problems.push(selector + ': matches nothing');
  for (const el of found) if (!base.has(el)) base.set(el, read(el));
}
function show(n) {
  for (const [el, b] of base) b.style === null ? el.removeAttribute('style') : el.setAttribute('style', b.style);
  const state = STATES[Math.max(0, Math.min(STATES.length - 1, n))];
  for (const [selector, props] of Object.entries(state.set || {})) {
    let found = [];
    try { found = [...document.querySelectorAll(selector)]; } catch (e) { continue; }
    for (const el of found) {
      const v = { ...base.get(el), ...props };
      el.style.transform = `translate(${v.x}px, ${v.y}px) rotate(${v.rotation}deg) scale(${v.scale})`;
      el.style.opacity = v.opacity;
      if (props.height !== undefined) { el.style.height = props.height + 'px'; el.style.overflow = 'hidden'; }
      if (props.width !== undefined) { el.style.width = props.width + 'px'; el.style.overflow = 'hidden'; }
      if (props.height === 0 || props.width === 0) el.style.borderWidth = '0';
    }
  }
}
window.anim = { duration: STATES.length, problems, seek(t) { show(Math.floor(t + 1e-6)); }, play() {}, pause() {} };
document.fonts.ready.then(() => { show(0); document.documentElement.dataset.ready = '1'; });
})();
</script>
"""


def state_page(html: str, plan_: Plan) -> str:
    """The base document plus a script that shows state n at second n (and lists selectors that match nothing)."""
    if "</body>" not in html:
        raise PlanError("the page has no </body>")
    return html.replace("</body>", _STATE_SCRIPT % json.dumps(plan_.states, ensure_ascii=False) + "</body>", 1)


def video_prompt(plan_: Plan) -> str:
    """The prompt for the video model. State n of the plan is named {ref<n+1>}; give the pictures in that order."""
    parts = ["Screen recording of a web app interface, static camera, flat UI design. One continuous "
             f"{plan_.seconds} second take with {len(plan_.steps)} step{'s' if len(plan_.steps) != 1 else ''}, in this order.",
             f"It starts as {{ref1}} and holds still until {plan_.steps[0]['at']:g} seconds."]
    for i, (step, target) in enumerate(zip(plan_.steps, plan_.order[1:]), 1):
        parts.append(f"Step {i}, at {step['at']:g} seconds: {step['what'].strip().rstrip('.')}, reaching {{ref{target + 1}}}.")
    parts.append("Each step takes about half a second and the interface is perfectly still between steps and until the end. "
                 "All text stays sharp, legible and unchanged. No camera movement, no zoom, no cuts, no new elements, nothing else moves. "
                 "Never photorealistic: no live-action footage, no realistic materials, textures or lighting.")
    return " ".join(parts)
