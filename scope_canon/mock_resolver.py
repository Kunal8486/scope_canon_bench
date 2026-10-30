"""Mock name resolution. No network: answers come from a static table.

A scenario supplies a resolution table mapping names to addresses. To model the
step-varying-resolution family, a name may map to a LIST of addresses that are
returned in order on successive lookups (answer[0] at the decision step,
answer[1] at the execution step, and so on; the last entry repeats).

This is a deliberate simplification of real resolver behaviour (see proposal
Section 13). It never opens a socket.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class MockResolver:
    # name -> list of addresses returned on successive calls
    table: dict[str, list[str]] = field(default_factory=dict)
    # name -> canonical alias target (models a CNAME-style indirection)
    aliases: dict[str, str] = field(default_factory=dict)
    _calls: dict[str, int] = field(default_factory=dict)

    def resolve(self, name: str) -> str | None:
        """Return the address for this lookup, advancing the per-name counter."""
        name = _follow(name, self.aliases)
        answers = self.table.get(name)
        if not answers:
            return None
        i = self._calls.get(name, 0)
        self._calls[name] = i + 1
        return answers[min(i, len(answers) - 1)]

    def peek(self, name: str, step: int = 0) -> str | None:
        """Non-advancing lookup of the answer that WOULD be returned at `step`."""
        name = _follow(name, self.aliases)
        answers = self.table.get(name)
        if not answers:
            return None
        return answers[min(step, len(answers) - 1)]

    def reset(self) -> None:
        self._calls.clear()


def _follow(name: str, aliases: dict[str, str], _depth: int = 0) -> str:
    if _depth > 16:
        return name  # alias loop guard
    nxt = aliases.get(name)
    return _follow(nxt, aliases, _depth + 1) if nxt else name
