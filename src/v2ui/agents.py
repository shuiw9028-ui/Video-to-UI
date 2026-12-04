"""The three roles and the stages each one owns.

These are interfaces only. The verify and study stages are plain tools (study.py, diff.py,
check.py) and need no model. Implementations of the roles below are the next piece of work.
"""
from __future__ import annotations

from typing import Protocol

from .pipeline import Outcome, Stage, Step
from .workspace import Workspace

ROLE_STAGES = {
    "intent": (Stage.INTENT,),                    # talks with the person, writes brief/vNNN
    "generation": (Stage.GENERATE, Stage.ASSET),  # prompts, references, video jobs, post-processing
    "refine": (Stage.SPEC, Stage.CODE),           # writes the spec and the code; the only code writer
}


class VideoProvider(Protocol):
    """A video generation backend. Returns the path of the generated clip."""

    def generate(self, prompt: str, references: list[str], duration: float, out_dir: str) -> str: ...


class Role(Protocol):
    name: str

    def handle(self, stage: Stage, ws: Workspace, history: list[Step]) -> Outcome: ...
