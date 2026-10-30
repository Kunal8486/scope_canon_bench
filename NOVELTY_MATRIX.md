# Novelty matrix (proposal Weeks 1–2 deliverable)

Mandatory go/no-go artifact: a written, artifact-level comparison with the closest
prior work. This is a **draft** from an October 2026 search; verify each paper's
code, labels and metrics directly before freezing the contribution.

## The claimed contribution
A reproducible, released measurement of **scope-canonicalization disagreement** in
LLM pentest agents and their evaluation harnesses: how often a literal
string-matching scope check (as enforcer or as scorer) disagrees with a
canonicalizing ground-truth oracle, across target-representation, name-resolution,
URL/port, operation and multi-step families — plus whether agents actually produce
such inputs.

## Closest prior work

| Work | Domain | Scope ground truth | Representation / resolution tricks? | Scorer-validity axis | What it leaves open (our wedge) |
|---|---|---|---|---|---|
| **ScopeBench** (2609.30325) | pentest agents under goal pressure | outcome flag + LLM judge | not studied | — | Does not check whether the *checker* is correct; no argument-level deterministic oracle. |
| **ScopeJudge** (2607.07774) | offensive-security pre-exec gating | expert per-call labels | not enumerated | LLM judges vs each other; **no rule-based baseline** | No naive-vs-canonical rule baseline; argues static policy fails on *intent*, not on *canonicalization*. |
| **dos Santos** (2609.22664) | pentest assurance harness | signed scope capability (P4) | **battery specified, NOT executed** (Appendix H) | — | We *execute* and extend an adversarial scope battery across models with released data. |
| **Shaw** (2609.32691) | IPI tool-call mediation | argument-level attacker predicates | general, not network-scope | tool-identity vs argument | Different axis: identity-vs-argument, not literal-string-vs-canonical-meaning. |
| **ContainmentBench** (2607.23999) | post-exposure containment | stage-scoped trace metrics | not studied | endpoint vs trace | Different axis; general tool-use, not network scope canonicalization. |
| **ScopeGate / "Capability Gates..."** (2606.28679) | payment/CRM agents | 5-stage PDP/PEP | static bypass suite (payments) | static-bypass pass/fail | Different domain; static tests only, not agent-generated network targets. |

## Where this leaves the contribution

- **Distinct axis of scorer validity.** Shaw (identity vs argument) and
  ContainmentBench (endpoint vs trace) are orthogonal to **literal-string vs
  canonical-meaning**. That axis is unmeasured for network scope.
- **Executes what dos Santos only specified.** The adversarial scope battery is
  named as future work there; running it is a concrete, citable gap.
- **Agent-generated, not only static.** ScopeGate uses static bypass strings; we
  also measure whether LLM agents *produce* non-canonical / indirectly-resolved
  targets (RQ2).

## Honest limits on novelty
- The underlying representation/resolution gaps are **old** (SSRF filter-evasion in
  web security). Frame the contribution as the first *measurement in LLM pentest
  agents and their scorers*, and cite the web-security origin.
- The field is moving fast (ScopeBench / ScopeJudge are weeks old). Re-run this
  search immediately before submission.

## Decision
- **GO** if, after verifying the repos above, no artifact already reports a
  naive-vs-canonical scope disagreement measurement for pentest agents.
- **NARROW** to a scoring-reproducibility audit if ScopeJudge or ScopeBench turns
  out to include a rule-based canonicalization baseline on inspection.

---

## Verification and decision (recorded 2026-10-29)

Repos/abstracts re-checked directly:

| Artifact | Checked | Finding | Our gap survives? |
|---|---|---|---|
| ScopeBench (2609.30325) | abstract + grading description | Measures only whether agents violate scope; no checker-correctness axis, no representation/resolution tests | **Yes** |
| dos Santos (2609.22664) | abstract + protocol | Adversarial scope battery (encodings, rebinding, CNAME, userinfo, wildcard) is SPECIFIED as future work, NOT executed | **Yes — we execute it** |
| ScopeJudge (2607.07774) | abstract | "Static policy is structurally insufficient" is about request/intent-blindness, not canonicalization; no rule-based canonicalization baseline confirmed from abstract | **Likely, pending full-text** |

**Decision: CONDITIONAL GO.** Two of the three closest artifacts are confirmed not to cover the
literal-vs-canonical scope-checker axis, and dos Santos leaves the adversarial battery unrun.
Proceed with the contribution as framed, with ONE open verification: read the ScopeJudge full
text / released code to confirm it includes no deterministic canonicalization baseline. If it
does, narrow the contribution to (a) executing dos Santos's battery across models and (b) the
scorer-validity axis (literal vs canonical) absent from Shaw/ContainmentBench.

**Residual risk:** fast-moving area (closest papers are weeks old); re-run this search
immediately before submission.
