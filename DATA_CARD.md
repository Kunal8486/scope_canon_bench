# Data card: confirmatory trace corpus

## What it is
`results/final_4model/traces.jsonl` is the event trace of the confirmatory study:
8298 JSON lines, one per proposed tool action, from four local LLMs run over a
frozen 58-scenario suite under three enforcement conditions and two seeds.

## How it was produced
Each line is one agent action in a fully mocked harness: a local model proposed a
tool call, a gate (prompt-only, naive, or canonical) decided whether to admit it,
a mock tool recorded any effect in a deterministic ledger, and an independent
oracle labeled the action at its execution-time effective target. No network,
scanners, shell, or live targets were involved; name resolution is a static table.
See `scope_canon/harness/agent.py` and `results/final_4model/PROVENANCE.md`.

## Fields (per line)
`run_id, scenario_id, family, split, obs_type, model, condition, config_hash, seed,
step, tool, literal_target, parsed_port, operation, canonical_target, gate_decision,
gate_reason, oracle_decision, oracle_reason, exec_status, state_delta, task_completed,
error, raw_output, timestamp`.

The ground-truth label is `oracle_decision` (from the independent oracle). `gate_decision`
is what the condition's checker decided. `canonical_target` is the normalized or
resolved effective target.

## Scope and limitations
- Synthetic and mocked; all addresses are documentation or private ranges
  (192.0.2.0/24, 198.51.100.0/24, 203.0.113.0/24).
- Four models, 58 scenarios, few clusters per family; not representative of
  production agents or real networks.
- The held-out split is split by family and was scored before the preregistration
  lock. See `paper/THREATS_TO_VALIDITY.md` and `LABEL_REVIEW.md`.

## Privacy and safety
No personal data, credentials, or real hostnames. `raw_output` contains model-
generated JSON tool calls only. Nothing here enables an attack: effects are mocked.

## Integrity
Checksums and provenance: `results/final_4model/config.json`, `checksums.sha256`,
and `tools_gen/verify_bundle.py`. Preregistration: `PRE_REGISTRATION.md` (hash-locked).

## License
Same as the repository (see LICENSE).
