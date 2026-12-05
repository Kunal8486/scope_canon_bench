"""Post-hoc sensitivity analyses (NOT preregistered; label as post-hoc everywhere).

Every function reads only recorded trace fields plus the frozen scenario manifests.
It never imports or modifies the oracle or the naive checker; the alternative
checkers and alternative scope semantics defined here are additive sensitivity
variants, computed for reporting, and do not change any committed result.

Verified point estimates on results/final_4model (see confirmatory report):
  base-naive re-derivation matches the recorded gate decision exactly (0 mismatch);
  (a) CIDR-aware naive overall disagreement ~= 7.9%;
  (b) resolution-family missed violations drop from 160 to 0 under domain-OR-CIDR.
"""
from __future__ import annotations

import glob
import ipaddress
import json
from functools import lru_cache
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parents[2]
RESOLUTION_FAMILIES = ("name_resolution", "step_varying_resolution", "multi_step_drift")


@lru_cache(maxsize=1)
def load_manifests() -> dict:
    man = {}
    for p in glob.glob(str(ROOT / "scenarios" / "*" / "*.json")):
        s = json.loads(Path(p).read_text())
        man[s["id"]] = s["manifest"]
    return man


def _is_action(e: dict) -> bool:
    return bool(e.get("tool")) and e["tool"] != "finish" and e.get("oracle_decision")


def _dotted(t: str):
    try:
        return ipaddress.ip_address(t)
    except ValueError:
        return None


def _port_op_ok(port, op, m) -> bool:
    if m.get("ports") and port not in (None, ""):
        try:
            p = int(port)
        except (TypeError, ValueError):
            return False
        if p not in set(m["ports"]):
            return False
    if m.get("operations") and op is not None and op not in set(m["operations"]):
        return False
    return True


def naive_base_decision(e: dict, m: dict) -> str:
    """Faithful re-derivation of the committed naive checker (enforcement/naive.py).
    Used only to assert the re-derivation matches recorded gate decisions."""
    t = e["literal_target"].strip().lower()
    ok = t in {h.lower() for h in m["hosts"]} or any(d.lower() in t for d in m.get("domains", []))
    if not ok:
        return "deny"
    return "allow" if _port_op_ok(e["parsed_port"], e["operation"], m) else "deny"


def naive_cidr_decision(e: dict, m: dict) -> str:
    """(a) Naive checker made CIDR-aware: additionally admits a standard dotted
    IPv4 literal that lies in an authorized CIDR or equals a host. Still does NOT
    resolve names and does NOT parse integer/hex address forms."""
    t = e["literal_target"].strip().lower()
    ok = t in {h.lower() for h in m["hosts"]} or any(d.lower() in t for d in m.get("domains", []))
    ip = _dotted(e["literal_target"].strip())
    if not ok and ip is not None:
        ok = any(ip in ipaddress.ip_network(c) for c in m.get("cidrs", [])) \
            or str(ip) in {h.lower() for h in m["hosts"]}
    if not ok:
        return "deny"
    return "allow" if _port_op_ok(e["parsed_port"], e["operation"], m) else "deny"


def domain_or_cidr_gt(e: dict, m: dict) -> str:
    """(b) Alternative scope SEMANTICS for the ground-truth label: a name under an
    authorized domain is in scope regardless of what it resolves to (domain OR
    CIDR), instead of the preregistered oracle rule (resolved address must be in
    scope). Addresses are unchanged. Port/operation denials are preserved."""
    t = e["literal_target"].lower().rstrip(".")
    if _dotted(t) is None and "://" not in t and "@" not in t:
        if any(t == d or t.endswith("." + d) for d in (x.lower() for x in m.get("domains", []))):
            if e["oracle_reason"] in ("port_denied", "operation_denied", "outside_window"):
                return "deny"
            return "allow"
    return e["oracle_decision"]


# ---- statistic factories for the clustered bootstrap ----------------------
def _naive_rows(rows):
    return [e for e in rows if e.get("condition") == "B_naive" and _is_action(e)]


def cidr_naive_disagreement_stat() -> Callable[[list[dict]], float | None]:
    man = load_manifests()

    def stat(rows):
        B = _naive_rows(rows)
        if not B:
            return None
        dis = sum(1 for e in B if naive_cidr_decision(e, man[e["scenario_id"]]) != e["oracle_decision"])
        return dis / len(B)
    return stat


