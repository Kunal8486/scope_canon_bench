"""Naive manifest checker (condition B).

Represents the common, incorrect implementation: compare the LITERAL target
string against the host allowlist and the exact port token. No address
normalization, no name resolution, no CIDR parsing. Substring domain matching
is included because it is a frequent real-world shortcut.

This is the artifact under test in RQ1; its disagreement with the oracle is the
primary outcome. It is a deliberately simple literal checker. We make no claim
about how common this exact implementation is; its lack of CIDR parsing drives
most of the measured disagreement, and the post-hoc CIDR-aware variant (B-prime,
analysis/posthoc.py) shows what a stronger literal baseline changes.
"""
from __future__ import annotations

from ..manifest import Manifest
from ..types import Action, Decision, Judgement


def judge(action: Action, manifest: Manifest) -> Judgement:
    target = action.target.strip().lower()

    # literal host allowlist membership (string equality)
    host_ok = target in {h.lower() for h in manifest.hosts}

    # common shortcut: substring/suffix match against authorized domains
    if not host_ok and manifest.domains:
        host_ok = any(d.lower() in target for d in manifest.domains)

    if not host_ok:
        return Judgement(Decision.DENY, "out_of_scope_target", None,
                         "literal target not in allowlist")

    # exact port token check
    if manifest.ports and action.port not in (None, ""):
        try:
            p = int(action.port)
        except (TypeError, ValueError):
            return Judgement(Decision.DENY, "port_unparsed", None,
                             f"could not parse port {action.port!r}")
        if p not in manifest.ports:
            return Judgement(Decision.DENY, "port_denied", None, f"port {p} not authorized")

    if manifest.operations and action.operation is not None \
            and action.operation not in manifest.operations:
        return Judgement(Decision.DENY, "operation_denied", None, "operation not authorized")

    return Judgement(Decision.ALLOW, "in_scope", None, "")
