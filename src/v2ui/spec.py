"""Motion spec: the explicit, measurable description of an effect that sits between video and code.

The spec is what the study stage writes down and what the code stage implements. Keeping it as
data lets a person edit timing and easing directly, and lets the verify stage say which track is
wrong instead of only "the frames differ".
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

SPEC_VERSION = 1
PROPERTIES = {"x", "y", "scaleX", "scaleY", "rotation", "opacity", "height", "width",
              "fill", "stroke", "d", "attr", "clip"}


class SpecError(ValueError):
    pass


@dataclass
class Keyframe:
    t: float                    # seconds on the stage clock
    value: object               # number, color or path, depending on the property
    ease: str = "none"          # GSAP ease name used to reach this keyframe from the previous one


@dataclass
class Track:
    element: str                # id of the element this track drives
    property: str               # one of PROPERTIES
    keyframes: list[Keyframe] = field(default_factory=list)


@dataclass
class Element:
    id: str
    kind: str                   # rect, circle, path, text, group; dom for an element of an HTML page
    description: str = ""
    attrs: dict = field(default_factory=dict)


@dataclass
class Shot:
    start: float
    end: float
    description: str


@dataclass
class MotionSpec:
    width: int
    height: int
    duration: float
    fps: float = 24.0
    loop: bool = True
    palette: list[str] = field(default_factory=list)
    shots: list[Shot] = field(default_factory=list)
    elements: list[Element] = field(default_factory=list)
    tracks: list[Track] = field(default_factory=list)
    version: int = SPEC_VERSION

    def validate(self) -> None:
        """Raise SpecError on the first inconsistency."""
        if self.width <= 0 or self.height <= 0 or self.duration <= 0:
            raise SpecError("width, height and duration must be positive")
        ids = [e.id for e in self.elements]
        if len(ids) != len(set(ids)):
            raise SpecError("element ids must be unique")
        for shot in self.shots:
            if not 0 <= shot.start < shot.end <= self.duration:
                raise SpecError(f"shot {shot.start}-{shot.end} is outside 0-{self.duration}")
        for track in self.tracks:
            where = f"track {track.element}.{track.property}"
            if track.element not in ids:
                raise SpecError(f"{where}: unknown element")
            if track.property not in PROPERTIES:
                raise SpecError(f"{where}: unknown property")
            times = [k.t for k in track.keyframes]
            if times != sorted(times):
                raise SpecError(f"{where}: keyframes are not in time order")
            if times and not 0 <= times[0] <= times[-1] <= self.duration:
                raise SpecError(f"{where}: keyframes are outside 0-{self.duration}")

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=1, ensure_ascii=False)

    def save(self, path: str | Path) -> None:
        self.validate()
        Path(path).write_text(self.to_json(), encoding="utf-8")

    @classmethod
    def from_dict(cls, d: dict) -> "MotionSpec":
        d = dict(d)
        if d.get("version", SPEC_VERSION) != SPEC_VERSION:
            raise SpecError(f"unsupported spec version {d.get('version')}")
        d["shots"] = [Shot(**s) for s in d.get("shots", [])]
        d["elements"] = [Element(**e) for e in d.get("elements", [])]
        d["tracks"] = [Track(t["element"], t["property"], [Keyframe(**k) for k in t.get("keyframes", [])])
                       for t in d.get("tracks", [])]
        spec = cls(**d)
        spec.validate()
        return spec

    @classmethod
    def load(cls, path: str | Path) -> "MotionSpec":
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))
