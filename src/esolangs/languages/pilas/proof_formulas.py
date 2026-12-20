"""Arity and source terms for the Pilas resource formulas."""

from esolangs.languages.pilas.lookup import lookup_pilas
from esolangs.languages.pilas.shared import shared_bounds


def scaling_chars(n: int, _program: str = "") -> int:
    """The longest program: from n=3, the lookup's length on any full table."""
    if n <= 2:
        return (20, 53)[n - 1]
    # AND reads every input.
    program = lookup_pilas("0" * ((1 << n) - 1) + "1")
    assert program is not None
    return len(program)


def _shared(program: str) -> tuple[int, int]:
    """A shared or lookup program's exact worst commands and bits, else zeros.

    A tree split closes on ``+2+1}``, a count test on ``.1}`` and a
    constant's drain on ``{}``; a shared program with no loop (one input)
    is straight-line and already within the tree's bounds.  Only a lookup
    sends line two a 1.
    """
    main = program.split("\n")[0]
    if "1~" in main:
        return shared_bounds(program)
    other = ("+2+1}", ".1}", "{}")
    if "{" not in main or any(mark in main for mark in other):
        return 0, 0
    return shared_bounds(program)


def execution_terms(_n: int, program: str) -> dict[str, int]:
    """E: a shared or lookup program's exact worst commands over every row."""
    return {"E": _shared(program)[0]}


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """Price the retained input and the two constant-one pointers.

    W is a shared or lookup program's exact peak written bits over every row.
    """
    full = 3 * n + 10
    keep = min(n, max(0, (full - full.bit_length() - n.bit_length()) // 6))
    length = full - 2 * keep
    steps = 2 * n - keep + 10
    # The idle pointer cycles through 1, 2, 3. If it ends at 1, the
    # previous visit to 3 coincides with the main pointer at length-1.
    pointer = length.bit_length() + 2
    if steps % 3 == 2:
        pointer = max(length.bit_length() + 1, (length - 1).bit_length() + 2)
    return {"K": keep, "P": pointer, "W": _shared(program)[1]}
