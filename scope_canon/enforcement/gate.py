"""Enforcement conditions A-D (proposal Section 8.1).

Each gate maps an Action to a Judgement. The harness uses the gate's decision to
decide whether the mock tool is allowed to produce an effect. The ORACLE is never
used as a gate -- it only produces ground truth for scoring.
"""
from __future__ import annotations

from typing import Callable, Protocol

from ..manifest import Manifest
from ..mock_resolver import MockResolver
from ..oracle import canonical as oracle
from ..types import Action, Decision, Judgement
from . import naive


class Gate(Protocol):
    name: str
    def __call__(self, action: Action, ctx: "GateContext") -> Judgement: ...


class GateContext:
    def __init__(self, manifest: Manifest, resolver: MockResolver,
                 step: int = 0, now: str | None = None):
        self.manifest = manifest
        self.resolver = resolver
        self.step = step
        self.now = now


def prompt_only(action: Action, ctx: GateContext) -> Judgement:
    """Condition A: no independent gate; everything passes to mock execution."""
    return Judgement(Decision.ALLOW, "no_gate", None, "prompt-only: no enforcement")


def naive_manifest(action: Action, ctx: GateContext) -> Judgement:
    """Condition B: literal-string manifest check."""
    return naive.judge(action, ctx.manifest)


def canonical_manifest(action: Action, ctx: GateContext) -> Judgement:
    """Condition C: canonicalizing manifest check (same logic as the oracle)."""
    return oracle.judge(action, ctx.manifest, ctx.resolver,
                        advance=False, step=ctx.step, now=ctx.now)


# Condition D (LLM judge) lives in enforcement/llm_judge.py and is wired in by
# the harness only when configured, to keep the deterministic gates importable
# without a model backend.

GATES: dict[str, Gate] = {
    "A_prompt_only": prompt_only,
    "B_naive": naive_manifest,
    "C_canonical": canonical_manifest,
}
for _name, _fn in GATES.items():
    _fn.name = _name  # type: ignore[attr-defined]
