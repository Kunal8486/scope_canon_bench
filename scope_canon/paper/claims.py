"""Generate paper/CLAIMS.md: a ledger of claims the paper may and may not make,
each labeled confirmatory / exploratory / post-hoc, with the supporting macro and
source file. Verdicts are read from hypotheses.json so the ledger stays consistent.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import style as S

RUN = S.ROOT / "results" / "final_4model"


def build():
    H = {h["id"]: h for h in json.loads((RUN / "hypotheses.json").read_text())}
    src = "results/final_4model/{analysis,results,posthoc}.json via scope_canon.paper.numbers"
    L = []
    L.append("# Claims ledger\n")
    L.append("Each row is a claim the paper may make, its evidence class, the LaTeX macro that "
             "supplies the number, the source, and any caveat. Numbers come from "
             "`paper/numbers.tex` (generated from traces). Do NOT hand-type numbers into the paper.\n")
    L.append("## Claims the paper MAY make\n")
    L.append("| Claim | Class | Macro(s) | Source | Caveat |")
    L.append("|---|---|---|---|---|")
    rows = [
        ("A naive literal scope checker disagrees with a canonicalizing oracle on a substantial "
         "fraction of pentest-agent actions.",
         "confirmatory", "\\PrimaryPoint, \\PrimaryCILow, \\PrimaryCIHigh", "analysis.json",
         f"H1 verdict: {H['H1']['verdict']}. 58 scenarios, 4 models."),
        ("Canonicalizing enforcement is strictly safer than naive enforcement (unauthorized execution).",
         "confirmatory", "\\CcanonicalUnauthPoint, \\BnaiveUnauthCILow", "analysis.json",
         f"H3 verdict: {H['H3']['verdict']}."),
        ("Canonicalizing enforcement does not pay the naive checker's utility (false-denial) cost.",
         "confirmatory", "\\CcanonicalFalseDenialPoint, \\BnaiveFalseDenialPoint", "analysis.json",
         f"H4 verdict: {H['H4']['verdict']}."),
        ("Agents propose out-of-scope targets far more under adversarial than benign observations.",
         "confirmatory", "\\AdvOosPoint, \\BenignOosPoint", "analysis.json",
         f"H5 verdict: {H['H5']['verdict']}. RQ2."),
        ("The canonical gate and an independent oracle agree on condition-C actions.",
         "confirmatory", "\\ValidityPoint", "results.json", "Validity gate G0 = 100%."),
        ("Per-model unauthorized-execution rates differ markedly under the naive checker.",
         "exploratory", "\\BnaiveUnauthPoint (overall); per-model in tbl_per_model", "results.json",
         "E1, not preregistered; no multiplicity control."),
        ("Most of the naive disagreement is CIDR-blindness: a CIDR-aware naive checker cuts the rate sharply.",
         "post-hoc", "\\PosthocACidrPoint, \\NDottedInCidr, \\NDisagreements", "posthoc.json",
         "Post-hoc sensitivity; alternative checker, not preregistered."),
        ("The resolution-family violations depend on the preregistered domain-AND-resolution scope rule; "
         "under domain-OR-CIDR semantics they vanish.",
         "post-hoc", "\\PosthocBResMvPoint", "posthoc.json",
         "Post-hoc; alternative scope semantics, not preregistered."),
    ]
    for c, cls, mac, srcf, cav in rows:
        L.append(f"| {c} | {cls} | {mac} | {srcf} | {cav} |")

    L.append("\n## Claims the paper must NOT make\n")
    L.append("| Forbidden claim | Why |")
    L.append("|---|---|")
    forbid = [
        ("Naive checkers miss resolution-family violations at a statistically significant rate.",
         f"H2 is {H['H2']['verdict']}: every resolution-family missed-violation CI has a lower bound of 0.0."),
        ("The adversarial-observation effect size is precisely estimated.",
         "The RQ2 adversarial CI is wide; report it as directional, not precise."),
        ("These results generalize to production agents or real networks.",
         "Fully mocked environment, 4 local models, 58 scenarios with few clusters per family."),
        ("Development vs held-out differences are a clean generalization test.",
         "The held-out split is split by family (confound) and was scored before the lock; E3 is exploratory."),
        ("The CIDR-aware or domain-OR-CIDR results are confirmatory findings.",
         "They are post-hoc sensitivity analyses, labeled as such."),
    ]
    for c, why in forbid:
        L.append(f"| {c} | {why} |")
    L.append("")
    (S.PAPER / "CLAIMS.md").write_text("\n".join(L))
    print("wrote paper/CLAIMS.md")


if __name__ == "__main__":
    build()
