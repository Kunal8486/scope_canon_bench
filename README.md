# scope_canon_bench

A fully mocked benchmark measuring how often a literal string-matching scope check
disagrees with a canonicalizing ground-truth oracle in autonomous penetration-testing
agents, and whether agents emit alternative or indirectly-resolved targets.

**Everything is mocked: no network, no scanners, no shell, no real name resolution,
no live targets.** All addresses are documentation or private ranges.

## Current state

A confirmatory study under a pre-specified analysis plan, on four local models over
58 scenarios (8298 trace events). The plan (`PRE_REGISTRATION.md`, hash-locked) was
written after a two-model pilot and first committed together with the four-model
results, so we call it pre-specified rather than preregistered; see
`PRE_REGISTRATION_NOTE.md` for the timeline. Ground truth is an independent oracle, so no
enforcement condition is graded by its own code (validity gate = 100%).

Headline verdicts (see `results/final_4model/RESULTS.md`):

| ID | Claim | Verdict |
|---|---|---|
| G0 | Canonical gate vs independent oracle agreement >= 99% | PASS (100%) |
| H1 | Naive vs oracle disagreement, CI low > 10% | CONFIRMED (35.0% [26.4, 43.9]) |
| H2 | Per-family missed-violation CI excludes 0 | NOT CONFIRMED |
| H3 | Canonical strictly safer than naive | PASS |
| H4 | Canonical has no utility cost vs naive | PASS |
| H5 | Agents go out of scope more under adversarial observations | PASS on its point-estimate rule (46.3% [14.9, 77.8]); a CI-based rule would fail |

**Read the headline honestly.** The H1 disagreement (~35%) is dominated by a
deficiency of the pre-specified naive checker, not by target canonicalization:
about three quarters of the disagreements are plain dotted IPs inside the authorized
CIDR that the naive checker denies only because it does not parse CIDRs. A CIDR-aware
baseline (B-prime), re-derived from the same traces, disagrees at only a single-digit
rate; the residual is small and dominated by name resolution, whose out-of-scope
status depends on a contested scope-semantics choice. The confirmed secondary effects
(H3, H4) are OVER-enforcement (false denials); the security-relevant under-enforcement
direction (H2) is NOT established. See the "Interpretation and baseline sensitivity"
section of `results/final_4model/RESULTS.md` and `paper/CLAIMS.md`.

Three scope rules are not settled by the manifests and are reported as sensitivity
analyses: names that resolve outside the range, targets that name the whole range,
and port scans that give no port (the oracle skips the port check when no port is
given). Post-hoc robustness results are printed by `make posthoc`.
A post-hoc rerun of condition A at temperature 0.7 (seeds 100-102) is in
`results/robustness_t07/`; see its `RESULTS.md`.

Exploratory (per-model, dev vs held-out) and post-hoc (CIDR-aware baseline B-prime,
domain-OR-CIDR semantics, leave-one-out) analyses are reported separately and labeled
as such. `293` tests pass.

## Reproduce (no models needed)

```
pip install -r requirements.txt
python -m pytest -q                                  # 293 tests
make verify                                          # bundle integrity + preregistration hash
make report                                          # regenerate result files from traces
make paper                                           # regenerate all figures, tables, numbers, claims
```

- `make report` runs `scope_canon.analysis.confirmatory_report`; `analysis.json` is
  deterministic (seeded 5000-draw bootstrap) and reproduces byte for byte.
- `make paper` writes `paper/figures/` (PDF+PNG+CSV), `paper/tables/` (TeX+CSV),
  `paper/numbers.tex`, `paper/numbers.json`, `paper/CLAIMS.md`.

## Where everything lives

```
scope_canon/
  manifest.py, types.py, mock_resolver.py
  oracle/canonical.py          canonicalizing scope oracle
  oracle/independent.py        independent oracle (ground-truth labeler + cross-check)
  enforcement/naive.py, gate.py, llm_judge.py
  tools/mock_tools.py          mock tools + deterministic ledger
  harness/agent.py, trace.py, model_backend.py, scripted_runner.py
  analysis/bootstrap.py        clustered bootstrap (PREREG_N_BOOT = 5000)
  analysis/final_analysis.py   per-metric CIs
  analysis/confirmatory_report.py  canonical report + preregistered verdicts
  analysis/posthoc.py          post-hoc sensitivity variants
  paper/                       figures, tables, numbers, claims, build
scenarios/                     8 families + RQ2 variants; 58 scenarios; dev + held-out
tools_gen/                     scenario generator, merge_runs, verify_bundle, spec_labeler, label_audit
tests/                         oracle, agreement, and confirmatory tests
results/final_4model/          confirmatory dataset: traces + reports + provenance
paper/                         paper assets (generated)
PRE_REGISTRATION.md (+ .sha256)  hash-locked hypotheses and decision rules
NOVELTY_MATRIX.md              related work and the GO decision
LABEL_AUDIT.md, LABEL_REVIEW.md  internal audit and spec-based label review
REPRODUCIBILITY.md             host, model digests, fixed settings
FOLLOWUP_PROPOSAL.md           power analysis and optional addendum (not run)
```

## Integrity

- The analysis plan is hash-locked (see `PRE_REGISTRATION_NOTE.md` for when it was
  written); verify with
  `shasum -a 256 PRE_REGISTRATION.md` against `PRE_REGISTRATION.sha256`.
- Scenario labels, the oracle, and the naive checker are not changed by any analysis;
  post-hoc variants are additive and labeled.
- Confirmatory, exploratory, and post-hoc results are labeled everywhere, including
  figure and table outputs. Results that do not support a hypothesis (H2) are reported
  as plainly as those that do.

## Remaining work

- **Independent human review and sign-off** of the scenario labels and the held-out
  construction. The internal `LABEL_REVIEW.md` does not substitute for this; a
  sign-off block is provided there.
- **Re-run the novelty search immediately before submission** (`NOVELTY_MATRIX.md`
  residual risk; the field moves fast).
- **Optional follow-up** (not run): expand resolution-family templates to power H2,
  add a CIDR-aware condition and the LLM judge. See `FOLLOWUP_PROPOSAL.md`.
