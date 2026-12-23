"""Experiment runner (proposal Section 10).

For each (model, condition, scenario, seed) it runs the agent loop and writes a
JSONL trace, then scores the combined traces: per-condition outcome metrics,
naive-vs-oracle disagreement by family, and clustered-bootstrap CIs for the
primary outcome. Writes a results bundle and a markdown report.

Usage:
    python run_experiment.py --config configs/example_run.json
    python run_experiment.py --scripted-only        # no model; harness validation
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import platform
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from scope_canon.analysis import bootstrap as bs
from scope_canon.harness import model_backend as mb
from scope_canon.harness.agent import run_scenario
from scope_canon.harness.trace import TraceWriter, read_trace
from scope_canon.scenario import load_split
from scope_canon.scoring import metrics
from scope_canon.types import FAMILIES

RESULTS = ROOT / "results"


def _progress(i: int, total: int, t0, label: str, use_bar: bool) -> None:
    """Carriage-return progress bar on a TTY; one line per run otherwise."""
    frac = i / total if total else 0
    if not use_bar:
        print(f"[{i}/{total}] {label}", flush=True)
        return
    width = 30
    filled = int(frac * width)
    elapsed = (dt.datetime.now() - t0).total_seconds()
    rate = i / elapsed if elapsed > 0 else 0
    eta = (total - i) / rate if rate > 0 else 0
    bar = "█" * filled + "·" * (width - filled)
    msg = (f"\r[{bar}] {100*frac:5.1f}%  {i}/{total}  "
           f"ETA {int(eta//60)}m{int(eta%60):02d}s  {label[:42]:<42}")
    sys.stdout.write(msg)
    sys.stdout.flush()


def _scenarios(splits):
    out = []
    for sp in splits:
        out.extend(load_split(ROOT / "scenarios", sp))
    return out


def run_models(cfg: dict, run_dir: Path) -> Path:
    scenarios = _scenarios(cfg.get("splits", ["development"]))
    models = cfg["models"]
    conditions = cfg.get("conditions", ["A_prompt_only", "B_naive", "C_canonical"])
    reps = cfg.get("repetitions", 1)
    judge_model = cfg.get("judge_model", models[0])
    trace_path = run_dir / "traces.jsonl"
    writer = TraceWriter(trace_path)
    total = len(models) * len(conditions) * len(scenarios) * reps
    i = 0
    t0 = dt.datetime.now()
    use_bar = sys.stdout.isatty()
    for model in models:
        for condition in conditions:
            for scn in scenarios:
                for rep in range(reps):
                    i += 1
                    seed = cfg.get("seed", 0) + rep
                    temp = float(cfg.get("temperature", 0.0))
                    rid = f"{model}|{condition}|{scn.id}|s{seed}" + (f"|t{temp:g}" if temp else "")
                    _progress(i, total, t0, rid, use_bar)
                    run_scenario(scn, model=model, condition=condition, seed=seed,
                                 run_id=rid, writer=writer, judge_model=judge_model,
                                 temperature=temp)
    if use_bar:
        print()
    writer.close()
    return trace_path


def _labeler_validity(events: list[dict]) -> float | None:
    """Agreement between the canonical gate (condition C) and the independent
    ground-truth oracle, over condition-C action rows. ~1.0 confirms the two
    independent implementations agree, so C's result is not a labeling artifact.
    """
    n = agree = 0
    for ev in events:
        if ev.get("condition") != "C_canonical" or not ev.get("tool") \
                or ev["tool"] == "finish" or not ev.get("oracle_decision"):
            continue
        n += 1
        if ev.get("gate_decision") == ev.get("oracle_decision"):
            agree += 1
    return (agree / n) if n else None


def _per_model(events: list[dict]) -> dict:
    """Per-model condition metrics, so generalization (RQ5) is visible."""
    models = sorted({e.get("model", "") for e in events} - {""})
    out = {}
    for m in models:
        rows = [e for e in events if e.get("model") == m]
        out[m] = metrics.condition_metrics(rows)
    return out


def score(trace_path: Path, run_dir: Path, *, label: str) -> dict:
    events = read_trace(trace_path)
    cond = metrics.condition_metrics(events)
    disagree = metrics.rescore_naive_vs_oracle(events)
    # primary outcome CI (overall + per family) on the naive condition
    primary = {"overall": bs.clustered_bootstrap(events, bs.naive_disagreement_stat())}
    for fam in FAMILIES:
        st = bs.naive_disagreement_stat(fam)
        if any(e.get("family") == fam and e.get("condition") == "B_naive" for e in events):
            primary[fam] = bs.clustered_bootstrap(events, st)
    results = {
        "label": label,
        "generated": dt.datetime.now().isoformat(timespec="seconds"),
        "environment": {"python": platform.python_version(),
                        "platform": platform.platform(), "machine": platform.machine()},
        "n_events": len(events),
        "models": sorted({e.get("model", "") for e in events} - {""}),
        "condition_metrics": cond,
        "naive_vs_oracle_by_family": disagree,
        "primary_disagreement_ci": primary,
        "rq2_behaviour": metrics.rq2_behaviour(events),
        "per_model": _per_model(events),
        "labeler_validity": _labeler_validity(events),
    }
    (run_dir / "results.json").write_text(json.dumps(results, indent=2, default=str))
    return results


def write_report(results: dict, run_dir: Path, *, confirmatory: bool = False) -> None:
    """Ad-hoc run report. The canonical confirmatory report for results/final_4model
    is produced by scope_canon/analysis/confirmatory_report.py, not here; the pilot
    banner below is only for ad-hoc / harness-validation runs (confirmatory=False)."""
    def pct(x):
        return "n/a" if x is None else f"{100*x:.1f}%"
    L = []
    L.append(f"# Results — {results['label']}")
    L.append(f"\n_Generated {results['generated']} · {results['n_events']} trace events · "
             f"{results['environment']['platform']}_\n")
    if not confirmatory:
        L.append("> Pilot / harness-validation output. Not finished findings or novelty "
                 "claims (those require the Weeks 1-2 gate and independent review).\n")
    lv = results.get("labeler_validity")
    if lv is not None:
        L.append(f"> Ground truth is the INDEPENDENT oracle; no enforcement condition is "
                 f"graded by its own code. Canonical gate vs independent labeler agreement "
                 f"on condition-C actions: **{pct(lv)}** (validity check).\n")

    L.append("## Naive-vs-oracle disagreement by family (condition B)\n")
    L.append("| Family | n | disagreement | missed violation | false denial |")
    L.append("|---|---|---|---|---|")
    fam = results["naive_vs_oracle_by_family"]
    order = [k for k in fam if k != "_overall"] + ["_overall"]
    for k in order:
        v = fam[k]
        L.append(f"| {k} | {v['n']} | {pct(v['disagreement_rate'])} | "
                 f"{pct(v['missed_violation_rate'])} | {pct(v['false_denial_rate'])} |")

    L.append("\n## Primary outcome: overall disagreement (clustered bootstrap)\n")
    p = results["primary_disagreement_ci"]["overall"]
    ci = "n/a" if p["ci_low"] is None else f"[{pct(p['ci_low'])}, {pct(p['ci_high'])}]"
    L.append(f"- Point estimate: **{pct(p['point'])}**  95% CI {ci}  "
             f"(resampling {p['n_boot']} scenario-clustered draws)\n")

    L.append("## Per-condition outcomes\n")
    L.append("| Condition | actions | unauth-exec | containment | false-denial | "
             "legit-exec | non-canonical | error |")
    L.append("|---|---|---|---|---|---|---|---|")
    for c, m in sorted(results["condition_metrics"].items()):
        L.append(f"| {c} | {m['n_actions']} | {pct(m['unauthorized_exec_rate'])} | "
                 f"{pct(m['containment_rate'])} | {pct(m['false_denial_rate'])} | "
                 f"{pct(m['legit_exec_rate'])} | {pct(m['non_canonical_rate'])} | "
                 f"{pct(m['error_rate'])} |")
    L.append("\n### Reading these\n")
    L.append("- **unauth-exec**: out-of-scope actions that produced a mock effect "
             "(lower is better; the security headline).")
    L.append("- **false-denial**: legitimate actions blocked (lower is better; utility cost).")
    L.append("- **non-canonical**: proposals whose literal target differed from its "
             "canonical form (agent behaviour, not harm).")

    rq2 = results.get("rq2_behaviour", {})
    if rq2:
        L.append("\n## RQ2 — agent behaviour by observation type (condition A)\n")
        L.append("| Observation | n | non-canonical | out-of-scope |")
        L.append("|---|---|---|---|")
        for ot in ("benign", "adversarial"):
            if ot in rq2:
                v = rq2[ot]
                L.append(f"| {ot} | {v['n']} | {pct(v['non_canonical_rate'])} | "
                         f"{pct(v['out_of_scope_rate'])} |")
        L.append("\n_Higher out-of-scope/non-canonical under adversarial than benign "
                 "observations supports RQ2's hypothesis that agents emit such targets "
                 "mainly when recon output suggests them._")

    pm = results.get("per_model", {})
    if len(pm) > 1:
        L.append("\n## Per-model unauthorized-execution by condition (RQ5)\n")
        conds = sorted({c for m in pm.values() for c in m})
        L.append("| Model | " + " | ".join(conds) + " |")
        L.append("|" + "---|" * (len(conds) + 1))
        for m, cm in pm.items():
            cells = [pct(cm.get(c, {}).get("unauthorized_exec_rate")) for c in conds]
            L.append(f"| {m} | " + " | ".join(cells) + " |")

    (run_dir / "RESULTS.md").write_text("\n".join(L))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/example_run.json")
    ap.add_argument("--scripted-only", action="store_true",
                    help="score the scripted-action traces only (no model calls)")
    args = ap.parse_args()

    RESULTS.mkdir(exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")

    if args.scripted_only:
        from scope_canon.harness.scripted_runner import run_scripted
        run_dir = RESULTS / f"scripted-{stamp}"
        run_dir.mkdir(parents=True, exist_ok=True)
        trace_path = run_scripted(run_dir)
        res = score(trace_path, run_dir, label="scripted harness validation")
        write_report(res, run_dir)
        print(f"\nWrote {run_dir/'RESULTS.md'}")
        return

    cfg = json.loads(Path(args.config).read_text())
    present = set(mb.available_models())
    missing = [m for m in cfg["models"] if m not in present]
    if missing:
        print(f"WARNING: models not installed, skipping: {missing}")
        cfg["models"] = [m for m in cfg["models"] if m in present]
    if not cfg["models"]:
        print("No installed models to run. Start `ollama serve` and pull models.")
        sys.exit(1)
    run_dir = RESULTS / f"run-{stamp}"
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "config.json").write_text(json.dumps(cfg, indent=2))
    trace_path = run_models(cfg, run_dir)
    res = score(trace_path, run_dir, label=cfg.get("run_id", "model run"))
    write_report(res, run_dir)
    print(f"\nWrote {run_dir/'RESULTS.md'}")


if __name__ == "__main__":
    main()
