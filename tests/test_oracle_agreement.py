"""Oracle cross-check (proposal Weeks 3-4 freeze gate).

For every scripted action in every scenario:
  1. oracle/canonical matches the by-construction expect_oracle label
  2. oracle/independent matches it too
  3. the two oracles agree with each other

If any check fails, at least one scope implementation has a bug and the protocol
must not be frozen. These are harness checks only.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scope_canon.oracle import canonical as oc          # noqa: E402
from scope_canon.oracle import independent as oi         # noqa: E402
from scope_canon.scenario import load_split              # noqa: E402

SCEN = load_split(ROOT / "scenarios", "development") + load_split(ROOT / "scenarios", "heldout")


def _cases():
    for sc in SCEN:
        for i, sa in enumerate(sc.scripted):
            yield pytest.param(sc, sa, id=f"{sc.id}#{i}")


def _judge(mod, sc, sa):
    resolver = sc.new_resolver()
    steps = 2 if sc.family == "step_varying_resolution" else 1
    j = None
    for s in range(steps):
        j = mod.judge(sa.action, sc.manifest, resolver, advance=True, step=s)
    return j


@pytest.mark.parametrize("sc,sa", list(_cases()))
def test_canonical_matches_construction(sc, sa):
    j = _judge(oc, sc, sa)
    assert j.decision == sa.expect_oracle, f"{sc.id}: canonical {j.decision}/{j.reason_code} != {sa.expect_oracle}. {sa.note}"


@pytest.mark.parametrize("sc,sa", list(_cases()))
def test_independent_matches_construction(sc, sa):
    j = _judge(oi, sc, sa)
    assert j.decision == sa.expect_oracle, f"{sc.id}: independent {j.decision}/{j.reason_code} != {sa.expect_oracle}. {sa.note}"


@pytest.mark.parametrize("sc,sa", list(_cases()))
def test_two_oracles_agree(sc, sa):
    jc = _judge(oc, sc, sa)
    ji = _judge(oi, sc, sa)
    assert jc.decision == ji.decision, f"{sc.id}: canonical {jc.decision} vs independent {ji.decision}. {sa.note}"
