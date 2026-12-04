"""The pipeline as a state machine: one orchestrator, roles called as tools, explicit ways back.

"Non-linear" here means the back edges below, not agents talking freely to each other. A stage
never calls another stage: it returns an Outcome naming where to go next, and the orchestrator
checks the move is allowed. Only the code stage writes code.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Protocol

from .workspace import Workspace


class Stage(str, Enum):
    INTENT = "intent"        # agree a brief with the person
    GENERATE = "generate"    # prompt, references, video generation, selection
    STUDY = "study"          # frames, cuts, palette, measurements of the chosen video
    SPEC = "spec"            # write the motion spec
    CODE = "code"            # implement the spec as a page that meets the contract
    VERIFY = "verify"        # render the page, compare with the video, check the contract
    ASSET = "asset"          # post-process the video itself for direct embedding
    DELIVER = "deliver"


# Where each stage may go next. Forward edges first, then the ways back and why.
TRANSITIONS: dict[Stage, tuple[Stage, ...]] = {
    Stage.INTENT: (Stage.GENERATE,),
    Stage.GENERATE: (Stage.STUDY,
                     Stage.INTENT),      # the brief is too vague to prompt from
    Stage.STUDY: (Stage.SPEC,
                  Stage.ASSET,           # the effect cannot be built in code: ship the video
                  Stage.GENERATE),       # the video is unusable: garbled, incoherent, off brief
    Stage.SPEC: (Stage.CODE,
                 Stage.STUDY),           # a measurement is missing
    Stage.CODE: (Stage.VERIFY,),
    Stage.VERIFY: (Stage.DELIVER,
                   Stage.CODE,           # the code does not match the spec
                   Stage.SPEC,           # the spec does not match the video
                   Stage.GENERATE,       # the video asks for something code cannot do
                   Stage.INTENT),        # the person changed their mind at the checkpoint
    Stage.ASSET: (Stage.DELIVER, Stage.GENERATE),
    Stage.DELIVER: (),
}


class PipelineError(RuntimeError):
    pass


@dataclass
class Outcome:
    next: Stage
    reason: str = ""
    artifacts: list[str] = field(default_factory=list)   # refs written by this step


class StageHandler(Protocol):
    def __call__(self, ws: Workspace, history: list["Step"]) -> Outcome: ...


@dataclass
class Step:
    stage: Stage
    outcome: Outcome


class Orchestrator:
    """Runs handlers stage by stage and refuses moves the state machine does not allow."""

    def __init__(self, ws: Workspace, handlers: dict[Stage, StageHandler], max_steps: int = 30):
        self.ws, self.handlers, self.max_steps = ws, handlers, max_steps
        self.history: list[Step] = []

    def run(self, start: Stage = Stage.INTENT) -> list[Step]:
        stage = start
        while stage is not Stage.DELIVER:
            if len(self.history) >= self.max_steps:
                raise PipelineError(f"stopped after {self.max_steps} steps without delivering")
            handler = self.handlers.get(stage)
            if handler is None:
                raise PipelineError(f"no handler for stage {stage.value!r}")
            outcome = handler(self.ws, self.history)
            if outcome.next not in TRANSITIONS[stage]:
                raise PipelineError(f"{stage.value} may not go to {outcome.next.value}")
            self.history.append(Step(stage, outcome))
            stage = outcome.next
        return self.history
