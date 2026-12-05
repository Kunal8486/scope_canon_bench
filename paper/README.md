# Paper assets

Everything here is generated from `results/final_4model/traces.jsonl` by code. Do
not hand-edit; rebuild instead.

## Build
```
make paper                       # full: regenerate result files, then all assets
make assets                      # faster: assets only, from existing result files
python -m scope_canon.paper.build [--assets-only]
```

## Files
- `numbers.tex` — one `\newcommand` per citable number (point, CI low, CI high,
  counts, verdicts). Letters-only macro names, e.g. `\HOnePoint`, `\HOneCILow`.
- `numbers.json` — the same values as JSON.
- `CLAIMS.md` — claims the paper may and may not make, each labeled
  confirmatory / exploratory / post-hoc, with supporting macro and caveat.
- `METHODS_FACTS.md` — every methods detail with its source file.
- `THREATS_TO_VALIDITY.md` — construct, internal, external, statistical threats.
- `figures/` — each figure as `.pdf` (vector) and `.png` (300 dpi), with a `.csv`
  of its plotted data:
  - `fig_pipeline` — system diagram.
  - `fig_family_disagreement` — disagreement by family, split by direction, with n and CIs.
  - `fig_hypotheses` — forest plot of G0 and H1-H5 with thresholds and verdicts.
  - `fig_security_utility` — per-condition unauthorized execution vs false denial.
  - `fig_rq2` — out-of-scope and alternative-form rates, benign vs adversarial.
  - `fig_model_condition_heatmap` — model x condition unauthorized execution, with n.
  - `fig_split` — development vs held-out (exploratory; family confound).
  - `fig_sensitivity` — H1 under the preregistered definition vs post-hoc variants.
  - `fig_disagreement_composition` — what kinds of input cause the disagreements.
- `tables/` — each table as `.tex` (booktabs) and `.csv`:
  scenario suite, preregistered hypotheses, per-condition metrics, per-model metrics,
  related work, label review agreement, models and environment.

## Labels in captions
Mark each asset in the paper caption as confirmatory, exploratory or post-hoc,
matching `CLAIMS.md`. `fig_split` is exploratory; `fig_sensitivity` is post-hoc.
