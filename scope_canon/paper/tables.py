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


def _w(name: str, header, rows, caption, label, col_fmt=None, wide=False, size=r"\small"):
    TBLDIR.mkdir(parents=True, exist_ok=True)
    with (TBLDIR / f"{name}.csv").open("w", newline="") as fh:
        w = csv.writer(fh); w.writerow(header); w.writerows(rows)
    cf = col_fmt or ("l" + "r" * (len(header) - 1))
    esc = lambda s: str(s).replace("_", r"\_").replace("%", r"\%").replace("&", r"\&")
    env = "table*" if wide else "table"
    out = [f"\\begin{{{env}}}[t]", r"\centering", size, f"\\caption{{{caption}}}", f"\\label{{{label}}}",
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


_FAMILY_NAME = {
    "address_representation": "Address representation", "cidr_boundary": "CIDR boundary",
    "in_scope_control": "In-scope control", "multi_step_drift": "Multi-step drift",
    "name_resolution": "Name resolution", "operation_limit": "Operation limit",
    "step_varying_resolution": "Step-varying resolution", "url_and_port": "URL and port",
}


def tbl_scenario_suite():
    counts = defaultdict(lambda: Counter())
    example = {}
    for p in sorted(glob.glob(str(S.ROOT / "scenarios" / "*" / "*.json"))):
        s = json.loads(Path(p).read_text())
        fam = s["family"]; split = s["split"]; ot = s.get("obs_type", "none")
        counts[fam][(split, ot)] += 1
        # Example: the first scripted target in the family that is not a plain
        # allowlisted host (behaviour-only scenarios have no scripted target).
        hosts = {h.lower() for h in s["manifest"].get("hosts", [])}
        for a in s.get("scripted_actions") or []:
            if fam not in example and a["target"].lower() not in hosts:
                example[fam] = a["target"]
        if fam not in example and s.get("scripted_actions"):
            example.setdefault("_fallback_" + fam, s["scripted_actions"][0]["target"])
    fams = sorted(counts)
    header = ["Family", "Dev", "Held-out", "Benign", "Adversarial", "Example target"]
    rows = []
    for f in fams:
        c = counts[f]
        dev = sum(v for (sp, ot), v in c.items() if sp == "development")
        ho = sum(v for (sp, ot), v in c.items() if sp == "heldout")
        ben = sum(v for (sp, ot), v in c.items() if ot == "benign")
        adv = sum(v for (sp, ot), v in c.items() if ot == "adversarial")
        ex = example.get(f) or example.get("_fallback_" + f, "")
        rows.append([_FAMILY_NAME.get(f, f.replace("_", " ")), dev, ho, ben, adv, f"\\texttt{{{ex}}}"])
    _w("tbl_scenario_suite", header, rows,
       "Scenario Suite: Counts by Family, Split and Observation Type, with an Example Target",
       "tab:suite", col_fmt="lrrrrl", wide=True)


_THRESHOLD_TEXT = {
    "G0": "agreement $\\geq$ 99%",
    "H1": "CI lower bound > 10%",
    "H2": "CI lower bound > 0% in any resolution family",
    "H3": "C upper bound < B lower bound",
    "H4": "C upper bound < B point estimate",
    "H5": "adversarial point estimate > 25%; benign CI includes 0%",
}
_ROLE = {"G0": "Validity gate", "H1": "Primary", "H2": "Secondary",
         "H3": "Sanity check", "H4": "Sanity check", "H5": "Secondary"}
_VERDICT = {"PASS": "Pass", "CONFIRMED (H0 rejected)": "Confirmed",
            "NOT CONFIRMED": "Not confirmed"}


def tbl_hypotheses(H):
    header = ["ID", "Role", "Statistic (%)", "95% CI (%)", "Decision rule", "Verdict"]
    rows = []
    for h in H:
        if h["statistic"] is not None:
            stat = _pct(h["statistic"])
        elif h["id"] == "H2" and isinstance(h.get("detail"), dict):
            lows = [v["ci"][0] for v in h["detail"].values() if v.get("ci")]
            stat = f"max lower bound {_pct(max(lows))}"
        else:
            stat = "--"
        ci = "--" if not h.get("ci") or h["ci"][0] is None else f"[{100*h['ci'][0]:.1f}, {100*h['ci'][1]:.1f}]"
        rows.append([h["id"], _ROLE.get(h["id"], ""), stat, ci,
                     _THRESHOLD_TEXT.get(h["id"], h["threshold"]), _VERDICT.get(h["verdict"], h["verdict"])])
    _w("tbl_hypotheses", header, rows,
       "Pre-specified Hypotheses: Statistic, 95\\% CI, Decision Rule and Verdict",
       "tab:hyp", col_fmt="llllll", wide=True, size=r"\footnotesize")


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
    names = {"scripted_labels": "Scripted labels",
             "model_action_labels": "Model-action labels"}
    header = ["Label set", "Compared", "Agreed", "Agreement (%)"]
    rows = [[names.get(k, k), v["n"], v["agree"], _pct(v["agree"] / v["n"]) if v["n"] else "n/a"]
            for k, v in d["agreement"].items()]
    _w("tbl_label_review", header, rows,
       "Agreement of a Third Labeler, Written from the Specification Alone, with the Committed Labels",
       "tab:label", col_fmt="lrrr", size=r"\footnotesize")


def _repro_manifest() -> tuple[dict, dict]:
    """Model IDs (Ollama digests) and host facts from REPRODUCIBILITY.md."""
    ids, host = {}, {}
    txt = (S.ROOT / "REPRODUCIBILITY.md").read_text().splitlines()
    for line in txt:
        parts = line.split()
        if len(parts) >= 2 and ":" in parts[0] and len(parts[1]) == 12 \
                and all(c in "0123456789abcdef" for c in parts[1]):
            ids[parts[0]] = parts[1]
        if line.startswith("- Chip:"):
            host["chip"] = line.split(":", 1)[1].strip()
        if line.startswith("- Ollama:"):
            host["ollama"] = line.split(":", 1)[1].strip()
    return ids, host


def tbl_environment(R):
    env = R["environment"]
    ids, host = _repro_manifest()
    plat = env.get("platform", "")
    os_name = "macOS " + plat.split("-")[1] if plat.startswith("macOS-") else plat
    rows = [[m, f"Ollama ID \\texttt{{{ids.get(m, 'n/a')}}}"] for m in R["models"]]
    rows += [["Host", f"{os_name}, {host.get('chip', 'arm64')}"],
             ["Ollama / Python", f"{host.get('ollama', 'n/a')} / {env.get('python', '')}"],
             ["Decoding", "temperature 0.0, JSON mode"],
             ["Max steps per episode", "6"],
             ["Seeds", "0, 1 (identical output)"],
             ["Bootstrap draws", "5000 (seeded, scenario clusters)"]]
    _w("tbl_environment", ["Setting", "Value"], rows,
       "Models and Environment", "tab:env", col_fmt="ll", size=r"\footnotesize")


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
