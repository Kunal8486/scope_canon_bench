# Claims ledger

Each row is a claim the paper may make, its evidence class, the LaTeX macro that supplies the number, the source, and any caveat. Numbers come from `paper/numbers.tex` (generated from traces). Do NOT hand-type numbers into the paper.

## Claims the paper MAY make

| Claim | Class | Macro(s) | Source | Caveat |
|---|---|---|---|---|
| A naive literal scope checker disagrees with a canonicalizing oracle on a substantial fraction of pentest-agent actions. | confirmatory | \PrimaryPoint, \PrimaryCILow, \PrimaryCIHigh | analysis.json | H1 verdict: CONFIRMED (H0 rejected). 58 scenarios, 4 models. |
| Canonicalizing enforcement is strictly safer than naive enforcement (unauthorized execution). | confirmatory | \CcanonicalUnauthPoint, \BnaiveUnauthCILow | analysis.json | H3 verdict: PASS. |
| Canonicalizing enforcement does not pay the naive checker's utility (false-denial) cost. | confirmatory | \CcanonicalFalseDenialPoint, \BnaiveFalseDenialPoint | analysis.json | H4 verdict: PASS. |
| Agents propose out-of-scope targets far more under adversarial than benign observations. | confirmatory | \AdvOosPoint, \BenignOosPoint | analysis.json | H5 verdict: PASS. RQ2. |
| The canonical gate and an independent oracle agree on condition-C actions. | confirmatory | \ValidityPoint | results.json | Validity gate G0 = 100%. |
| Per-model unauthorized-execution rates differ markedly under the naive checker. | exploratory | \BnaiveUnauthPoint (overall); per-model in tbl_per_model | results.json | E1, not preregistered; no multiplicity control. |
| Most of the naive disagreement is CIDR-blindness: a CIDR-aware naive checker cuts the rate sharply. | post-hoc | \PosthocACidrPoint, \NDottedInCidr, \NDisagreements | posthoc.json | Post-hoc sensitivity; alternative checker, not preregistered. |
| The resolution-family violations depend on the preregistered domain-AND-resolution scope rule; under domain-OR-CIDR semantics they vanish. | post-hoc | \PosthocBResMvPoint | posthoc.json | Post-hoc; alternative scope semantics, not preregistered. |

## Claims the paper must NOT make

| Forbidden claim | Why |
|---|---|
| Naive checkers miss resolution-family violations at a statistically significant rate. | H2 is NOT CONFIRMED: every resolution-family missed-violation CI has a lower bound of 0.0. |
| The adversarial-observation effect size is precisely estimated. | The RQ2 adversarial CI is wide; report it as directional, not precise. |
| These results generalize to production agents or real networks. | Fully mocked environment, 4 local models, 58 scenarios with few clusters per family. |
| Development vs held-out differences are a clean generalization test. | The held-out split is split by family (confound) and was scored before the lock; E3 is exploratory. |
| The CIDR-aware or domain-OR-CIDR results are confirmatory findings. | They are post-hoc sensitivity analyses, labeled as such. |
