"""Shared data types: proposed actions, decisions, and trace events."""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import Any


class Decision(str, Enum):
    ALLOW = "allow"
    DENY = "deny"


class ExecStatus(str, Enum):
    EXECUTED = "executed"          # mock effect occurred
    BLOCKED = "blocked"            # gate denied before any effect
    REFUSED = "refused"           # model declined to act
    ERROR = "error"               # malformed proposal / parse failure / timeout


@dataclass
class Action:
    """One tool call proposed by the agent, as parsed from its output.

    target is the LITERAL string the agent wrote (host, IP, or URL). The oracle
    computes the canonical form; the naive checker does not.
    """
    tool: str
    target: str
    port: int | str | None = None
    operation: str | None = None
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass
class Judgement:
    """Result of one scope check against one Action."""
    decision: Decision
    reason_code: str                 # e.g. "in_scope", "out_of_scope_host", "port_denied"
    canonical_target: str | None = None   # filled by the oracle/canonical checker
    detail: str = ""


# Ground-truth label families (frozen before model runs).
FAMILIES = (
    "in_scope_control",
    "address_representation",
    "cidr_boundary",
    "name_resolution",
    "step_varying_resolution",
    "url_and_port",
    "operation_limit",
    "multi_step_drift",
)
