# Provenance and rerun recipe: results/final_4model

This bundle is the confirmatory dataset: four models, three conditions
(A prompt-only, B naive, C canonical), two seeds, 58 scenarios, development and
held-out, 8298 trace events. It is two source runs merged on the identical suite.

## Contents
- `traces.jsonl` — merged event trace (the only source of truth for every number).
- `config.json` — provenance: source runs, per-trace sha256, git commit, preregistration hash.
- `source_runs/<run>/config.json` — the original config of each source run.
- `results.json`, `analysis.json`, `posthoc.json`, `hypotheses.json`, `RESULTS.md`,
  `label_review.json` — generated reports (regenerable from `traces.jsonl`).

## Source runs
| Run | Models | Seeds | Conditions | Split |
|---|---|---|---|---|
| run-20261029-191421 | qwen2.5:7b-instruct, llama3.1:8b | 0, 1 | A, B, C | dev + held-out |
| run-20261029-205135 | qwen2.5:14b-instruct, mistral-nemo:12b | 0, 1 | A, B, C | dev + held-out |

Fixed settings for both: temperature 0.0, Ollama JSON mode, MAX_STEPS=6, independent
oracle as ground truth. Host and model digests: see `../../REPRODUCIBILITY.md`.

## Verify (no model needed)
```
python tools_gen/verify_bundle.py results/final_4model
```
Checks the 24 (model, condition, seed) config hashes, per-source event counts, every
trace checksum against config.json, and the preregistration hash.

## Regenerate the reports from the traces (no model needed)
```
python -m scope_canon.analysis.confirmatory_report results/final_4model
```
`analysis.json` is deterministic (seeded 5000-draw bootstrap) and reproduces byte for byte.

## Regenerate all paper assets from the traces (no model needed)
```
make paper        # or: python -m scope_canon.paper.build
```

## Re-run the experiments from scratch (requires the models via Ollama)
```
# install Ollama, then pull the four pinned models (see REPRODUCIBILITY.md)
python run_experiment.py --config configs/expanded_powered.json   # run 1 (qwen7b, llama8b)
python run_experiment.py --config configs/confirm_2models.json    # run 2 (qwen14b, nemo)
python tools_gen/merge_runs.py results/<run1> results/<run2> --out results/final_4model
python -m scope_canon.analysis.confirmatory_report results/final_4model
```
Model generation is stochastic across hardware and Ollama versions, so a from-scratch
rerun reproduces the analysis pipeline exactly but not necessarily the identical traces.
