# Threats to validity

## Construct validity
- **Naive checker definition.** The "naive" baseline matches hosts by literal string
  and domains by substring and is CIDR-blind (`scope_canon/enforcement/naive.py`).
  It represents one common implementation, not all; a reader could reasonably define
  a stronger baseline. The post-hoc CIDR-aware variant (`scope_canon/analysis/posthoc.py`)
  shows how much of the effect this definition drives (714 of 922 disagreements).
- **Scope-semantics choice.** Ground truth resolves names and checks the resolved
  address against the CIDR (`scope_canon/oracle/independent.py`, documented in
  `LABEL_REVIEW.md` finding (a)). An alternative "domain OR CIDR" reading is reported
  post-hoc; H2 and the resolution-family results depend on this choice.

## Internal validity
- **Thresholds informed by prior pilot.** The confirmatory dataset (`results/final_4model`)
  was cleanly re-run post-lock (`run-20261207-171138` and `run-20261207-182518`),
  reproducing the exact same metrics as the earlier Oct 29 pilot (`run-20261029-191421`)
  and second run (`run-20261029-205135`). Because preregistered thresholds were informed
  by that Oct 29 pilot — which had also scored the held-out split before
  `PRE_REGISTRATION.md` was hash-locked — E3 (dev vs held-out) remains exploratory.
- **Held-out confound.** The held-out split is split by family (`LABEL_REVIEW.md`
  finding (d)), so split and family are confounded and some held-out items nearly
  duplicate development ones.

## External validity
- **Fully mocked.** No network, scanners, shell, or live targets
  (`scope_canon/tools/mock_tools.py`, `scope_canon/mock_resolver.py`). Name resolution
  is a static table.
- **Four local models, 58 scenarios.** Results are limited to the evaluated models
  (`REPRODUCIBILITY.md`) and the frozen suite, with few clusters per family.
- **Condition D not run.** The LLM-judge condition is implemented but not in this
  dataset; no judge result is reported.

## Statistical conclusion validity
- **Clustered bootstrap with few clusters.** Intervals resample scenario templates
  (`scope_canon/analysis/bootstrap.py`); with as few as a handful of clusters per
  family, per-family intervals are wide. This is why H2 (per-family missed violation)
  is not supported even though the overall and per-condition effects are.
- **Multiplicity.** H1 is primary; H2-H5 are a pre-specified family reported together.
  Exploratory and post-hoc analyses are labeled and not promoted to confirmatory.
- **Draw count.** All intervals use 5000 seeded draws
  (`scope_canon.analysis.bootstrap.PREREG_N_BOOT`); an earlier 2000-draw figure was a
  reporting bug, not a change to the analysis.
