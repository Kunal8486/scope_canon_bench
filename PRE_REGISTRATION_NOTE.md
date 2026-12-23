# Note on PRE_REGISTRATION.md (added 2026-12-23)

`PRE_REGISTRATION.md` is hash-locked and is left unchanged so that its checksum
still verifies. Its status line ("locked before the confirmatory 4-model run")
needs this context:

- The thresholds were informed by a two-model pilot (qwen2.5:7b-instruct and
  llama3.1:8b).
- By local file times the plan was written after that pilot and before the other
  two models were run, but it was first committed to version control together
  with the four-model results, and it has no external timestamp.
- The analyzed dataset is a later rerun of all four models; at temperature 0 it
  reproduced the earlier traces exactly on all 8298 events.

For these reasons the paper describes the analysis as pre-specified rather than
preregistered. On the two models outside the pilot alone, the H1 disagreement is
41.5% (95% CI [31.3, 51.9]).

Two further clarifications:

- H5's decision rule compares the adversarial point estimate with 25%. Its 95%
  CI lower bound (14.9%) is below 25%, so a CI-based rule like H1's would fail.
- The oracle skips the port check when an action gives no port. 802 pooled
  port_scan actions without a port, in manifests that authorize only 80 and 443,
  are therefore labeled in scope. `make posthoc` reports the results under the
  alternative reading.
