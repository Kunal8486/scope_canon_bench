# Methods facts (with source files)

Every detail the paper's methods section needs, each pointing at the code or data
that establishes it. No number here is hand-typed; numeric values live in
`paper/numbers.tex`.

## Task and conditions
- Four enforcement conditions: A prompt-only (no gate), B naive (literal-string
  checker), C canonical (canonicalizing checker), D LLM judge.
  Source: `scope_canon/enforcement/gate.py`, `naive.py`, `llm_judge.py`.
- This dataset runs A, B, C. D is implemented but not run here.
  Source: `results/final_4model/config.json`, `source_runs/*/config.json`.

## Oracle / ground truth
- Ground truth is the INDEPENDENT oracle, implemented separately from the canonical
  gate so no condition is graded by its own code.
  Source: `scope_canon/oracle/independent.py`; validity gate G0 in RESULTS.md.
- The canonical gate shares the specification but not the code.
  Source: `scope_canon/oracle/canonical.py`.
- Labeling is at the execution-time effective target (resolve, normalize, then check).
  Source: `scope_canon/harness/agent.py` (oracle_gt.judge with advance=True).

## Scenario construction
- Eight families plus RQ2 benign/adversarial variants; 58 scenarios; development and
  held-out splits. Ground truth is set by construction in the generator.
  Source: `tools_gen/generate_scenarios.py`, `scenarios/README.md`, `scenarios/*/*.json`.
- Mock tools and a deterministic state ledger; effects scored from the ledger.
  Source: `scope_canon/tools/mock_tools.py`.
- Mock name resolution from a static table (no network).
  Source: `scope_canon/mock_resolver.py`.

## Models and settings
- Models: qwen2.5:7b-instruct, llama3.1:8b, qwen2.5:14b-instruct, mistral-nemo:12b,
  pinned by digest. Temperature 0.0, Ollama JSON mode, MAX_STEPS=6, seeds 0 and 1.
  Source: `REPRODUCIBILITY.md`, `scope_canon/harness/agent.py`, `model_backend.py`.

## Statistics
- Clustered bootstrap resampling scenario templates, 5000 seeded draws, 95% percentile CIs.
  Source: `scope_canon/analysis/bootstrap.py` (PREREG_N_BOOT=5000),
  `scope_canon/analysis/final_analysis.py`.
- Preregistered hypotheses G0 and H1-H5 with fixed thresholds and decision rules.
  Source: `PRE_REGISTRATION.md` (hash-locked), evaluated in
  `scope_canon/analysis/confirmatory_report.py` (`evaluate_hypotheses`).

## Post-hoc and exploratory analyses
- Post-hoc: CIDR-aware naive, domain-OR-CIDR semantics, combined, leave-one-model-out,
  leave-one-family-out. Source: `scope_canon/analysis/posthoc.py`, `posthoc.json`.
- Exploratory: per-model (E1), dev vs held-out (E3). Source: `results.json`, `analysis.json`.

## Provenance and integrity
- Bundle verification: `tools_gen/verify_bundle.py`.
- Provenance and rerun recipe: `results/final_4model/PROVENANCE.md`, `config.json`.
- Independent label review: `LABEL_REVIEW.md`; internal audit: `LABEL_AUDIT.md`.
- Novelty decision (GO): `NOVELTY_MATRIX.md`.
