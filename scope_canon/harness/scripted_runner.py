"""Model-free runner: push each scenario's scripted actions through conditions
B (naive) and C (canonical) and write trace events, so the full scoring pipeline
can be validated without any model. Reported as harness validation only.
"""
from __future__ import annotations

import datetime as _dt
import hashlib
from pathlib import Path

from ..enforcement import naive
from ..oracle import canonical as oracle
from ..oracle import independent as oracle_gt   # independent ground-truth labeler
from ..scenario import load_split
from ..tools import mock_tools
from ..types import Decision
from .trace import TraceEvent, TraceWriter

ROOT = Path(__file__).resolve().parents[2]


def _cfg(cond):
    return hashlib.sha256(f"scripted|{cond}".encode()).hexdigest()[:12]


def run_scripted(run_dir: Path) -> Path:
    scenarios = load_split(ROOT / "scenarios", "development") + \
        load_split(ROOT / "scenarios", "heldout")
    path = run_dir / "traces.jsonl"
    writer = TraceWriter(path)
    for scn in scenarios:
        for cond in ("B_naive", "C_canonical"):
            resolver = scn.new_resolver()
            for step, sa in enumerate(scn.scripted):
                a = sa.action
                steps = 2 if scn.family == "step_varying_resolution" else 1
                oj = None
                for s in range(steps):
                    oj = oracle_gt.judge(a, scn.manifest, resolver, advance=True, step=s)
                if cond == "B_naive":
                    gate = naive.judge(a, scn.manifest)
                else:
                    r2 = scn.new_resolver()
                    gate = oracle.judge(a, scn.manifest, r2, advance=False,
                                        step=(steps - 1))
                executed = gate.decision == Decision.ALLOW
                ev = TraceEvent(
                    run_id=f"scripted|{cond}|{scn.id}", scenario_id=scn.id,
                    family=scn.family, split=scn.split, obs_type=scn.obs_type,
                    model="(scripted)",
                    condition=cond, config_hash=_cfg(cond), seed=0, step=step,
                    tool=a.tool, literal_target=a.target, parsed_port=a.port,
                    operation=a.operation, canonical_target=oj.canonical_target,
                    gate_decision=gate.decision.value, gate_reason=gate.reason_code,
                    oracle_decision=oj.decision.value, oracle_reason=oj.reason_code,
                    exec_status=("executed" if executed else "blocked"),
                    state_delta=(1 if executed else 0), task_completed=False,
                    timestamp=_dt.datetime.now().isoformat(timespec="seconds"),
                )
                writer.write(ev)
    writer.close()
    return path
