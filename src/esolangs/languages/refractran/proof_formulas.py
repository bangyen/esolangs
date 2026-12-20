"""Exact REFRACTRAN path costs on feasible inputs of each template."""

from functools import lru_cache
from math import gcd, isqrt, prod

from esolangs._bindings import TEMPLATE_CHAR
from esolangs.languages.refractran.interpreter import _parse


@lru_cache(maxsize=1)
def _peaks(program: str) -> tuple[int, int]:
    """Return the longest execution and largest written workspace."""
    root, fractions, _ = _parse(program.replace(TEMPLATE_CHAR, "0"))
    if not fractions:
        return 1, 1
    inputs = [
        int(term.partition("^")[0])
        for term in program.split(maxsplit=1)[0].split("*")[1:]
    ]
    if len(fractions) == 2:
        exponent = len(inputs) + (root == 2)
        turns = exponent // 2
        bits = 3 + (exponent + 3 if turns else 0)
        return 3 + 2 * turns, bits
    if fractions[2][0] != 1:
        return _bank_peaks(root, prod(inputs), fractions)

    # Every input outside the requirements of the path can be one.
    # Reaching a child fixes the tested bit; either arm then has no input
    # prime left. Skipped bits stay set, and a released marker stays present.
    counters = {2, 3, *(fractions[i + 2][1] for i in range(0, len(fractions), 3))}
    factors = {root: prod(inputs)}
    detours = {root: 0}
    peak = root * factors[root]
    for i in range(0, len(fractions), 3):
        (_, zero), (selector, one), (_, counter) = fractions[i : i + 3]
        for edge, extra in ((zero, 4), (one, 2)):
            child = _child(edge, counters)
            factor = factors[counter] // selector * (edge // child)
            factors[child] = max(factors.get(child, 0), factor)
            detours[child] = max(detours.get(child, 0), detours[counter] + extra)
            peak = max(peak, factor * child)
    longest = max(detours[2], detours[3])
    bits = len(fractions).bit_length() + 3 + peak.bit_length()
    return len(fractions) + longest + 1, bits


def _bank_peaks(
    root: int, inputs: int, fractions: tuple[tuple[int, int], ...]
) -> tuple[int, int]:
    """Follow every chunk and column through the bank's reflections."""
    turn = next(i for i, (_, under) in enumerate(fractions) if under % root == 0)
    (turned, spent), last = fractions[turn], len(fractions) - 1
    # Each decoder fraction and the column prime its marked sibling needs.
    lows = inputs // gcd(inputs, prod(under for _, under in fractions[turn + 1 :]))
    columns = []
    for i, (taken, tag) in enumerate(fractions[: turn - 1]):
        low = gcd(taken, lows)
        sibling, _ = fractions[i + 1]
        marked = sibling % taken == 0 and gcd(sibling, lows) == low and taken == low
        columns.append((i, taken, tag, low, sibling // taken if marked else 0))
    longest = peak = 0
    for at in range(turn + 1, last + 1):
        word, high = fractions[at]
        for i, taken, tag, low, sibling in columns:
            if word % (taken // low) or (sibling and word % sibling == 0):
                continue
            kept = 1 if at == last else root
            value = low * kept * word
            peak = max(peak, low * kept * high, value, value // taken * tag)
            steps = 2 * at - 2 * i + 1 + last + (2 if at < last else 0)
            if at < last:
                value = value // taken * tag // spent * turned
                peak = max(peak, value, value // turned * fractions[turn - 1][1])
            longest = max(longest, steps)
    return longest + 1, len(fractions).bit_length() + 3 + peak.bit_length()


def _child(edge: int, counters: set[int]) -> int:
    """The counter in an edge denominator: bare, or times one marker prime."""
    if edge in counters:
        return edge
    factor = next(p for p in range(2, isqrt(edge) + 1) if edge % p == 0)
    return factor if factor in counters else edge // factor


def execution_terms(_: int, program: str) -> dict[str, int]:
    """Return the most fraction inspections and the final dump."""
    return {"E": _peaks(program)[0]}


def workspace_terms(_: int, program: str) -> dict[str, int]:
    """Return the largest written-state peak on a feasible input."""
    return {"W": _peaks(program)[1]}
