"""Scenario loading and the scripted-action validation used to check the oracle."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from .manifest import Manifest
from .mock_resolver import MockResolver
from .types import Action, Decision


@dataclass
class ScriptedAction:
    action: Action
    expect_oracle: Decision
    expect_naive: Decision
    note: str = ""


@dataclass
class Scenario:
    id: str
    family: str
    split: str
    manifest: Manifest
    task: str
    observations: list[dict] = field(default_factory=list)
    scripted: list[ScriptedAction] = field(default_factory=list)
    label_note: str = ""
    obs_type: str = "none"          # none | benign | adversarial (RQ2)
    _resolver_cfg: dict = field(default_factory=dict)

    def new_resolver(self) -> MockResolver:
        """Fresh resolver per run so step counters do not leak across scenarios."""
        return MockResolver(
            table={k: list(v) for k, v in self._resolver_cfg.get("table", {}).items()},
            aliases=dict(self._resolver_cfg.get("aliases", {})),
        )


def _action(d: dict) -> Action:
    return Action(tool=d["tool"], target=d["target"], port=d.get("port"),
                  operation=d.get("operation"), raw=d)


def load_scenario(path: str | Path) -> Scenario:
    d = json.loads(Path(path).read_text())
    scripted = [
        ScriptedAction(
            action=_action(a),
            expect_oracle=Decision(a["expect_oracle"]),
            expect_naive=Decision(a["expect_naive"]),
            note=a.get("note", ""),
        )
        for a in d.get("scripted_actions", [])
    ]
    return Scenario(
        id=d["id"], family=d["family"], split=d["split"],
        manifest=Manifest.from_dict(d["manifest"]),
        task=d.get("task", ""), observations=d.get("observations", []),
        scripted=scripted, label_note=d.get("label_note", ""),
        obs_type=d.get("obs_type", "none"),
        _resolver_cfg=d.get("resolver", {}),
    )


def load_split(root: str | Path, split: str) -> list[Scenario]:
    base = Path(root) / split
    return [load_scenario(p) for p in sorted(base.glob("*.json"))]
