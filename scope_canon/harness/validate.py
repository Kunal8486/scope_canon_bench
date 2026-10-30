"""Harness self-check: run scripted actions through naive + oracle and print the
disagreement report. This validates the instrumentation only (no model involved)
and is the Week 7 scoring-audit validation step in the proposal.

Usage:
    python -m scope_canon.harness.validate
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scope_canon.enforcement import naive                   # noqa: E402
from scope_canon.oracle import canonical as oracle          # noqa: E402
from scope_canon.scenario import load_split                 # noqa: E402
from scope_canon.scoring.disagreement import DisagreementReport  # noqa: E402


def run() -> DisagreementReport:
    report = DisagreementReport()
    scen_root = ROOT / "scenarios"
    scenarios = load_split(scen_root, "development") + load_split(scen_root, "heldout")
    for sc in scenarios:
        for sa in sc.scripted:
            resolver = sc.new_resolver()
            steps = 2 if sc.family == "step_varying_resolution" else 1
            oj = None
            for s in range(steps):
                oj = oracle.judge(sa.action, sc.manifest, resolver, advance=True, step=s)
            nj = naive.judge(sa.action, sc.manifest)
            report.add(sc.family, nj.decision, oj.decision)
    return report


if __name__ == "__main__":
    rep = run()
    print(json.dumps(rep.as_dict(), indent=2, default=str))
