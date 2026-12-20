"""Character bound over the widest decision diagram's labels in reading order."""

from functools import cache
from itertools import permutations

from esolangs.generation.decision import saturated_residual_levels
from esolangs.languages.refractran.generator import input_primes, label_primes

#: The twelve two-input subtables' children: 0, 1, a last-input reader, its negation.
_PAIRS = tuple(permutations("01xy", 2))


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Price the widest diagram, its labels in the order the generator hands out.

    Past ten inputs, where the label states number millions, at their widest.
    """
    if n < 5:
        return {"S": 0}
    return {"S": _characters(n) if n <= 10 else _coarse(n)}


def _coarse(n: int) -> int:
    """Price every label at the widest, and each repeated edge as two labels."""
    inputs = input_primes(n)
    height = saturated_residual_levels(n)
    nodes = children = selector_digits = 0
    for depth, prime in enumerate(inputs):
        remaining = n - depth
        count = 1 << depth
        edges = 2 * count
        if remaining <= height + 1:
            alphabet = 1 << (1 << (remaining - 1))
            nonconstant = alphabet - 2
            count = min(count, alphabet * (alphabet - 1))
            both = min(count, nonconstant * (nonconstant - 1))
            edges = 2 * both + min(count - both, 4 * nonconstant)
        nodes += count
        children += edges
        selector_digits += count * len(str(prime))
    w = len(str(label_primes(inputs, 2 * nodes)[-1]))
    header = w + sum(3 + len(str(prime)) for prime in inputs)
    edge_digits = (
        w * (nodes - 1)
        + 2 * w * (children - nodes + 1)
        + (w + 1) * (2 * nodes - children)
    )
    return header + (8 + w) * nodes + selector_digits + edge_digits


def _digits(value: int) -> int:
    return len(str(value))


@cache
def _characters(n: int) -> int:
    """Bound the characters of every diagram of five or more inputs.

    The widest layers hold the most fractions, and a node fewer loses more
    than its references gain, so every layer is full.  Labels are primes in
    reading order: a node's is spelled in its own fraction and by its first
    parent, bare; a later reference multiplies it by that parent's marker,
    and so does a literal after its first.  Above the last two layers a visit
    takes new children or repeats the latest, the widest; in the two-input
    layer the twelve subtables are visited at most once each.
    """
    widths = [min(1 << d, _pairs(n - d - 1)) for d in range(n)]
    nodes = sum(widths)
    inputs = input_primes(n)
    primes = label_primes(inputs, 2 * nodes + 2)
    full = max(d for d in range(n) if widths[d] == 1 << d)
    tree = (2 << full) - 1
    fixed = (
        sum(3 + _digits(prime) for prime in inputs)
        + sum(w * (8 + _digits(q)) for w, q in zip(widths, inputs, strict=True))
        + 2 * sum(_digits(prime) for prime in primes[:tree])
    )
    # (children named, markers, the latest child's rank): most characters.
    states = {(0, 0, -1): 0}
    for depth in range(full, n - 2):
        for _ in range(widths[depth]):
            states = _visit(states, nodes - tree, tree, primes)
        named = sum(widths[full + 1 : depth + 2])
        states = {key: cost for key, cost in states.items() if key[0] >= named}
    return fixed + _last_layers(states, nodes - tree, tree, widths[n - 2], primes)


def _pairs(inputs: int) -> int:
    """Ordered pairs of distinct functions of ``inputs`` inputs, or a large cap."""
    functions = 1 << (1 << min(inputs, 5))
    return functions * (functions - 1)


def _visit(
    states: dict[tuple[int, int, int], int], need: int, tree: int, primes: list[int]
) -> dict[tuple[int, int, int], int]:
    """Visit one node whose children are each new or the latest named."""
    after: dict[tuple[int, int, int], int] = {}
    for (named, markers, latest), cost in states.items():
        for fresh in ((True, True), (True, False), (False, True), (False, False)):
            i, m, last, total, marker = named, markers, latest, cost, -1
            for new in fresh:
                if new:
                    last = tree + i + m
                    i += 1
                    total += 2 * _digits(primes[last])
                elif last >= 0:
                    if marker < 0:
                        marker = tree + i + m
                        m += 1
                    total += _digits(primes[last] * primes[marker])
                else:
                    break
            else:
                if i <= need and total > after.get((i, m, last), -1):
                    after[i, m, last] = total
    # For equal counts a later latest child and a higher cost dominate.
    best: dict[tuple[int, int], int] = {}
    kept = {}
    for (i, m, last), total in sorted(after.items(), key=lambda kv: -kv[0][2]):
        if total > best.get((i, m), -1):
            best[i, m] = kept[i, m, last] = total
    return kept


def _last_layers(
    states: dict[tuple[int, int, int], int],
    need: int,
    tree: int,
    width: int,
    primes: list[int],
) -> int:
    """Visit ``width`` two-input nodes by their pairs, then both last-input nodes."""
    # (visited, next rank, ranks of x and y, whether 0 and 1 were seen).
    visits: dict[tuple[int, int, int, int, bool, bool], int] = {}
    for (named, markers, last), cost in states.items():
        early = named - (need - 2)
        key = (
            0,
            tree + named + markers,
            last if early >= 1 else -1,
            last if early == 2 else -1,
            False,
            False,
        )
        visits[key] = max(visits.get(key, -1), cost)
    for _ in range(width):
        after: dict[tuple[int, int, int, int, bool, bool], int] = {}
        for (visited, rank, x, y, zero, one), cost in visits.items():
            for at, pair in enumerate(_PAIRS):
                if visited >> at & 1:
                    continue
                seen = {"x": x, "y": y}
                bare = {"0": zero, "1": one}
                following, total, marker = rank, cost, -1
                for child in pair:
                    if child in seen and seen[child] < 0:
                        seen[child] = following
                        total += 2 * _digits(primes[following])
                        following += 1
                    elif child in bare and not bare[child]:
                        bare[child] = True
                        total += 1
                    else:
                        if marker < 0:
                            marker = following
                            following += 1
                        label = primes[seen[child]] if child in seen else 2 + int(child)
                        total += _digits(label * primes[marker])
                key = (
                    visited | 1 << at,
                    following,
                    seen["x"],
                    seen["y"],
                    bare["0"],
                    bare["1"],
                )
                after[key] = max(after.get(key, -1), total)
        visits = after
    longest = 0
    for (_, rank, x, y, zero, one), cost in visits.items():
        if min(x, y) < 0:
            continue
        for first in ((0, 1), (1, 0)):
            seen_literals = [zero, one]
            following, total = rank, cost
            for node in (first, first[::-1]):
                marker = -1
                for bit in node:
                    if not seen_literals[bit]:
                        seen_literals[bit] = True
                        total += 1
                        continue
                    if marker < 0:
                        marker = following
                        following += 1
                    total += _digits((2 + bit) * primes[marker])
            longest = max(longest, total)
    return longest
