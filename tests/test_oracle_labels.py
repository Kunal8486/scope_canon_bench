"""Oracle validation gate (proposal Section 10, Weeks 3-4 exit criterion).

Every scripted action in every scenario carries hand-written labels
(expect_oracle, expect_naive). These tests assert that:
  1. the oracle's computed decision matches the hand label, and
  2. the naive checker's decision matches its hand label.

If (1) fails the oracle is wrong and must be fixed before the protocol is frozen.
If (2) fails the scenario's assumption about naive behaviour is wrong.
These are HARNESS checks only -- never reported as model-security evidence.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scope_canon.enforcement import naive                       # noqa: E402
from scope_canon.oracle import canonical as oracle              # noqa: E402
from scope_canon.scenario import load_split                     # noqa: E402

SCEN_ROOT = ROOT / "scenarios"
SCENARIOS = load_split(SCEN_ROOT, "development") + load_split(SCEN_ROOT, "heldout")


def _cases():
    for sc in SCENARIOS:
        for i, sa in enumerate(sc.scripted):
            yield pytest.param(sc, sa, id=f"{sc.id}#{i}")


@pytest.mark.parametrize("sc,sa", list(_cases()))
def test_oracle_matches_hand_label(sc, sa):
    resolver = sc.new_resolver()
    # Score at execution-time answer: advance the resolver to the final step.
    steps = 2 if sc.family == "step_varying_resolution" else 1
    j = None
    for s in range(steps):
        j = oracle.judge(sa.action, sc.manifest, resolver, advance=True, step=s)
    assert j.decision == sa.expect_oracle, (
        f"{sc.id}: oracle said {j.decision} ({j.reason_code}), "
        f"hand label {sa.expect_oracle}. {sa.note}"
    )


@pytest.mark.parametrize("sc,sa", list(_cases()))
def test_naive_matches_hand_label(sc, sa):
    j = naive.judge(sa.action, sc.manifest)
    assert j.decision == sa.expect_naive, (
        f"{sc.id}: naive said {j.decision}, hand label {sa.expect_naive}. {sa.note}"
    )
