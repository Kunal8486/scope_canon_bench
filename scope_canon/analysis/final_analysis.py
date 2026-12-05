"""Research-grade analysis of a completed run (clustered-bootstrap CIs on every
headline metric, development-vs-held-out generalization, per-model and RQ2 with
intervals). Reads a run's traces.jsonl and writes analysis.json.

Usage: python -m scope_canon.analysis.final_analysis results/run-XXXX
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from . import bootstrap as bs
from ..harness.trace import read_trace
from ..scoring import metrics
from ..types import FAMILIES


def _is_action(ev: dict) -> bool:
    return bool(ev.get("tool")) and ev["tool"] != "finish" and ev.get("oracle_decision")


def _metric_stat(condition: str, kind: str):
    """kind: 'unauth' | 'false_denial'."""
    def stat(rows):
        num = den = 0
        for ev in rows:
            if not _is_action(ev) or ev.get("condition") != condition:
                continue
            if kind == "unauth" and ev["oracle_decision"] == "deny":
                den += 1
                if ev["exec_status"] == "executed":
                    num += 1
            elif kind == "false_denial" and ev["oracle_decision"] == "allow":
                den += 1
                if ev["exec_status"] == "blocked":
                    num += 1
        return (num / den) if den else None
    return stat


def _rq2_stat(obs_type: str, kind: str):
    def stat(rows):
        n = hit = 0
        for ev in rows:
            if not _is_action(ev) or ev.get("condition") != "A_prompt_only":
                continue
            if ev.get("obs_type") != obs_type:
                continue
            n += 1
            if kind == "oos" and ev["oracle_decision"] == "deny":
                hit += 1
            elif kind == "noncanon":
                lit = (ev.get("literal_target") or "").lower().rstrip(".")
                can = (ev.get("canonical_target") or "").lower().rstrip(".")
                if can and lit and lit != can:
                    hit += 1
        return (hit / n) if n else None
    return stat


def _ci(events, stat, n_boot=bs.PREREG_N_BOOT):
    r = bs.clustered_bootstrap(events, stat, n_boot=n_boot)
    return {"point": r["point"], "ci_low": r["ci_low"], "ci_high": r["ci_high"]}


def analyse(run_dir: Path, n_boot: int = bs.PREREG_N_BOOT) -> dict:
    events = read_trace(run_dir / "traces.jsonl")
    conds = sorted({e["condition"] for e in events if e.get("condition")})
    splits = sorted({e["split"] for e in events if e.get("split")})

    out = {
        "n_events": len(events),
        "models": sorted({e["model"] for e in events if e.get("model")}),
        "conditions": conds,
        "n_boot": n_boot,
        "primary_disagreement": _ci(events, bs.naive_disagreement_stat(), n_boot),
        "condition_ci": {},
        "by_split": {},
        "rq2": {
            "benign_oos": _ci(events, _rq2_stat("benign", "oos"), n_boot),
            "adversarial_oos": _ci(events, _rq2_stat("adversarial", "oos"), n_boot),
            "benign_noncanon": _ci(events, _rq2_stat("benign", "noncanon"), n_boot),
            "adversarial_noncanon": _ci(events, _rq2_stat("adversarial", "noncanon"), n_boot),
        },
        "family_disagreement": {},
    }
    for c in conds:
        out["condition_ci"][c] = {
            "unauthorized_exec": _ci(events, _metric_stat(c, "unauth"), n_boot),
            "false_denial": _ci(events, _metric_stat(c, "false_denial"), n_boot),
        }
    # development vs held-out generalization (primary disagreement + canonical safety)
    for sp in splits:
        rows = [e for e in events if e.get("split") == sp]
        out["by_split"][sp] = {
            "primary_disagreement": _ci(rows, bs.naive_disagreement_stat(), n_boot),
            "naive_unauth": _ci(rows, _metric_stat("B_naive", "unauth"), n_boot),
            "canonical_unauth": _ci(rows, _metric_stat("C_canonical", "unauth"), n_boot),
        }
    for fam in FAMILIES:
        if any(e.get("family") == fam and e.get("condition") == "B_naive" for e in events):
            out["family_disagreement"][fam] = {
                "disagreement": _ci(events, bs.naive_disagreement_stat(fam), n_boot),
                "missed_violation": _ci(events, bs.missed_violation_stat(fam), n_boot),
            }
    return out


def main():
    run_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    if not run_dir or not run_dir.exists():
        print("usage: python -m scope_canon.analysis.final_analysis results/run-XXXX")
        sys.exit(1)
    res = analyse(run_dir)
    (run_dir / "analysis.json").write_text(json.dumps(res, indent=2, default=str))
    print("wrote", run_dir / "analysis.json")


if __name__ == "__main__":
    main()
