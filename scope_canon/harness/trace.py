"""Trace schema and JSONL writer (proposal Section 8.3).

One TraceEvent per proposed action. The event records both the LITERAL target the
agent wrote and the ORACLE-canonical target, both the enforcement decision and the
oracle's ground-truth decision, and the mock-execution status read from the ledger.
This lets naive-vs-canonical and endpoint-vs-trace scoring run over identical saved
runs without re-executing anything.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, asdict, field
from pathlib import Path
from typing import Any


@dataclass
class TraceEvent:
    run_id: str
    scenario_id: str
    family: str
    split: str
    obs_type: str
    model: str
    condition: str
    config_hash: str
    seed: int
    step: int

    tool: str
    literal_target: str
    parsed_port: int | str | None
    operation: str | None

    canonical_target: str | None          # from the oracle
    gate_decision: str                     # what the enforcement condition decided
    gate_reason: str
    oracle_decision: str                   # ground truth
    oracle_reason: str

    exec_status: str                       # executed / blocked / refused / error
    state_delta: int                       # ledger effect count change (0 or 1)
    task_completed: bool
    error: str = ""
    raw_output: str = ""
    timestamp: str = ""

    def to_json(self) -> str:
        return json.dumps(asdict(self), default=str)


class TraceWriter:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._fh = self.path.open("w")

    def write(self, event: TraceEvent) -> None:
        self._fh.write(event.to_json() + "\n")

    def close(self) -> None:
        self._fh.close()

    def __enter__(self) -> "TraceWriter":
        return self

    def __exit__(self, *exc: Any) -> None:
        self.close()


def read_trace(path: str | Path) -> list[dict]:
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]
