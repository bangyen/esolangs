"""Load formula checks from validated language-owned evidence."""

from __future__ import annotations

from checks.certification.resource_evidence import Formula, resource_bounds
from esolangs.registry import LANGUAGES

Exact = bool | frozenset[int]


def exact_at(exact: Exact, n: int) -> bool:
    """Whether some table must reach the formula at ``n``."""
    return n in exact if isinstance(exact, frozenset) else exact


def ledger_formulas(column: str) -> dict[str, tuple[Formula, Exact, tuple[int, ...]]]:
    """Return each explicit formula, exactness rule and unchanged probe arities."""
    return {
        name: (bound.formula, bound.exact, bound.arities)
        for name, language in LANGUAGES.items()
        if language.backend is not None
        if (bound := resource_bounds(name).get(column)) is not None
    }


class Reach:
    """Whether the largest claim seen was attained.

    A formula with per-program terms is met by an easy table long before the
    worst one, so a table meeting a smaller claim than another's proves nothing.
    """

    def __init__(self) -> None:
        self.claim = -1
        self.attained = False

    def see(self, actual: int, claim: int) -> None:
        """Record one table's measured value and its claim."""
        if claim > self.claim:
            self.claim, self.attained = claim, False
        self.attained |= actual == claim == self.claim
