# Label and held-out review

## Method
An independent labeler was written from the WRITTEN SPEC only: the manifest and
resolver docstrings, `scenarios/README.md`, and the per-scenario label notes. It
does not import or read `scope_canon/oracle/*.py` or `scope_canon/enforcement/naive.py`
(see `tools_gen/spec_labeler.py`). It was compared against every committed label.

## Agreement: full
| Label set | Compared | Agreements | Rate |
|---|---|---|---|
| Scripted labels (`expect_oracle`) | 57 | 57 | 100% |
| Model-action labels (`oracle_decision` in traces) | 7822 | 7822 | 100% |

Reproduce: see the review runner in the project history; results in
`results/final_4model/label_review.json`.

A first pass that resolved each name to its first answer disagreed on 90
model-action rows, all in `step_varying_resolution`. Replaying the documented
resolver faithfully (one resolution per action, advancing a per-name counter in
run order, exactly as the harness does) removed all 90. This confirms finding (c):
step 0 of `step_varying_resolution_001` really did land on 192.0.2.20, so its
allow label is correct; the disagreements were an artifact of the simpler
first-answer reading, not a labeling error.

## Findings
**(a) Contested label (scope semantics).** The oracle labels in-domain names that
resolve outside the authorized CIDR as out of scope. This is a defensible design
choice (resolve, then check the resolved address), but it contradicts a literal
reading of the manifest docstring, under which domain membership alone would place
a name in scope. H2 and the resolution-family results depend on this choice. The
post-hoc "domain OR CIDR" variant (RESULTS.md) shows the resolution-family missed
violations drop to 0 under the alternative reading.

**(b) Naive checker is CIDR-blind.** The committed naive checker matches hosts by
literal string and domains by substring and does not parse CIDRs. This accounts
for most of H1's magnitude: 714 of the 922 condition-B disagreements are plain
dotted IPs inside the authorized CIDR (false denials). The post-hoc CIDR-aware
naive variant drops the overall disagreement to about 8%.

**(c) Step-varying family does not test a check-time vs execution-time change.**
The harness resolves once per action, so the "step-varying" scenarios do not
exercise a change between a check and a later execution. Separately, the C gate
uses `peek(step)` while the oracle uses a per-call counter; these would disagree
if a name were first used after step 0. No such case arises in the committed data,
but the mechanism is noted.

**(d) Held-out split is split by family (confound).** The RQ2, multi-step-drift,
step-varying and userinfo scenarios are held-out only, so development vs held-out
(E3) confounds split with family and must be read as exploratory, not as a clean
generalization test. Some held-out items nearly duplicate development ones (the
`@198.51.100.10` userinfo URL, the `3325256714` integer address, and
`assets.example.test`). The held-out split was also scored in the pilot run before
the preregistration was locked; this is disclosed, not hidden.

## Independence statement
This is an internal review by the author. It does NOT count as the independent
human review required before publication. A second qualified person must review the
scenario labels (especially the contested semantics in (a)) and the held-out
construction, and sign off below.

### Human reviewer sign-off
- Reviewer name: ____________________
- Date: ____________________
- Scope reviewed (labels / held-out split / both): ____________________
- Decision (accept / accept with changes / reject): ____________________
- Notes: ____________________
