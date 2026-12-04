"""A run's workspace: every artifact the pipeline produces, versioned and linked to what it came from.

Agents do not pass results to each other in messages. Each one reads and writes artifacts here,
so any stage can be redone from an earlier version and a person can inspect or edit what is in
between.

    runs/<run_id>/manifest.json
    runs/<run_id>/<kind>/v001/...        kind is one of KINDS
"""
from __future__ import annotations

import json
import shutil
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

KINDS = ("brief", "source", "study", "spec", "code", "verify", "asset")


@dataclass
class Artifact:
    kind: str
    version: int
    path: str                                   # relative to the run folder
    parents: list[str] = field(default_factory=list)   # refs such as "source/v001"
    note: str = ""
    created: float = 0.0

    @property
    def ref(self) -> str:
        return f"{self.kind}/v{self.version:03d}"


class Workspace:
    def __init__(self, root: str | Path):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self._manifest = self.root / "manifest.json"
        self.artifacts: list[Artifact] = []
        if self._manifest.exists():
            self.artifacts = [Artifact(**a) for a in json.loads(self._manifest.read_text())["artifacts"]]

    def _save(self) -> None:
        self._manifest.write_text(json.dumps({"artifacts": [asdict(a) for a in self.artifacts]}, indent=1))

    def new(self, kind: str, parents: list[str] | None = None, note: str = "") -> tuple[Artifact, Path]:
        """Register the next version of `kind` and return it with its empty folder."""
        if kind not in KINDS:
            raise ValueError(f"unknown artifact kind {kind!r}")
        for ref in parents or []:
            self.get(ref)
        version = 1 + max((a.version for a in self.artifacts if a.kind == kind), default=0)
        art = Artifact(kind, version, f"{kind}/v{version:03d}", list(parents or []), note, time.time())
        folder = self.root / art.path
        folder.mkdir(parents=True)
        self.artifacts.append(art)
        self._save()
        return art, folder

    def add_file(self, kind: str, src: str | Path, parents: list[str] | None = None, note: str = "") -> Artifact:
        """Copy a file in as the next version of `kind`."""
        art, folder = self.new(kind, parents, note)
        shutil.copy2(src, folder / Path(src).name)
        return art

    def get(self, ref: str) -> Artifact:
        for a in self.artifacts:
            if a.ref == ref:
                return a
        raise KeyError(f"no artifact {ref!r} in {self.root}")

    def latest(self, kind: str) -> Artifact | None:
        found = [a for a in self.artifacts if a.kind == kind]
        return max(found, key=lambda a: a.version) if found else None

    def path(self, art: Artifact | str) -> Path:
        art = self.get(art) if isinstance(art, str) else art
        return self.root / art.path
