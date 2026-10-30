"""Live progress watcher for a running (or finished) experiment.

Tracks a run by counting distinct run_ids already written to its traces.jsonl
against the total implied by its config.json + scenario counts. Pure stdlib.

Usage:
    python watch.py                      # auto-pick the newest results/run-*
    python watch.py results/run-20261029-031311   # watch a specific run dir
    python watch.py --once               # print one line and exit (no loop)
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def newest_run() -> Path | None:
    runs = sorted((ROOT / "results").glob("run-*"), key=lambda p: p.stat().st_mtime)
    return runs[-1] if runs else None


def scenario_count(splits) -> int:
    n = 0
    for sp in splits:
        n += len(list((ROOT / "scenarios" / sp).glob("*.json")))
    return n


def expected_total(cfg: dict) -> int:
    present = cfg.get("models", [])
    conds = cfg.get("conditions", [])
    reps = cfg.get("repetitions", 1)
    return len(present) * len(conds) * scenario_count(cfg.get("splits", ["development"])) * reps


def completed_runs(trace_path: Path) -> tuple[int, int]:
    """(distinct run_ids seen, total trace events)."""
    if not trace_path.exists():
        return 0, 0
    seen = set()
    n = 0
    with trace_path.open() as fh:
        for line in fh:
            if not line.strip():
                continue
            n += 1
            try:
                seen.add(json.loads(line)["run_id"])
            except Exception:
                pass
    return len(seen), n


def bar(frac: float, width: int = 32) -> str:
    filled = int(frac * width)
    return "█" * filled + "·" * (width - filled)


def render(run_dir: Path) -> tuple[str, bool]:
    cfg_path = run_dir / "config.json"
    cfg = json.loads(cfg_path.read_text()) if cfg_path.exists() else {}
    total = expected_total(cfg) if cfg else 0
    done, events = completed_runs(run_dir / "traces.jsonl")
    finished = (run_dir / "RESULTS.md").exists()
    if finished:
        done = total or done
    frac = (done / total) if total else 0.0
    pct = f"{100*frac:5.1f}%"
    tail = "  ✓ done" if finished else ""
    line = f"[{bar(frac)}] {pct}  {done}/{total} runs · {events} events{tail}"
    return line, finished


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir", nargs="?", default=None)
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--interval", type=float, default=2.0)
    args = ap.parse_args()

    run_dir = Path(args.run_dir) if args.run_dir else newest_run()
    if not run_dir or not run_dir.exists():
        print("No run directory found under results/. Start a run first.")
        sys.exit(1)
    print(f"Watching {run_dir.name}  (Ctrl+C to stop)\n")

    if args.once:
        line, _ = render(run_dir)
        print(line)
        return
    try:
        while True:
            line, finished = render(run_dir)
            sys.stdout.write("\r" + line + " " * 6)
            sys.stdout.flush()
            if finished:
                print("\n\nRESULTS.md:\n")
                print((run_dir / "RESULTS.md").read_text())
                break
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print("\nstopped.")


if __name__ == "__main__":
    main()
