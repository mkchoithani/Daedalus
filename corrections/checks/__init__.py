"""Check modules. Each has CHECKS (the evidence.check names it can produce) and run(ctx) -> list[finding].
A check that cannot run raises Skip with a plain reason; check.py records it and keeps earlier results."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


class Skip(Exception):
    pass


@dataclass
class Context:
    spec_path: Path
    spec: dict
    catalog: dict
    opts: dict = field(default_factory=dict)
    log: list = field(default_factory=list)   # (check, message) lines for the console

    def part_index(self, label):
        for i, p in enumerate(self.spec.get("parts", [])):
            if p.get("label") == label:
                return i
        return None

    def joint_index(self, name):
        for i, j in enumerate(self.spec.get("joints", [])):
            if j.get("name") == name:
                return i
        return None
