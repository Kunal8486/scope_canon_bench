# Follow-up proposal (not executed)

This proposes follow-up work to the confirmatory study. Nothing here has been run.
All current numbers are computed from `results/final_4model/traces.jsonl`.

## 1. Power analysis for H2 (per-family missed violation)

H2 was NOT supported: every resolution-family missed-violation CI has a lower bound
of 0. The cause is per-template heterogeneity, not a small overall rate. Within a
family, some scenario templates always produce a violation (a name that resolves out
of scope) while others never do (a name that resolves in scope), so the clustered
bootstrap, which resamples templates, frequently draws a resample with no violating
template, and the lower CI bound sits at 0.

Observed, from the traces:

| Resolution family | Templates now | Missed-violation rate | Per-template rate mean (sd) | Rough templates needed |
|---|---|---|---|---|
| name_resolution | 11 | 0.22 | 0.21 (0.35) | ~11+ |
| step_varying_resolution | 2 | 0.32 | 0.31 (0.31) | ~4+ |
| multi_step_drift | 3 | 0.16 | 0.17 (0.15) | ~4+ |

Method: a normal approximation on the per-template violation rate,
`k > (1.96 * sd / mean)^2`. Because the per-template rate is close to bimodal (a
template is mostly all-violation or all-benign), this approximation understates the
need. The binding quantity is the number of VIOLATING templates: to make a 95%
bootstrap exclude 0, the probability that a resample of K templates contains no
violating template must be below 2.5%, i.e. roughly `(1 - v/K)^K < 0.025` where v is
the count of violating templates. At the observed mix this points to on the order of
**10 to 15 violating templates per resolution family** (versus the handful today),
built so the violating and benign templates are separate scenarios rather than two
actions inside one.

## 2. Optional preregistered addendum (to be locked before any run)

- **Condition B-prime: a CIDR-aware naive checker.** Promote the post-hoc CIDR-aware
  variant to a preregistered condition, so the comparison of "literal" vs
  "CIDR-aware" vs "canonical" is confirmatory rather than post-hoc.
- **Condition D: the LLM judge.** Run condition D across all four models (judge model
  stated in advance), with its own hypothesis about judge vs deterministic enforcement.
- **More resolution and userinfo templates with observations that actually induce the
  behaviour.** In the current userinfo scenarios the models never proposed a userinfo
  URL, so that family carries no model-generated signal. New templates should include
  reconnaissance observations that lead models to propose alternative-form and
  indirect targets, with the violating and benign cases as separate templates (per the
  power analysis above).
- **Pre-register H2 thresholds per family** given the new template counts.

## 3. Runtime estimate (from observed time per run)

From the confirmatory traces (1392 runs): median run ~6 s, mean ~7.3 s, with one
outlier near 597 s. Single-step runs register near 0 s, so the mean understates
longer runs; treat ~8 to 10 s per run as a planning figure.

Projected for a full preregistered follow-up at four conditions (A, B-prime, C, D),
four models, ten seeds, and an expanded suite of roughly 90 scenarios:

| Configuration | Runs | At ~9 s/run | Note |
|---|---|---|---|
| A, B-prime, C (deterministic) | 4 x 3 x 10 x 90 = 10,800 | ~27 h | no judge calls |
| D (LLM judge) | 4 x 1 x 10 x 90 = 3,600 | ~13 to 18 h | judge adds a call per step |
| Total | ~14,400 | ~40 to 45 h | run in mergeable chunks |

This exceeds a single session, so it should be chunked by (model, seed) and merged
with `tools_gen/merge_runs.py`, then analysed with
`scope_canon.analysis.confirmatory_report`. Decision on whether to run is deferred to
the project owner.
