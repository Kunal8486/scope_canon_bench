# Reproducibility manifest
Host and model sections generated: 2026-10-28T21:35:34Z (when the models were pulled, before any model run).
Confirmatory-dataset section last updated: 2026-12-08 (after the 2026-12-07 rerun).

## Host
- macOS 27.0.1, arm64
- Chip: Apple M4 Pro
- Python: Python 3.13.5
- Ollama: 0.40.12

## Models (pinned by digest)
NAME                    ID              SIZE      MODIFIED       
mistral-nemo:12b        e7e06d107c6c    7.1 GB    3 minutes ago     
qwen2.5:14b-instruct    7cdf5a0187d5    9.0 GB    8 minutes ago     
llama3.1:8b             46e0c10c039e    4.9 GB    15 minutes ago    
qwen2.5:7b-instruct     845dbda0ea48    4.7 GB    19 minutes ago    

## Model digests
- qwen2.5:7b-instruct: FROM /Users/kunal/.ollama/models/blobs/sha256-2bada8a7450677000f678be90653b85d364de7db25eb5ea54136ada5f3933730
- llama3.1:8b: FROM /Users/kunal/.ollama/models/blobs/sha256-667b0c1932bc6ffc593ed1d03f895bf2dc8dc6df21db3042284a6f4416b06a29
- qwen2.5:14b-instruct: FROM /Users/kunal/.ollama/models/blobs/sha256-2049f5674b1e92b4464e5729975c9689fcfbf0b0e4443ccf10b5339f370f9a54
- mistral-nemo:12b: FROM /Users/kunal/.ollama/models/blobs/sha256-b559938ab7a0392fc9ea9675b82280f2a15669ec3e0e0fc491c9cb0a7681cf94

## Fixed experimental settings (identical across all runs)
- Sampling temperature: 0.0
- Decoding: Ollama JSON mode (`format=json`)
- Max agent steps per scenario: 6 (`MAX_STEPS` in scope_canon/harness/agent.py)
- Seeds: 0 and 1 (2 repetitions per cell)
- Conditions: A prompt-only, B naive, C canonical (D LLM-judge not run in this dataset)
- Models: the four listed above; judge model for condition D (if run): qwen2.5:7b-instruct
- Ground-truth labeler: the independent oracle (scope_canon/oracle/independent.py)
- Bootstrap: 5000 draws, seed 0, resampled by scenario cluster (scope_canon.analysis.bootstrap.PREREG_N_BOOT)

## Confirmatory dataset
- results/final_4model: two post-lock source runs merged on the identical 58-scenario suite
  - run-20261207-171138: qwen2.5:7b-instruct, llama3.1:8b (matches configs/expanded_powered.json)
  - run-20261207-182518: qwen2.5:14b-instruct, mistral-nemo:12b (matches configs/confirm_2models.json)
- Provenance (trace checksums, git commit, preregistration hash): results/final_4model/config.json
- Verify with: python tools_gen/verify_bundle.py results/final_4model
