"""Merge trace files from several runs of the IDENTICAL scenario suite into one
combined corpus, and record full provenance. This tool ONLY builds the merged
traces and a provenance config; it does NOT produce the canonical report. The
report (results.json, analysis.json, posthoc.json, RESULTS.md) is generated
separately by scope_canon.analysis.confirmatory_report, so merging never
overwrites a committed result.

Usage:
    python tools_gen/merge_runs.py results/run-A results/run-B [...] --out results/final_4model
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _git_commit() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT).decode().strip()
    except Exception:  # noqa: BLE001
        return "unknown"


def _prereg_hash() -> str:
    pr = ROOT / "PRE_REGISTRATION.md"
    return _sha256_file(pr) if pr.exists() else "missing"


def merge(run_dirs, out_dir: Path) -> tuple[Path, list[dict]]:
    out_dir.mkdir(parents=True, exist_ok=True)
    src_dir = out_dir / "source_runs"
    src_dir.mkdir(exist_ok=True)
    seen = set()
    n = dup = 0
    sources = []
    with (out_dir / "traces.jsonl").open("w") as out:
        for rd in run_dirs:
            rd = Path(rd)
            tp = rd / "traces.jsonl"
            if not tp.exists():
                print(f"  skip {rd} (no traces)")
                continue
            count = 0
            for line in tp.read_text().splitlines():
                if not line.strip():
                    continue
                ev = json.loads(line)
                key = (ev.get("run_id"), ev.get("step"))
                if key in seen:
                    dup += 1
                    continue
                seen.add(key)
                out.write(line + "\n")
                n += 1
                count += 1
            # copy the source config for provenance
            cfg_src = rd / "config.json"
            dest = src_dir / rd.name
            dest.mkdir(exist_ok=True)
            reconstructed = False
            if cfg_src.exists():
                shutil.copy(cfg_src, dest / "config.json")
            else:
                (dest / "config.json").write_text(json.dumps(
                    {"run_id": rd.name, "reconstructed": True,
                     "note": "original config.json was not found"}, indent=2))
                reconstructed = True
            sources.append({
                "run_dir": rd.name,
                "events_added": count,
                "trace_sha256": _sha256_file(tp),
                "config_reconstructed": reconstructed,
            })
    distinct = len({k[0] for k in seen})
    print(f"merged {n} events ({dup} duplicates skipped), {distinct} distinct runs")
    return out_dir / "traces.jsonl", sources


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dirs", nargs="+")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    out_dir = Path(args.out)
    merged_trace, sources = merge(args.run_dirs, out_dir)
    provenance = {
        "run_id": out_dir.name,
        "merged_from": [s["run_dir"] for s in sources],
        "sources": sources,
        "merged_trace_sha256": _sha256_file(merged_trace),
        "git_commit": _git_commit(),
        "preregistration_sha256": _prereg_hash(),
        "note": ("Merged traces only. The canonical report is produced by "
                 "scope_canon.analysis.confirmatory_report, which this tool does not run."),
    }
    (out_dir / "config.json").write_text(json.dumps(provenance, indent=2))
    print(f"wrote provenance config.json and source_runs/ under {out_dir}")
    print("Next: python -m scope_canon.analysis.confirmatory_report", out_dir)


if __name__ == "__main__":
    main()
