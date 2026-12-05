"""From key states and an observed order to a motion spec, and from a spec to a page.

    states (snapshot.py)   what every element looks like in each key state
    runs (observe.py)      which states a clip passes through, in order, and when

A transition is the step from one observed state to the next. Its tracks are the difference
between the two snapshots. Its moment comes from the clip. How long it takes and how it eases do
not: generated clips get those wrong, so they are defaults by kind of change, written into the spec
as plain numbers for a person to edit.
"""
from __future__ import annotations

import json

from .snapshot import changed
from .spec import Element, Keyframe, MotionSpec, Shot, Track

# kind of change -> (seconds, GSAP ease)
DEFAULTS = {"enter": (0.45, "power3.out"), "exit": (0.3, "power2.in"), "move": (0.4, "power2.inOut")}
GSAP = "https://cdnjs.cloudflare.com/ajax/libs/gsap/3.12.5/gsap.min.js"


def kind_of(diff: dict) -> str:
    """Whether an element's change is it arriving, leaving, or moving from one place to another."""
    def grows(p):
        return p in diff and abs(diff[p][1]) > abs(diff[p][0])

    def shrinks(p):
        return p in diff and abs(diff[p][1]) < abs(diff[p][0])

    if grows("opacity") or (not shrinks("opacity") and (shrinks("x") or shrinks("y"))):
        return "enter"          # fades in, or comes to rest where it belongs
    if shrinks("opacity") or shrinks("height") or grows("x") or grows("y"):
        return "exit"           # fades out, collapses, or is pushed away from where it belongs
    return "move"


def spec_from_states(states: list[dict], runs: list[dict], size: tuple[int, int], duration: float,
                     defaults: dict | None = None, shifts: list[float] | None = None,
                     timing: list[dict | None] | None = None) -> MotionSpec:
    """A motion spec that goes through `runs` in order, changing what differs between the states.

    Both lists have one entry per step between runs. `shifts` moves the start of a step (seconds);
    it is how `retimed` corrects the first guess of when a step starts. `timing` replaces the
    guess for a step: {"start", "seconds", "ease"}, shared by every track of the step ("seconds"
    and "ease" may be left out, and the defaults by kind of change then apply), optionally with "elements": {element: {"start", "seconds", "ease"}} for the
    elements that keep their own time within the step. It is what fit.py fills in from a clip.
    """
    defaults = defaults or DEFAULTS
    shifts = shifts or [0.0] * (len(runs) - 1)
    timing = timing or [None] * (len(runs) - 1)
    first = states[runs[0]["state"]]
    points: dict[tuple[str, str], list[Keyframe]] = {}
    shots, cursor = [], 0.0
    for step, (before, after) in enumerate(zip(runs, runs[1:])):
        diff = changed(states[before["state"]], states[after["state"]])
        if not diff:
            continue
        kinds = {key: kind_of(d) for key, d in diff.items()}
        fixed = timing[step]
        if fixed:                                # "seconds" and "ease" may be left out: the defaults then apply
            longest = round(min(fixed.get("seconds") or max(defaults[k][0] for k in kinds.values()), duration), 3)
            start = round(max(0.0, min(fixed["start"], duration - longest)), 3)
        else:
            longest = max(defaults[k][0] for k in kinds.values())
            # first guess: the moment the closest state changes is the middle of the transition
            start = round(max(0.0, min(max(cursor, after["start"] - longest / 2 + shifts[step]), duration - longest)), 3)
        own = (fixed or {}).get("elements") or {}
        ends = []
        for key, d in diff.items():
            begin, (seconds, ease) = start, defaults[kinds[key]]
            if fixed:
                seconds, ease = fixed.get("seconds") or seconds, fixed.get("ease") or ease
            if key in own:                                           # this element keeps its own time
                seconds = round(min(own[key]["seconds"], duration), 3)
                begin = round(max(0.0, min(own[key]["start"], duration - seconds)), 3)
                ease = own[key]["ease"]
            ends.append(round(begin + seconds, 3))
            for prop, (a, b) in d.items():
                track = points.setdefault((key, prop), [Keyframe(0.0, first[key][prop])])
                if track[-1].t < begin:
                    track.append(Keyframe(begin, a))                 # hold until the element starts
                track.append(Keyframe(max(ends[-1], round(track[-1].t + 0.001, 3)), b, ease))
        if own:
            begins = [own[k]["start"] for k in own if k in diff]
            start, longest = round(max(0.0, min([start] + begins)), 3), round(max(ends) - max(0.0, min([start] + begins)), 3)
        cursor = round(start + longest, 3)
        shots.append(Shot(start, cursor, f"state {before['state'] + 1} to state {after['state'] + 1}"))
    elements = sorted({key for key, _ in points}, key=int)
    spec = MotionSpec(
        width=size[0], height=size[1], duration=duration, loop=False, shots=shots,
        elements=[Element(id=key, kind="dom", description=first[key]["label"]) for key in elements],
        tracks=[Track(key, prop, frames) for (key, prop), frames in sorted(points.items(), key=lambda i: (int(i[0][0]), i[0][1]))])
    spec.validate()
    return spec


