"""Replay the five- through eighteen-input Bruijndejx source maxima."""

from collections import Counter
from functools import cache
from itertools import combinations

from esolangs.languages.bruijndejx.generator import (
    _BRANCH,
    _FIRST,
    _IGNORE,
    _REST,
    _name_length,
    bruijndejx,
)
from esolangs.languages.bruijndejx.tests.resource_witnesses import resource_tables


@cache
def _four_rows(count: int) -> dict[int, int]:
    """Price every support of four-row residuals, grouped by names already issued."""
    limits: dict[int, int] = {}
    for masks in combinations(range(16), count):
        parents = Counter(child for m in masks for child in {m >> 2, m & 3})
        # A leaf costs three chars. A two-row body adds two to one or
        # two leaves. Each four-row body contributes its own two-char operator.
        cost = len(_IGNORE) + len(_BRANCH) + 2 * count
        names = 0
        for child, degree in parents.items():
            cost += 5 if child in (0, 3) else 8
            if degree >= 2:
                names += 1
                cost += 2 * degree + 3
        limits[names] = max(limits.get(names, 0), cost)
    return limits


def _upper(n: int) -> int:
    # At depth d the cumulative names are <= 2**d minus its node count:
    # issuing a name consumes an edge beyond one per child. At the next
    # depth at most one name per parent can be added. Through sixteen-row
    # blocks this gives <= 2**(n-5) names; smaller blocks add <= 276.
    assert _name_length((1 << (n - 5)) + 256 + 16 + 4) <= 3

    @cache
    def layer(parents: int, depth: int) -> dict[int, int]:
        if depth == n - 2:
            return _four_rows(parents)
        limit = min(2 * parents, 1 << (depth + 1))
        if depth == n - 3:
            limit = min(limit, 16)
        elif depth == n - 4:
            limit = min(limit, 256)
        bounds: dict[int, int] = {}
        for children in range(1, limit + 1):
            if children * children < parents:
                continue
            # Each distinct ordered pair contributes one edge plus a second
            # if unequal. There are only c(c-1) unequal pairs.
            edges = parents + min(parents, children * (children - 1))
            if edges < children:
                continue
            shared = min(children, edges - children)
            for issued, lower_cost in layer(children, depth + 1).items():
                # Unnamed children have one edge each. With one-char names
                # the remaining edges cost two and each declaration costs three.
                # Both this charge and the long-name surcharge grow with the
                # number shared, so the largest feasible count bounds the layer.
                cost = lower_cost + 2 * parents + 2 * (edges - children) + 5 * shared
                for threshold in (len(_FIRST), len(_FIRST) * (1 + len(_REST))):
                    long_names = min(shared, max(0, issued + shared - threshold))
                    if not long_names:
                        break
                    # Each extra character costs once at declaration and per use.
                    # Other shared children take at least two edges apiece.
                    uses = min(
                        long_names * parents,
                        edges - (children - shared) - 2 * (shared - long_names),
                    )
                    cost += long_names + uses
                names = issued + shared
                bounds[names] = max(bounds.get(names, 0), cost)
        # More names already issued can only increase costs at later layers.
        frontier = {}
        best = -1
        for names in sorted(bounds, reverse=True):
            if bounds[names] > best:
                best = bounds[names]
                frontier[names] = best
        return frontier

    # The default generator selects the shorter of shared and inline source.
    return max(layer(1, 0).values())


def verify() -> None:
    """Compare the shared upper bounds with the actual winners of the race."""
    for n in range(5, 19):
        (table,) = resource_tables(n)
        assert len(bruijndejx(table)) == _upper(n)


if __name__ == "__main__":
    verify()