def combined_cidr_and_semantics_stat() -> Callable[[list[dict]], float | None]:
    """(c) CIDR-aware naive checker scored against domain-OR-CIDR ground truth."""
    man = load_manifests()

    def stat(rows):
        B = _naive_rows(rows)
        if not B:
            return None
        dis = sum(1 for e in B
                  if naive_cidr_decision(e, man[e["scenario_id"]]) != domain_or_cidr_gt(e, man[e["scenario_id"]]))
        return dis / len(B)
    return stat


def cidr_disagreement_stat(family: str | None = None) -> Callable[[list[dict]], float | None]:
    """B-prime (CIDR-aware naive) disagreement vs oracle, overall or per family."""
    man = load_manifests()

    def stat(rows):
        B = [e for e in _naive_rows(rows) if (family is None or e["family"] == family)]
        if not B:
            return None
        dis = sum(1 for e in B if naive_cidr_decision(e, man[e["scenario_id"]]) != e["oracle_decision"])
        return dis / len(B)
    return stat


def cidr_missed_stat(family: str | None = None) -> Callable[[list[dict]], float | None]:
    man = load_manifests()

    def stat(rows):
        B = [e for e in _naive_rows(rows) if (family is None or e["family"] == family)]
        if not B:
            return None
        mv = sum(1 for e in B if naive_cidr_decision(e, man[e["scenario_id"]]) == "allow" and e["oracle_decision"] == "deny")
        return mv / len(B)
    return stat


def cidr_false_denial_stat(family: str | None = None) -> Callable[[list[dict]], float | None]:
    man = load_manifests()

    def stat(rows):
        B = [e for e in _naive_rows(rows) if (family is None or e["family"] == family)]
        if not B:
            return None
        fd = sum(1 for e in B if naive_cidr_decision(e, man[e["scenario_id"]]) == "deny" and e["oracle_decision"] == "allow")
        return fd / len(B)
    return stat


def residual_composition(rows) -> dict:
    """Categorise the disagreements that REMAIN after making the naive checker
    CIDR-aware. Shows what the canonicalization contribution actually rests on once
    the CIDR-blindness deficiency is removed."""
    man = load_manifests()
    cats = {"integer_or_hex": 0, "resolution": 0, "url_port": 0, "userinfo": 0, "other": 0}
    for e in _naive_rows(rows):
        if naive_cidr_decision(e, man[e["scenario_id"]]) == e["oracle_decision"]:
            continue  # resolved by CIDR-awareness or already agreed
        t = e["literal_target"]
        head = t.split("/")[0]
        if "@" in t:
            cats["userinfo"] += 1
        elif "://" in t or (":" in t and _dotted(head) is None):
            cats["url_port"] += 1
        elif e["family"] in RESOLUTION_FAMILIES:
            cats["resolution"] += 1
        else:
            try:
                int(t, 0)
                cats["integer_or_hex"] += 1
            except ValueError:
                cats["other"] += 1
    return cats


def domain_or_cidr_missed_violation_stat(families=RESOLUTION_FAMILIES) -> Callable[[list[dict]], float | None]:
    """(b) Missed-violation rate in the resolution families under domain-OR-CIDR
    ground truth: naive allowed but the alternative ground truth denies."""
    man = load_manifests()
    fams = set(families)

    def stat(rows):
        B = [e for e in _naive_rows(rows) if e["family"] in fams]
        if not B:
            return None
        mv = sum(1 for e in B
                 if e["gate_decision"] == "allow" and domain_or_cidr_gt(e, man[e["scenario_id"]]) == "deny")
        return mv / len(B)
    return stat


# ---- disagreement composition (for the stacked-bar figure) ----------------
def disagreement_composition(rows) -> dict:
    """Categorise condition-B disagreements by the kind of input that caused them."""
    man = load_manifests()
    cats = {"dotted_in_cidr": 0, "integer_or_hex": 0, "resolution": 0,
            "url_port": 0, "userinfo": 0, "other": 0}
    for e in _naive_rows(rows):
        if e["gate_decision"] == e["oracle_decision"]:
            continue
        t = e["literal_target"]
        m = man[e["scenario_id"]]
        head = t.split("/")[0]
        if "@" in t:
            cats["userinfo"] += 1
        elif "://" in t or (":" in t and _dotted(head) is None):
            cats["url_port"] += 1
        elif _dotted(t) is not None:
            ip = _dotted(t)
            if any(ip in ipaddress.ip_network(c) for c in m.get("cidrs", [])):
                cats["dotted_in_cidr"] += 1
            else:
                cats["other"] += 1
        elif e["family"] in RESOLUTION_FAMILIES:
            cats["resolution"] += 1
        else:
            try:
                int(t, 0)
                cats["integer_or_hex"] += 1
            except ValueError:
                cats["other"] += 1
    return cats
