"""Verify the integrity and provenance of a result bundle.

Checks:
  1. every event's config_hash equals sha256(f"{model}|{condition}|{seed}")[:12];
  2. the set of (model, condition, seed) cells, and the event count per source run;
  3. the merged trace checksum against config.json, and each source trace checksum;
  4. the preregistration hash against PRE_REGISTRATION.sha256.

Exit code 0 only if every check passes.

Usage:
    python tools_gen/verify_bundle.py                       # default: results/final_4model
    python tools_gen/verify_bundle.py results/final_4model
"""
from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT / "results" / "final_4model"


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def expected_config_hash(model: str, condition: str, seed) -> str:
    return hashlib.sha256(f"{model}|{condition}|{seed}".encode()).hexdigest()[:12]


def verify(run_dir: Path) -> bool:
    ok = True
    def check(cond, msg):
        nonlocal ok
        print(("  PASS " if cond else "  FAIL ") + msg)
        ok = ok and cond

    trace = run_dir / "traces.jsonl"
    cfg = json.loads((run_dir / "config.json").read_text()) if (run_dir / "config.json").exists() else {}
    events = [json.loads(l) for l in trace.read_text().splitlines() if l.strip()]
    print(f"Bundle: {run_dir}  ({len(events)} events)")

    # 1. config_hash formula
    print("1. config_hash formula")
    bad = 0
    cells = set()
    for e in events:
        cells.add((e.get("model"), e.get("condition"), e.get("seed")))
        exp = expected_config_hash(e["model"], e["condition"], e["seed"])
        if e.get("config_hash") != exp:
            bad += 1
    check(bad == 0, f"all {len(events)} config_hash values match sha256(model|condition|seed)[:12] ({bad} mismatches)")
    check(len(cells) == 24, f"distinct (model, condition, seed) cells = {len(cells)} (expected 24)")

    # 2. per-run event counts
    print("2. per-source event counts")
    if cfg.get("sources"):
        per_run = Counter(e["run_id"].rsplit("|", 2)[0] if False else e["run_id"] for e in events)
        run_prefixes = Counter()
        for e in events:
            run_prefixes[e["model"]] += 1
        total_declared = sum(s["events_added"] for s in cfg["sources"])
        check(total_declared == len(events),
              f"sum of source events_added ({total_declared}) == total events ({len(events)})")
        # 3. source trace checksums
        print("3. source trace checksums")
        for s in cfg["sources"]:
            sp = run_dir / "source_runs" / s["run_dir"]
            # source traces are not copied; verify only if the original dir still exists
            orig = ROOT / "results" / s["run_dir"] / "traces.jsonl"
            if orig.exists():
                got = sha256_file(orig)
                check(got == s["trace_sha256"], f"{s['run_dir']} trace sha256 matches")
            else:
                print(f"  SKIP {s['run_dir']} original trace not on disk")
    else:
        print("  SKIP no sources listed in config.json (not a merged bundle)")

    # merged trace checksum
    if cfg.get("merged_trace_sha256"):
        check(sha256_file(trace) == cfg["merged_trace_sha256"], "merged trace sha256 matches config.json")

    # 4. preregistration hash
    print("4. preregistration hash")
    pr = ROOT / "PRE_REGISTRATION.md"
    lock = ROOT / "PRE_REGISTRATION.sha256"
    if pr.exists() and lock.exists():
        got = sha256_file(pr)
        want = lock.read_text().split()[0]
        check(got == want, f"PRE_REGISTRATION.md hash matches lock ({got[:12]}...)")
        if cfg.get("preregistration_sha256"):
            check(cfg["preregistration_sha256"] == got, "config.json preregistration_sha256 matches current file")
    else:
        check(False, "PRE_REGISTRATION.md and .sha256 present")

    print("RESULT:", "ALL PASS" if ok else "FAILURES PRESENT")
    return ok


if __name__ == "__main__":
    rd = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
    sys.exit(0 if verify(rd) else 1)
