.PHONY: paper assets test verify report posthoc

# Full paper build: regenerate result files from traces, then all figures/tables/numbers/claims.
paper:
	python3 -m scope_canon.paper.build

# Rebuild only the paper assets from existing result files (fast).
assets:
	python3 -m scope_canon.paper.build --assets-only

# Regenerate the canonical confirmatory result files (results/analysis/posthoc/RESULTS).
report:
	python3 -m scope_canon.analysis.confirmatory_report

# Verify the result bundle (config hashes, counts, checksums, preregistration hash).
verify:
	python3 tools_gen/verify_bundle.py results/final_4model

# Print the post-hoc robustness results (Table VIII and related figures in the paper).
posthoc:
	PYTHONPATH=. python3 tools_gen/posthoc_robustness.py results/final_4model/traces.jsonl

# Run the test suite.
test:
	python3 -m pytest -q