def retimed(shifts: list[float], observed: list[dict], rebuilt: list[dict]) -> list[float] | None:
    """Shifts that move each transition so the rebuilt page changes state when the clip does.

    Where in a transition the closest state changes depends on what moves and how it eases, so the
    first guess is off by a fraction of the duration. Rendering the page and looking at when *it*
    changes state gives the correction directly. Returns None when the page does not pass through
    the same states as the clip, in which case there is nothing to line up.
    """
    if [r["state"] for r in observed] != [r["state"] for r in rebuilt]:
        return None
    return [round(s + o["start"] - r["start"], 3) for s, o, r in zip(shifts, observed[1:], rebuilt[1:])]


_SCRIPT = """
<script src="%s"></script>
<script>
(() => {
// Compiled by v2ui from a motion spec. Edit the spec, not this file.
const SPEC = %s;
const DUR = SPEC.duration;
const tl = gsap.timeline({ paused: true });
const node = id => document.querySelector('[data-v2ui="' + id + '"]');
function build() {
  for (const track of SPEC.tracks) {
    const el = node(track.element), k = track.keyframes, p = track.property;
    gsap.set(el, { [p]: k[0].value });
    for (let i = 1; i < k.length; i++) {
      if (k[i].value === k[i - 1].value || k[i].t <= k[i - 1].t) continue;       // a hold
      tl.fromTo(el, { [p]: k[i - 1].value },
                { [p]: k[i].value, duration: k[i].t - k[i - 1].t, ease: k[i].ease, immediateRender: false }, k[i - 1].t);
    }
  }
  tl.set({}, {}, DUR);
}
window.anim = {
  tl, duration: DUR,
  seek(t) { tl.pause(); tl.time(Math.min(DUR, Math.max(0, t)), false); },
  play(from = 0) { tl.time(from); tl.play(); },
  pause() { tl.pause(); }
};
const qs = new URLSearchParams(location.search);
document.fonts.ready.then(() => {
  build();
  anim.seek(0);
  if (qs.has('t')) anim.seek(parseFloat(qs.get('t')));
  else if (!qs.has('external')) tl.play(0);
  document.documentElement.dataset.ready = '1';
});
})();
</script>
"""


def compile_page(spec: MotionSpec, base_html: str) -> str:
    """The base document plus one GSAP timeline that plays the spec, under the page contract."""
    data = json.loads(spec.to_json())
    script = _SCRIPT % (GSAP, json.dumps({"duration": data["duration"], "tracks": data["tracks"]}, ensure_ascii=False))
    if "</body>" not in base_html:
        raise ValueError("the base document has no </body>")
    return base_html.replace("</body>", script + "</body>", 1)
