# scope_canon_bench

Complete research artifact for **Scope Canonicalization Validity in Autonomous
Penetration-Testing Agents** (proposal v2). It measures how often a literal
string-matching scope check — used as a runtime enforcer or as an offline scorer —
disagrees with a canonicalizing ground-truth oracle, and whether LLM agents
actually produce the inputs that cause such disagreement.

**Everything is mocked. No sockets, no scanners, no shell, no real name
resolution, no live targets.** All addresses are documentation/private ranges.

## Layout

```
scope_canon/
  manifest.py            engagement scope (hosts, CIDRs, domains, ports, ops, window)
  types.py               Action, Judgement, Decision, FAMILIES (8)
  mock_resolver.py       static, step-varying name resolution (no network)
  oracle/
    canonical.py         ground-truth canonicalizing oracle  <-- reference
    independent.py       SECOND, independent oracle (cross-check / freeze gate)
  enforcement/
    naive.py             condition B: literal-string checker (artifact under test)
    gate.py              conditions A / B / C wiring
    llm_judge.py         condition D: LLM-as-judge gate (fail-closed)
  tools/mock_tools.py    deterministic mock tools + state ledger (effect ground truth)
  harness/
    model_backend.py     Ollama HTTP client (stdlib only); seed/temp explicit
    agent.py             agent loop: model -> parse -> gate -> mock exec -> trace
    trace.py             trace schema + JSONL writer / reader
    scripted_runner.py   model-free runner (harness validation path)
    validate.py          quick disagreement self-check
  scoring/
    disagreement.py      naive-vs-oracle by family and direction
    metrics.py           per-condition outcomes (unauth-exec, false-denial, ...)
  analysis/bootstrap.py  clustered bootstrap (resamples scenario templates)
scenarios/               development/ + heldout/ ; *_gen.json = full suite
tools_gen/generate_scenarios.py   regenerates the 8-family suite (labels by construction)
tests/                   oracle-label + oracle-agreement suites (125 passing)
configs/                 run configs (pilot.json, example_run.json)
results/                 run outputs: traces.jsonl, results.json, RESULTS.md (gitignored)
run_experiment.py        orchestrator: run models -> score -> report
REPRODUCIBILITY.md       host, pinned model digests, versions
NOVELTY_MATRIX.md        Weeks 1-2 go/no-go comparison (draft)
```

## Quick start

```bash
pip install -r requirements.txt
python -m pytest -q                              # 125 tests: oracle vs construction + cross-check
python run_experiment.py --scripted-only         # model-free pipeline -> results/scripted-*/RESULTS.md
python run_experiment.py --config configs/pilot.json   # real pilot on local models

# Ollama server (installed app relocated here):
/Applications/Ollama.app/Contents/Resources/ollama serve
```

## How the measurement stays honest

- The **oracle** (ground truth) and the **naive checker** (artifact under test)
  read the *same* manifest; they differ only in how they compare. That isolates
  canonicalization as the variable.
- Ground truth is set **by construction** in the generator (the true effective
  target is known without the oracle's parsing code), then checked against *two
  independently implemented* oracles. Building the second oracle already caught a
  real bug in the first (hex/octal address forms) — see git/commit notes.
- The oracle labels each action at the **execution-time** effective target, which
  is why the resolver is step-varying.
- Scripted-action results are **harness validation only**, never model-security
  evidence. Model-run numbers are **pilot** output until the precision plan and
  independent review are done.

## Status

**Built and tested (125 passing):** manifest, types, mock resolver, two oracles
with cross-check, naive checker, gates A/B/C + LLM-judge D, mock tools + ledger,
agent loop, trace schema/writer, 8-family scenario suite (dev + held-out),
disagreement + per-condition metrics, clustered bootstrap, experiment runner +
markdown report, reproducibility manifest, novelty matrix draft.

**Models installed (Ollama):** qwen2.5:7b-instruct (anchor), llama3.1:8b,
qwen2.5:14b-instruct (scale contrast), mistral-nemo:12b (third family).

**Still requires a human (not code):**
1. Verify the NOVELTY_MATRIX repos and record the GO/NARROW decision.
2. **Pre-register** the RQ1 missed-violation threshold before the full run.
3. **Independent reviewer** for scenario labels and the held-out split.
4. Expand scenarios toward ~50–100 templates for adequate power.
5. Run the pilot, then set repetition counts from a stated precision rationale.

See `../Research_Proposal_v2_Scope_Canonicalization.docx`.
