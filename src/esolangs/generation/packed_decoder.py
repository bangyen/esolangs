"""Shared packed subtract-and-branch decoder with constant folding."""

from __future__ import annotations

from esolangs.generation.helpers import _ASCII_ONE, _ASCII_ZERO


def _sbleq_constant(inputs: int, bit: str, *, direct: bool = False) -> str:
    """Read every input and print a literal from an unused third cell."""
    if not direct:
        return _star_constant(inputs, bit)
    # The reader writes into executed cell 0.
    cells = [-1, 0, 0] * inputs
    literal = 3 * inputs + 2
    output = (literal, -1)
    if literal < 10:
        cells.extend((*output, _ASCII_ZERO + int(bit)))
    else:
        # Input never branches.
        cells[2] = _ASCII_ZERO + int(bit)
        cells.extend((2, -1, 0))
    # A negative jump stops the run: it never runs off the end of memory.
    cells.extend((0, 0, -1))
    return " ".join(map(str, cells))


def _star_constant(inputs: int, bit: str) -> str:
    """S*bleq: reads take a byte off cell 2, which starts above every sum of reads.

    No store goes to ``-2`` and no read branches.  The print's own first cell,
    ``-3``, is its jump target and the stop's, so the run stops right after
    it whether or not a ``-3`` instruction branches: on the negative jump
    target the Subleq page stops at.
    """
    printed = 3 * inputs
    cells = [2, -2, _ASCII_ONE * inputs + 1, *(2, -2, 0) * (inputs - 1)]
    cells += [-3, printed + 6, printed, printed + 6, printed + 6, printed]
    cells.append(_ASCII_ZERO + int(bit))
    return " ".join(map(str, cells))
