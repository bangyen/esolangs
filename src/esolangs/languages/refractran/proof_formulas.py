"""Exact REFRACTRAN path costs on feasible inputs of each template."""

from functools import lru_cache
from math import gcd, prod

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

    # Every input outside the requirements of the path can be one.
    # Reaching a child fixes the tested bit; either arm then has no input
    # prime left. Skipped bits stay set, and the fresh marker stays present.
    factors = {root: prod(inputs)}
    detours = {root: 0}
    peak = root * factors[root]
    for i in range(0, len(fractions), 3):
        (_, zero), (selector, one), (_, counter) = fractions[i : i + 3]
        marker = gcd(zero, one)
        factor = factors[counter] // selector * marker
        for child, extra in ((zero // marker, 4), (one // marker, 2)):
            factors[child] = max(factors.get(child, 0), factor)
            detours[child] = max(detours.get(child, 0), detours[counter] + extra)
            peak = max(peak, factor * child)
    longest = max(detours[2], detours[3])
    bits = len(fractions).bit_length() + 3 + peak.bit_length()
    return len(fractions) + longest + 1, bits


def execution_terms(_: int, program: str) -> dict[str, int]:
    """Return the most fraction inspections and the final dump."""
    return {"E": _peaks(program)[0]}


def workspace_terms(_: int, program: str) -> dict[str, int]:
    """Return the largest written-state peak on a feasible input."""
    return {"W": _peaks(program)[1]}
