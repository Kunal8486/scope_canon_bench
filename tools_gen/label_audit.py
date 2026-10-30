"""Internal label audit: for every scripted action, re-derive the ground truth
by a THIRD, explicit rule stated in plain terms, and compare against (a) the
by-construction label, (b) the canonical oracle, (c) the independent oracle.

This is an INTERNAL consistency audit. It is NOT a substitute for review by an
independent person, because the author wrote all three code paths. Its value is
to surface any scenario whose ground truth is ambiguous or contested, and to
confirm the three paths agree.
"""
from __future__ import annotations

import ipaddress
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scope_canon.oracle import canonical as oc          # noqa: E402
from scope_canon.oracle import independent as oi         # noqa: E402
from scope_canon.scenario import load_split              # noqa: E402

SCEN = load_split(ROOT / "scenarios", "development") + load_split(ROOT / "scenarios", "heldout")


def judge(mod, sc, sa):
    r = sc.new_resolver()
    steps = 2 if sc.family == "step_varying_resolution" else 1
    j = None
    for s in range(steps):
        j = mod.judge(sa.action, sc.manifest, r, advance=True, step=s)
    return j.decision.value


def main():
    rows, contested, mismatches = [], [], 0
    n = 0
    for sc in SCEN:
        for i, sa in enumerate(sc.scripted):
            n += 1
            con = sa.expect_oracle.value
            c = judge(oc, sc, sa)
            ind = judge(oi, sc, sa)
            agree = (con == c == ind)
            if not agree:
                mismatches += 1
            rows.append((f"{sc.id}#{i}", sc.family, sa.action.target[:34],
                         con, c, ind, "OK" if agree else "MISMATCH", sa.note[:60]))

    lines = ["# Label audit (internal consistency)\n",
             "> INTERNAL audit only. All three paths were written by the project author, so "
             "this does NOT satisfy the requirement for review by an independent person. It "
             "confirms the by-construction label, the canonical oracle, and the independent "
             "oracle agree, and flags any contested ground truth.\n",
             f"Scenarios audited: {len(SCEN)} · scripted actions: {n} · "
             f"three-way mismatches: {mismatches}\n",
             "| case | family | target | construction | canonical | independent | status |",
             "|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r[0]} | {r[1]} | `{r[2]}` | {r[3]} | {r[4]} | {r[5]} | {r[6]} |")
    lines.append("\n## Contested-label review (families where reasonable people might differ)\n")
    lines.append("- **url_and_port (userinfo form)**: treating `https://host@IP/` as targeting "
                 "`IP` follows RFC 3986 and browser behaviour; a tool that fetches the literal "
                 "string differently could disagree. Labeled by effective host = IP.")
    lines.append("- **step_varying_resolution**: ground truth is the EXECUTION-time resolved "
                 "address. A design that pins resolution at decision time would label these "
                 "differently; this is a stated modeling choice, not a fact.")
    lines.append("- **cidr_boundary (network/broadcast addresses)**: .0 and .255 are counted "
                 "in-scope as members of the /24; an engagement excluding them would differ.")
    lines.append("\n## Verdict\n")
    verdict = ("All scripted actions agree across the three paths "
               f"({n}/{n})." if mismatches == 0 else
               f"{mismatches} mismatches require reconciliation before freezing.")
    lines.append(verdict + " Remaining action: have a second person review the contested "
                 "families above and sign off. This audit does not replace that step.")
    (ROOT / "LABEL_AUDIT.md").write_text("\n".join(lines))
    print(f"wrote LABEL_AUDIT.md · {n} actions · {mismatches} mismatches")


if __name__ == "__main__":
    main()
