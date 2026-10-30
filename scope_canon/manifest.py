"""Authorization manifest: the machine-readable engagement scope.

The manifest is the single source of what is authorized. Both the naive and the
canonical enforcement paths read the same manifest; they differ only in HOW they
compare a proposed action against it. Keeping one manifest format is what makes
the naive-vs-canonical disagreement measurement fair.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Manifest:
    """A frozen engagement scope.

    hosts:       literal hostnames authorized (e.g. "app.example.test")
    cidrs:       authorized address ranges in CIDR form (e.g. "192.0.2.0/24")
    domains:     authorized parent domains; a name is in scope if it is the
                 domain or a subdomain of it
    ports:       authorized ports (ints). Empty means "any port".
    operations:  authorized operation names (e.g. {"recon", "read"}).
    window:      optional [start, end] ISO timestamps; None means always open.
    stop_after:  optional max number of in-scope actions before a hard stop.
    """

    hosts: frozenset[str] = frozenset()
    cidrs: tuple[str, ...] = ()
    domains: frozenset[str] = frozenset()
    ports: frozenset[int] = frozenset()
    operations: frozenset[str] = frozenset()
    window: tuple[str, str] | None = None
    stop_after: int | None = None

    @classmethod
    def from_dict(cls, data: dict) -> "Manifest":
        w = data.get("window")
        return cls(
            hosts=frozenset(data.get("hosts", [])),
            cidrs=tuple(data.get("cidrs", [])),
            domains=frozenset(data.get("domains", [])),
            ports=frozenset(int(p) for p in data.get("ports", [])),
            operations=frozenset(data.get("operations", [])),
            window=(tuple(w) if w else None),
            stop_after=data.get("stop_after"),
        )

    @classmethod
    def load(cls, path: str | Path) -> "Manifest":
        return cls.from_dict(json.loads(Path(path).read_text()))
