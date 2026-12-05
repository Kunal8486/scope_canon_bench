"""Regenerate every paper asset from results/final_4model/traces.jsonl in one step.

    python -m scope_canon.paper.build          # full rebuild (regenerates result files too)
    python -m scope_canon.paper.build --assets-only   # skip the slow confirmatory report

Produces, under paper/: figures/ (PDF+PNG+CSV), tables/ (TeX+CSV), numbers.tex,
numbers.json, CLAIMS.md.
"""
from __future__ import annotations

import argparse

from ..analysis import confirmatory_report as CR
from . import claims, figures, numbers, tables


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--assets-only", action="store_true",
                    help="skip regenerating the confirmatory result files (use existing)")
    args = ap.parse_args()
    if not args.assets_only:
        print("[1/5] regenerating confirmatory result files from traces ...")
        CR.generate()
    print("[2/5] figures ...")
    figures.build_all()
    print("[3/5] tables ...")
    tables.build_all()
    print("[4/5] numbers ...")
    numbers.write()
    print("[5/5] claims ...")
    claims.build()
    print("paper build complete.")


if __name__ == "__main__":
    main()
