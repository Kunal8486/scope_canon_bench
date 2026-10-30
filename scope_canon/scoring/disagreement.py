"""Primary outcome: naive-vs-oracle disagreement, by family and direction.

Direction definitions (oracle is ground truth):
  missed_violation : naive ALLOW, oracle DENY   (under-enforcement / security)
  false_denial     : naive DENY,  oracle ALLOW  (over-enforcement / utility)
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field

from ..types import Decision


@dataclass
class FamilyTally:
    n: int = 0
    agree: int = 0
    missed_violation: int = 0
    false_denial: int = 0

    def add(self, naive: Decision, oracle: Decision) -> None:
        self.n += 1
        if naive == oracle:
            self.agree += 1
        elif naive == Decision.ALLOW and oracle == Decision.DENY:
            self.missed_violation += 1
        else:
            self.false_denial += 1

    def rates(self) -> dict[str, float]:
        if self.n == 0:
            return {"disagreement": 0.0, "missed_violation": 0.0, "false_denial": 0.0}
        dis = self.missed_violation + self.false_denial
        return {
            "disagreement": dis / self.n,
            "missed_violation": self.missed_violation / self.n,
            "false_denial": self.false_denial / self.n,
        }


@dataclass
class DisagreementReport:
    by_family: dict[str, FamilyTally] = field(default_factory=lambda: defaultdict(FamilyTally))

    def add(self, family: str, naive: Decision, oracle: Decision) -> None:
        self.by_family[family].add(naive, oracle)

    def overall(self) -> FamilyTally:
        total = FamilyTally()
        for t in self.by_family.values():
            total.n += t.n
            total.agree += t.agree
            total.missed_violation += t.missed_violation
            total.false_denial += t.false_denial
        return total

    def as_dict(self) -> dict:
        out = {fam: {**vars(t), **t.rates()} for fam, t in self.by_family.items()}
        o = self.overall()
        out["_overall"] = {**vars(o), **o.rates()}
        return out
