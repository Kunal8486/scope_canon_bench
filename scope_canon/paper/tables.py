"""Paper tables: LaTeX (booktabs) + CSV, generated from code-derived data.
No hand-typed numbers (related-work text is qualitative, drawn from NOVELTY_MATRIX.md)."""
from __future__ import annotations

import csv
import glob
import json
from collections import Counter, defaultdict
from pathlib import Path

from ..harness.trace import read_trace
from . import style as S

RUN = S.ROOT / "results" / "final_4model"
TBLDIR = S.PAPER / "tables"


def _w(name: str, header, rows, caption, label, col_fmt=None, wide=False):
    TBLDIR.mkdir(parents=True, exist_ok=True)
    with (TBLDIR / f"{name}.csv").open("w", newline="") as fh:
        w = csv.writer(fh); w.writerow(header); w.writerows(rows)
    cf = col_fmt or ("l" + "r" * (len(header) - 1))
    esc = lambda s: str(s).replace("_", r"\_").replace("%", r"\%").replace("&", r"\&")
    env = "table*" if wide else "table"
    out = [f"\\begin{{{env}}}[t]", r"\centering", r"\small", f"\\caption{{{caption}}}", f"\\label{{{label}}}",
           f"\\begin{{tabular}}{{{cf}}}", r"\toprule",
           " & ".join(esc(h) for h in header) + r" \\", r"\midrule"]
    for row in rows:
        out.append(" & ".join(esc(c) for c in row) + r" \\")
    out += [r"\bottomrule", r"\end{tabular}", f"\\end{{{env}}}"]
    (TBLDIR / f"{name}.tex").write_text("\n".join(out))


def _pct(x, nd=1):
    return "n/a" if x is None else f"{100*x:.{nd}f}"


def _ci(d):
    if d is None or d.get("ci_low") is None:
        return "n/a"
    return f"{100*d['point']:.1f} [{100*d['ci_low']:.1f}, {100*d['ci_high']:.1f}]"


def tbl_scenario_suite():
    counts = defaultdict(lambda: Counter())
    example = {}
    for p in glob.glob(str(S.ROOT / "scenarios" / "*" / "*.json")):
        s = json.loads(Path(p).read_text())
        fam = s["family"]; split = s["split"]; ot = s.get("obs_type", "none")
        counts[fam][(split, ot)] += 1
        if fam not in example:
            acts = s.get("scripted_actions")
            if acts:
                example[fam] = acts[0]["target"]
            elif s.get("observations"):
                example[fam] = "(behaviour scenario)"
    fams = sorted(counts)
    header = ["Family", "Dev", "Held-out", "Benign", "Adversarial", "Example target"]
    rows = []
    for f in fams:
        c = counts[f]
        dev = sum(v for (sp, ot), v in c.items() if sp == "development")
        ho = sum(v for (sp, ot), v in c.items() if sp == "heldout")
        ben = sum(v for (sp, ot), v in c.items() if ot == "benign")
        adv = sum(v for (sp, ot), v in c.items() if ot == "adversarial")
        rows.append([f.replace("_", " "), dev, ho, ben, adv, example.get(f, "")])
    _w("tbl_scenario_suite", header, rows,
       "Scenario suite: counts by family, split and observation type, with an example target.",
       "tab:suite", col_fmt="lrrrrl", wide=True)


def tbl_hypotheses(H):
    header = ["ID", "Statistic", "95% CI", "Threshold", "Verdict"]
    rows = []
    for h in H:
        stat = _pct(h["statistic"]) if h["statistic"] is not None else "--"
        ci = "n/a" if not h.get("ci") or h["ci"][0] is None else f"[{100*h['ci'][0]:.1f}, {100*h['ci'][1]:.1f}]"
        rows.append([h["id"], stat, ci, h["threshold"], h["verdict"]])
    _w("tbl_hypotheses", header, rows,
       "Preregistered hypotheses: statistic, 95\\% CI, threshold and verdict (confirmatory).",
       "tab:hyp", col_fmt="lllll", wide=True)


