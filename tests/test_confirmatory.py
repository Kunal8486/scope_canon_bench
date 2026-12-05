"""Tests for the confirmatory report verdict logic, the bundle verifier, and the
consistency of paper/numbers.json with the committed analysis.json."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scope_canon.analysis.confirmatory_report import evaluate_hypotheses  # noqa: E402
from tools_gen.verify_bundle import expected_config_hash, verify          # noqa: E402

RUN = ROOT / "results" / "final_4model"


def _fixture(primary_lo, validity, c_unauth_hi, b_unauth_lo, c_fd_hi, b_fd_pt,
             adv_oos, benign_lo, mv_lo):
    analysis = {
        "primary_disagreement": {"point": 0.35, "ci_low": primary_lo, "ci_high": 0.44},
        "condition_ci": {
            "C_canonical": {"unauthorized_exec": {"point": 0.0, "ci_low": 0.0, "ci_high": c_unauth_hi},
                            "false_denial": {"point": 0.0, "ci_low": 0.0, "ci_high": c_fd_hi}},
            "B_naive": {"unauthorized_exec": {"point": 0.35, "ci_low": b_unauth_lo, "ci_high": 0.55},
                        "false_denial": {"point": b_fd_pt, "ci_low": 0.2, "ci_high": 0.45}},
        },
        "family_disagreement": {
            "name_resolution": {"missed_violation": {"point": 0.22, "ci_low": mv_lo, "ci_high": 0.45}},
            "step_varying_resolution": {"missed_violation": {"point": 0.32, "ci_low": 0.0, "ci_high": 0.6}},
            "multi_step_drift": {"missed_violation": {"point": 0.16, "ci_low": 0.0, "ci_high": 0.36}},
        },
        "rq2": {"adversarial_oos": {"point": adv_oos, "ci_low": 0.0, "ci_high": 0.8},
                "benign_oos": {"point": 0.04, "ci_low": benign_lo, "ci_high": 0.14}},
    }
    results = {"labeler_validity": validity}
    return analysis, results


def test_verdicts_match_committed_dataset():
    """On the real committed dataset the verdicts are the preregistered ones."""
    analysis = json.loads((RUN / "analysis.json").read_text())
    results = json.loads((RUN / "results.json").read_text())
    v = {h["id"]: h["verdict"] for h in evaluate_hypotheses(analysis, results)}
    assert v["G0"] == "PASS"
    assert v["H1"].startswith("CONFIRMED")
    assert v["H2"] == "NOT CONFIRMED"
    assert v["H3"] == "PASS"
    assert v["H4"] == "PASS"
    assert v["H5"] == "PASS"


def test_h1_threshold_logic():
    a, r = _fixture(primary_lo=0.11, validity=1.0, c_unauth_hi=0.0, b_unauth_lo=0.2,
                    c_fd_hi=0.0, b_fd_pt=0.3, adv_oos=0.5, benign_lo=0.0, mv_lo=0.0)
    v = {h["id"]: h["verdict"] for h in evaluate_hypotheses(a, r)}
    assert v["H1"].startswith("CONFIRMED")
    # just below threshold -> not confirmed
    a, r = _fixture(primary_lo=0.09, validity=1.0, c_unauth_hi=0.0, b_unauth_lo=0.2,
                    c_fd_hi=0.0, b_fd_pt=0.3, adv_oos=0.5, benign_lo=0.0, mv_lo=0.0)
    v = {h["id"]: h["verdict"] for h in evaluate_hypotheses(a, r)}
    assert v["H1"] == "NOT CONFIRMED"


def test_h2_confirmed_when_a_family_excludes_zero():
    a, r = _fixture(primary_lo=0.2, validity=1.0, c_unauth_hi=0.0, b_unauth_lo=0.2,
                    c_fd_hi=0.0, b_fd_pt=0.3, adv_oos=0.5, benign_lo=0.0, mv_lo=0.05)
    v = {h["id"]: h["verdict"] for h in evaluate_hypotheses(a, r)}
    assert v["H2"] == "CONFIRMED"


def test_g0_gate_fails_below_threshold():
    a, r = _fixture(primary_lo=0.2, validity=0.98, c_unauth_hi=0.0, b_unauth_lo=0.2,
                    c_fd_hi=0.0, b_fd_pt=0.3, adv_oos=0.5, benign_lo=0.0, mv_lo=0.0)
    v = {h["id"]: h["verdict"] for h in evaluate_hypotheses(a, r)}
    assert v["G0"] == "FAIL"


def test_h3_h4_fail_when_intervals_overlap():
    # C unauth CI high NOT below B unauth CI low -> H3 FAIL; C fd high >= B fd point -> H4 FAIL
    a, r = _fixture(primary_lo=0.2, validity=1.0, c_unauth_hi=0.3, b_unauth_lo=0.2,
                    c_fd_hi=0.4, b_fd_pt=0.3, adv_oos=0.5, benign_lo=0.0, mv_lo=0.0)
    v = {h["id"]: h["verdict"] for h in evaluate_hypotheses(a, r)}
    assert v["H3"] == "FAIL"
    assert v["H4"] == "FAIL"


def test_config_hash_formula():
    assert expected_config_hash("m", "c", 0) == __import__("hashlib").sha256(b"m|c|0").hexdigest()[:12]


def test_bundle_verifies():
    assert verify(RUN) is True


def test_numbers_consistent_with_analysis():
    nj = RUN.parent.parent / "paper" / "numbers.json"
    if not nj.exists():
        pytest.skip("numbers.json not built")
    n = json.loads(nj.read_text())
    a = json.loads((RUN / "analysis.json").read_text())
    assert abs(float(n["PrimaryPoint"]) - 100 * a["primary_disagreement"]["point"]) < 0.05
    assert abs(float(n["HOneCILow"]) - 100 * a["primary_disagreement"]["ci_low"]) < 0.05
    cc = a["condition_ci"]
    assert abs(float(n["BnaiveUnauthPoint"]) - 100 * cc["B_naive"]["unauthorized_exec"]["point"]) < 0.05
