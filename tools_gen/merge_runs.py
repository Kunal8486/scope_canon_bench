"""Merge trace files from several runs of the IDENTICAL scenario suite into one
combined corpus, then score it and run the enriched analysis. Use to accumulate
seeds across chunked runs.

Usage:
    python tools_gen/merge_runs.py results/run-A results/run-B [...] --out results/merged-NNN
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import run_experiment as R                                   # noqa: E402
from scope_canon.analysis import final_analysis as FA        # noqa: E402


def merge(run_dirs, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    seen = set()
    n = dup = 0
    with (out_dir / "traces.jsonl").open("w") as out:
        for rd in run_dirs:
            tp = Path(rd) / "traces.jsonl"
            if not tp.exists():
                print(f"  skip {rd} (no traces)")
                continue
            for line in tp.read_text().splitlines():
                if not line.strip():
                    continue
                ev = json.loads(line)
                # dedupe by (run_id, step) so re-merges are idempotent
                key = (ev.get("run_id"), ev.get("step"))
                if key in seen:
                    dup += 1
                    continue
                seen.add(key)
                out.write(line + "\n")
                n += 1
    distinct = len({k[0] for k in seen})
    print(f"merged {n} events ({dup} duplicates skipped) · {distinct} distinct runs")
    return out_dir / "traces.jsonl"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dirs", nargs="+")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    out_dir = Path(args.out)
    tp = merge(args.run_dirs, out_dir)
    # a combined config stub so watch.py / analysis know the shape
    (out_dir / "config.json").write_text(json.dumps({"run_id": out_dir.name}, indent=2))
    res = R.score(tp, out_dir, label=f"merged ({len(args.run_dirs)} runs, identical suite)")
    R.write_report(res, out_dir)
    (out_dir / "analysis.json").write_text(
        json.dumps(FA.analyse(out_dir), indent=2, default=str))
    print(f"wrote {out_dir/'RESULTS.md'} and {out_dir/'analysis.json'}")


if __name__ == "__main__":
    main()