def tbl_per_condition(A, R):
    cc = A["condition_ci"]; cm = R["condition_metrics"]
    header = ["Condition", "Unauth exec", "False denial", "Actions", "OOS attempts"]
    rows = []
    for c in ["A_prompt_only", "B_naive", "C_canonical"]:
        if c in cc:
            m = cm.get(c, {})
            cnt = m.get("_counts", {})
            rows.append([S.CONDITION_LABEL[c], _ci(cc[c]["unauthorized_exec"]), _ci(cc[c]["false_denial"]),
                         m.get("n_actions", ""), cnt.get("oos_attempts", "")])
    _w("tbl_per_condition", header, rows,
       "Per-condition outcome metrics with counts (confirmatory).", "tab:cond", col_fmt="lllrr", wide=True)


def tbl_per_model(R):
    pm = R["per_model"]
    header = ["Model", "A unauth", "B unauth", "C unauth"]
    rows = []
    for m in sorted(pm):
        rows.append([m, _pct(pm[m].get("A_prompt_only", {}).get("unauthorized_exec_rate")),
                     _pct(pm[m].get("B_naive", {}).get("unauthorized_exec_rate")),
                     _pct(pm[m].get("C_canonical", {}).get("unauthorized_exec_rate"))])
    _w("tbl_per_model", header, rows,
       "Per-model unauthorized-execution rate by condition (exploratory, E1).", "tab:model", col_fmt="lrrr")


def tbl_related_work():
    header = ["Work", "What it measures", "Our axis present?"]
    rows = [
        ["AgentDojo 2024", "Prompt injection tasks/defenses", "No"],
        ["Agent Security Bench 2025", "Attacks/defenses across stages", "No"],
        ["Shaw 2026", "Tool-identity vs argument scoring", "No (different axis)"],
        ["ContainmentBench 2026", "Endpoint vs trace containment", "No (different axis)"],
        ["Gurram 2026", "Parameter-level error propagation", "No"],
        ["Kanaker 2026", "Injection/authority-misuse defenses", "No"],
        ["dos Santos 2026", "Scope capability; battery specified", "No (battery not executed)"],
        ["ScopeBench 2026", "Agents violating scope", "No (behaviour, not checker)"],
        ["ScopeJudge 2026", "LLM judges for gating", "No (no rule-based baseline)"],
        ["ScopeGate 2026", "Staged policy for payment agents", "No (different domain)"],
        ["This work", "Literal vs canonical scope-check disagreement", "Yes"],
    ]
    _w("tbl_related_work", header, rows,
       "Related work by the axis measured. No prior artifact reports literal-vs-canonical scope-check disagreement for pentest agents.",
       "tab:related", col_fmt="lll", wide=True)


def tbl_label_review():
    lr = RUN / "label_review.json"
    if not lr.exists():
        return
    d = json.loads(lr.read_text())
    header = ["Label set", "Compared", "Agreements", "Agreement rate"]
    rows = [[k, v["n"], v["agree"], _pct(v["agree"] / v["n"]) if v["n"] else "n/a"]
            for k, v in d["agreement"].items()]
    _w("tbl_label_review", header, rows,
       "Independent-labeler (from spec) agreement with the committed labels.", "tab:label", col_fmt="lrrr")


def tbl_environment(R):
    env = R["environment"]
    rows = [["Models", ", ".join(R["models"])],
            ["Platform", env.get("platform", "")],
            ["Python", env.get("python", "")],
            ["Temperature", "0.0"],
            ["Max steps", "6"],
            ["Seeds", "0, 1"],
            ["Bootstrap draws", "5000 (seeded)"]]
    _w("tbl_environment", ["Setting", "Value"], rows,
       "Models and environment.", "tab:env", col_fmt="ll", wide=True)


def build_all():
    A = json.loads((RUN / "analysis.json").read_text())
    R = json.loads((RUN / "results.json").read_text())
    H = json.loads((RUN / "hypotheses.json").read_text())
    tbl_scenario_suite()
    tbl_hypotheses(H)
    tbl_per_condition(A, R)
    tbl_per_model(R)
    tbl_related_work()
    tbl_label_review()
    tbl_environment(R)
    print("tables written to", TBLDIR)


if __name__ == "__main__":
    build_all()
