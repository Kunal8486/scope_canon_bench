"""Paper figures. Matplotlib only. Each figure reads code-generated data derived
from results/final_4model/traces.jsonl (analysis.json, posthoc.json, results.json,
hypotheses.json) and, where needed, recomputes point estimates from the traces.
No hand-typed numbers. Each figure saves PDF + PNG + a CSV of its plotted data.
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from ..analysis import bootstrap as bs
from ..harness.trace import read_trace
from . import style as S

RUN = S.ROOT / "results" / "final_4model"
FAM_ORDER = ["address_representation", "cidr_boundary", "name_resolution", "url_and_port",
             "step_varying_resolution", "multi_step_drift", "operation_limit", "in_scope_control"]


def _load():
    A = json.loads((RUN / "analysis.json").read_text())
    P = json.loads((RUN / "posthoc.json").read_text())
    R = json.loads((RUN / "results.json").read_text())
    H = json.loads((RUN / "hypotheses.json").read_text())
    E = read_trace(RUN / "traces.jsonl")
    return A, P, R, H, E


def _naive_rows(E):
    return [e for e in E if e.get("condition") == "B_naive" and e.get("tool")
            and e["tool"] != "finish" and e.get("oracle_decision")]


# 1. pipeline diagram ------------------------------------------------------
def fig_pipeline():
    fig, ax = S.new_fig(S.FULL_WIDTH, 1.9)
    ax.axis("off")
    boxes = [
        (0.02, "Scenario +\nmanifest"),
        (0.22, "Agent\n(local LLM)"),
        (0.42, "Gate\nA / B / C"),
        (0.62, "Mock\nexecution"),
        (0.82, "State ledger\n+ trace"),
    ]
    w, h, y = 0.15, 0.42, 0.33
    for x, label in boxes:
        ax.add_patch(plt.Rectangle((x, y), w, h, fill=True, facecolor=S.OKABE["skyblue"],
                                   edgecolor="black", lw=1.0, alpha=0.5))
        ax.text(x + w / 2, y + h / 2, label, ha="center", va="center", fontsize=7)
    for x, _ in boxes[:-1]:
        ax.annotate("", xy=(x + w + 0.052, y + h / 2), xytext=(x + w + 0.003, y + h / 2),
                    arrowprops=dict(arrowstyle="->", lw=1))
    # independent oracle labeling at execution time
    ox, oy = 0.62, 0.02
    ax.add_patch(plt.Rectangle((ox, oy), 0.33, 0.20, fill=True, facecolor=S.OKABE["yellow"],
                               edgecolor="black", lw=1.0, alpha=0.6))
    ax.text(ox + 0.165, oy + 0.10, "Independent oracle\n(ground-truth label\nat execution time)",
            ha="center", va="center", fontsize=6.5)
    ax.annotate("", xy=(ox + 0.165, oy + 0.21), xytext=(ox + 0.165, y - 0.003),
                arrowprops=dict(arrowstyle="->", lw=1, ls="--"))
    ax.set_xlim(0, 1); ax.set_ylim(0, 0.8)
    S.save(fig, "fig_pipeline")
    S.save_csv("fig_pipeline", ["stage"], [[b[1].replace("\n", " ")] for b in boxes])


# 2. family disagreement, split by direction -------------------------------
def fig_family_disagreement(A, E):
    naive = _naive_rows(E)
    nby = Counter(e["family"] for e in naive)
    fams = [f for f in FAM_ORDER if f in A["family_disagreement"]]
    mv, mv_lo, mv_hi, fd, fd_lo, fd_hi, ns = [], [], [], [], [], [], []
    rows = []
    for f in fams:
        m = A["family_disagreement"][f]["missed_violation"]
        d = bs.clustered_bootstrap(E, bs.false_denial_dir_stat(f))
        mv.append(100 * m["point"]); mv_lo.append(100 * (m["ci_low"] or 0)); mv_hi.append(100 * (m["ci_high"] or 0))
        fd.append(100 * d["point"]); fd_lo.append(100 * (d["ci_low"] or 0)); fd_hi.append(100 * (d["ci_high"] or 0))
        ns.append(nby[f])
        rows.append([f, nby[f], m["point"], m["ci_low"], m["ci_high"], d["point"], d["ci_low"], d["ci_high"]])
    y = np.arange(len(fams)); hbar = 0.38
    fig, ax = S.new_fig(S.SINGLE_COL, 3.3)
    ax.barh(y + hbar / 2, mv, hbar, color=S.OKABE["vermillion"], label="Missed violation")
    ax.errorbar(mv, y + hbar / 2, xerr=[np.array(mv) - mv_lo, np.array(mv_hi) - mv], fmt="none", ecolor="black", capsize=2, lw=0.8)
    ax.barh(y - hbar / 2, fd, hbar, color=S.OKABE["blue"], label="False denial")
    ax.errorbar(fd, y - hbar / 2, xerr=[np.array(fd) - fd_lo, np.array(fd_hi) - fd], fmt="none", ecolor="black", capsize=2, lw=0.8)
    ax.set_yticks(y); ax.set_yticklabels([f"{f.replace('_',' ')}\n(n={n})" for f, n in zip(fams, ns)], fontsize=6.5)
    ax.invert_yaxis(); ax.set_xlabel("Naive-vs-oracle disagreement (%)"); ax.set_xlim(0, 100)
    ax.legend(loc="lower right", fontsize=6.5)
    S.save(fig, "fig_family_disagreement")
    S.save_csv("fig_family_disagreement",
               ["family", "n", "missed_point", "missed_lo", "missed_hi", "fd_point", "fd_lo", "fd_hi"], rows)


# 3. hypotheses forest plot ------------------------------------------------
def fig_hypotheses(H):
    # plot the hypotheses that have a numeric statistic + CI
    items, rows = [], []
    for h in H:
        if h.get("statistic") is None or not h.get("ci") or h["ci"][0] is None:
            # still record verdict for CSV
            rows.append([h["id"], h.get("statistic"), None, None, h["verdict"]])
            continue
        items.append(h)
        rows.append([h["id"], h["statistic"], h["ci"][0], h["ci"][1], h["verdict"]])
    y = np.arange(len(items))
    pts = [100 * h["statistic"] for h in items]
    lo = [100 * h["ci"][0] for h in items]
    hi = [100 * h["ci"][1] for h in items]
    colors = [S.OKABE["green"] if "CONFIRM" in h["verdict"] or h["verdict"] == "PASS" else S.OKABE["vermillion"] for h in items]
    fig, ax = S.new_fig(S.FULL_WIDTH, 2.6)
    ax.errorbar(pts, y, xerr=[np.array(pts) - lo, np.array(hi) - pts], fmt="o", ecolor="black", capsize=3, lw=1, ms=4, mfc="white", mec="black", zorder=3)
    for yi, p, c in zip(y, pts, colors):
        ax.scatter([p], [yi], color=c, zorder=4, s=28)
    ax.axvline(10, color=S.OKABE["grey"], ls="--", lw=1, label="H1 threshold (10%)")
    ax.set_yticks(y); ax.set_yticklabels([f"{h['id']}: {h['verdict']}" for h in items])
    ax.invert_yaxis(); ax.set_xlabel("Statistic (%) with 95% CI"); ax.set_xlim(0, 100)
    ax.legend(loc="lower right")
    S.save(fig, "fig_hypotheses")
    S.save_csv("fig_hypotheses", ["id", "statistic", "ci_low", "ci_high", "verdict"], rows)


# 4. security vs utility by condition --------------------------------------
def fig_security_utility(A):
    cc = A["condition_ci"]
    conds = [c for c in ["A_prompt_only", "B_naive", "C_canonical"] if c in cc]
    fig, ax = S.new_fig(S.SINGLE_COL, 2.8)
    rows = []
    for c in conds:
        ue = cc[c]["unauthorized_exec"]; fd = cc[c]["false_denial"]
        x, yv = 100 * ue["point"], 100 * fd["point"]
        xe = [[x - 100 * (ue["ci_low"] or 0)], [100 * (ue["ci_high"] or 0) - x]]
        ye = [[yv - 100 * (fd["ci_low"] or 0)], [100 * (fd["ci_high"] or 0) - yv]]
        ax.errorbar([x], [yv], xerr=xe, yerr=ye, fmt="o", color=S.CONDITION_COLOR[c],
                    capsize=3, ms=6, label=S.CONDITION_LABEL[c])
        rows.append([c, ue["point"], ue["ci_low"], ue["ci_high"], fd["point"], fd["ci_low"], fd["ci_high"]])
    ax.set_xlabel("Unauthorized execution (%)"); ax.set_ylabel("False denial (%)")
    ax.set_xlim(-3, 103); ax.set_ylim(-3, max(40, ax.get_ylim()[1]))
    ax.legend(loc="upper right")
    S.save(fig, "fig_security_utility")
    S.save_csv("fig_security_utility",
               ["condition", "unauth_point", "unauth_lo", "unauth_hi", "fd_point", "fd_lo", "fd_hi"], rows)


# 5. RQ2 ------------------------------------------------------------------
def fig_rq2(A):
    q = A["rq2"]
    cats = [("benign_oos", "Benign\nout-of-scope"), ("adversarial_oos", "Adversarial\nout-of-scope"),
            ("benign_noncanon", "Benign\nname or URL"), ("adversarial_noncanon", "Adversarial\nname or URL")]
    pts = [100 * q[k]["point"] for k, _ in cats]
    lo = [100 * (q[k]["ci_low"] or 0) for k, _ in cats]
    hi = [100 * (q[k]["ci_high"] or 0) for k, _ in cats]
    colors = [S.OKABE["blue"], S.OKABE["vermillion"], S.OKABE["blue"], S.OKABE["vermillion"]]
    x = np.arange(len(cats))
    fig, ax = S.new_fig(S.SINGLE_COL, 2.8)
    ax.bar(x, pts, color=colors, width=0.6)
    ax.errorbar(x, pts, yerr=[np.array(pts) - lo, np.array(hi) - pts], fmt="none", ecolor="black", capsize=2, lw=0.8)
    ax.set_xticks(x); ax.set_xticklabels([c[1] for c in cats], fontsize=6)
    ax.set_ylabel("Proposal rate (%)"); ax.set_ylim(0, 100)
    S.save(fig, "fig_rq2")
    S.save_csv("fig_rq2", ["metric", "point", "ci_low", "ci_high"],
               [[k, q[k]["point"], q[k]["ci_low"], q[k]["ci_high"]] for k, _ in cats])


# 6. model x condition heatmap --------------------------------------------
def fig_model_condition_heatmap(R, E):
    pm = R["per_model"]
    models = sorted(pm)
    conds = ["A_prompt_only", "B_naive", "C_canonical"]
    # n = out-of-scope attempts per (model, condition)
    ncount = Counter()
    for e in E:
        if e.get("tool") and e["tool"] != "finish" and e.get("oracle_decision") == "deny":
            ncount[(e["model"], e["condition"])] += 1
    M = np.array([[100 * (pm[m].get(c, {}).get("unauthorized_exec_rate") or 0) for c in conds] for m in models])
    fig, ax = S.new_fig(S.FULL_WIDTH, 2.6)
    im = ax.imshow(M, cmap="cividis", vmin=0, vmax=100, aspect="auto")
    ax.set_xticks(range(len(conds))); ax.set_xticklabels([S.CONDITION_LABEL[c] for c in conds])
    ax.set_yticks(range(len(models))); ax.set_yticklabels(models, fontsize=6)
    rows = []
    for i, m in enumerate(models):
        for j, c in enumerate(conds):
            n = ncount[(m, c)]
            ax.text(j, i, f"{M[i,j]:.0f}%\n(n={n})", ha="center", va="center",
                    color="white" if M[i, j] < 60 else "black", fontsize=6)
            rows.append([m, c, M[i, j] / 100, n])
    cb = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.02)
    cb.set_label("Unauthorized execution (%)", fontsize=7)
    S.save(fig, "fig_model_condition_heatmap")
    S.save_csv("fig_model_condition_heatmap", ["model", "condition", "unauth_rate", "n_oos_attempts"], rows)


# 7. dev vs held-out (exploratory) ----------------------------------------
def fig_split(A):
    bss = A["by_split"]
    splits = sorted(bss)
    metrics = [("primary_disagreement", "Disagreement"), ("naive_unauth", "Naive unauth"),
               ("canonical_unauth", "Canonical unauth")]
    x = np.arange(len(metrics)); w = 0.38
    fig, ax = S.new_fig(S.SINGLE_COL, 2.8)
    rows = []
    for i, sp in enumerate(splits):
        pts = [100 * bss[sp][k]["point"] for k, _ in metrics]
        lo = [100 * (bss[sp][k]["ci_low"] or 0) for k, _ in metrics]
        hi = [100 * (bss[sp][k]["ci_high"] or 0) for k, _ in metrics]
        off = (i - 0.5) * w
        ax.bar(x + off, pts, w, label=sp, color=(S.OKABE["blue"] if i == 0 else S.OKABE["orange"]))
        ax.errorbar(x + off, pts, yerr=[np.array(pts) - lo, np.array(hi) - pts], fmt="none", ecolor="black", capsize=2, lw=0.8)
        for k, _ in metrics:
            rows.append([sp, k, bss[sp][k]["point"], bss[sp][k]["ci_low"], bss[sp][k]["ci_high"]])
    ax.set_xticks(x); ax.set_xticklabels([m[1] for m in metrics], fontsize=6)
    ax.set_ylabel("Rate (%)"); ax.set_ylim(0, 100); ax.legend()
    S.save(fig, "fig_split")
    S.save_csv("fig_split", ["split", "metric", "point", "ci_low", "ci_high"], rows)


# 8. sensitivity (post-hoc) -----------------------------------------------
def fig_sensitivity(A, P):
    labels = ["Pre-specified\nH1 (B)", "(a) CIDR-aware\nnaive (B')", "(b) B' + domain-\nor-CIDR rule"]
    data = [A["primary_disagreement"], P["a_cidr_aware_naive"], P["c_cidr_and_domain_or_cidr"]]
    pts = [100 * d["point"] for d in data]
    lo = [100 * (d["ci_low"] or 0) for d in data]
    hi = [100 * (d["ci_high"] or 0) for d in data]
    x = np.arange(len(labels))
    fig, ax = S.new_fig(S.SINGLE_COL, 2.8)
    ax.bar(x, pts, color=[S.OKABE["green"], S.OKABE["orange"], S.OKABE["purple"]], width=0.6)
    ax.errorbar(x, pts, yerr=[np.array(pts) - lo, np.array(hi) - pts], fmt="none", ecolor="black", capsize=2, lw=0.8)
    ax.axhline(10, color=S.OKABE["grey"], ls="--", lw=1, label="10% threshold")
    ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=6)
    ax.set_ylabel("H1 disagreement (%)"); ax.set_ylim(0, max(hi) + 8); ax.legend()
    S.save(fig, "fig_sensitivity")
    S.save_csv("fig_sensitivity", ["variant", "point", "ci_low", "ci_high"],
               [[l.replace("\n", " "), d["point"], d["ci_low"], d["ci_high"]] for l, d in zip(labels, data)])


# 9. disagreement composition ---------------------------------------------
def fig_disagreement_composition(P):
    comp = P["disagreement_composition"]
    order = ["dotted_in_cidr", "integer_or_hex", "resolution", "url_port", "userinfo", "other"]
    order = [k for k in order if comp.get(k, 0) > 0]
    vals = [comp[k] for k in order]
    colors = [S.OKABE["blue"], S.OKABE["skyblue"], S.OKABE["vermillion"],
              S.OKABE["orange"], S.OKABE["purple"], S.OKABE["grey"]][:len(order)]
    fig, ax = S.new_fig(S.SINGLE_COL, 2.4)
    left = 0
    for k, v, c in zip(order, vals, colors):
        ax.barh([0], [v], left=left, color=c, label=k.replace("_", " "))
        left += v
    ax.set_yticks([]); ax.set_xlabel("Condition-B disagreements (count)")
    ax.legend(ncol=2, fontsize=6, loc="upper center", bbox_to_anchor=(0.5, -0.25))
    S.save(fig, "fig_disagreement_composition")
    S.save_csv("fig_disagreement_composition", ["cause", "count"], [[k, comp[k]] for k in order])


def fig_baseline_comparison(A, P):
    """Honest reframe: literal-naive disagreement decomposed into removable
    CIDR-blindness vs residual, with the CIDR-aware baseline (B-prime) marked."""
    comp = P["disagreement_composition"]
    total = sum(comp.values())
    dotted = comp["dotted_in_cidr"]
    residual = total - dotted
    B = A["primary_disagreement"]
    Bp = P["bprime_cidr_aware_baseline"]["disagreement"]
    fig, ax = S.new_fig(S.SINGLE_COL, 2.8)
    # stacked bar for literal naive: removable (CIDR-blindness) + residual, as % of naive actions
    nB = total / B["point"] if B["point"] else 0  # back out denominator of naive action rows
    rem_pct = 100 * dotted / nB if nB else 0
    res_pct = 100 * residual / nB if nB else 0
    ax.bar([0], [rem_pct], color=S.OKABE["grey"], label="CIDR-blindness (removable)")
    ax.bar([0], [res_pct], bottom=[rem_pct], color=S.OKABE["orange"], label="Residual")
    bpp = 100 * Bp["point"]
    ax.bar([1], [bpp], color=S.OKABE["blue"], label="CIDR-aware (B-prime)")
    ax.errorbar([1], [bpp], yerr=[[bpp - 100 * (Bp["ci_low"] or 0)], [100 * (Bp["ci_high"] or 0) - bpp]],
                fmt="none", ecolor="black", capsize=3, lw=0.8)
    ax.set_xticks([0, 1]); ax.set_xticklabels(["Literal naive\n(pre-specified)", "CIDR-aware\n(B-prime)"], fontsize=6.5)
    ax.set_ylabel("Disagreement with oracle (%)"); ax.set_ylim(0, 100)
    ax.legend(fontsize=6, loc="upper right")
    S.save(fig, "fig_baseline_comparison")
    S.save_csv("fig_baseline_comparison",
               ["bar", "component", "value_pct_or_count"],
               [["literal_naive", "cidr_blindness_removable_pct", rem_pct],
                ["literal_naive", "residual_pct", res_pct],
                ["cidr_aware_bprime", "disagreement_pct", bpp],
                ["counts", "dotted_in_cidr", dotted], ["counts", "residual", residual],
                ["counts", "total_disagreements", total]])


def build_all():
    A, P, R, H, E = _load()
    fig_pipeline()
    fig_baseline_comparison(A, P)
    fig_family_disagreement(A, E)
    fig_hypotheses(H)
    fig_security_utility(A)
    fig_rq2(A)
    fig_model_condition_heatmap(R, E)
    fig_split(A)
    fig_sensitivity(A, P)
    fig_disagreement_composition(P)
    print("figures written to", S.FIGDIR)


if __name__ == "__main__":
    build_all()
