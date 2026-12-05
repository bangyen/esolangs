"""Dimensional Boolean program generator: a painted table indexed by the doubled bits.

A bare ``>`` takes its dimension from the byte it stands on (the interpreter's
``>`` arm parses no number and reads the cell instead), so ``d>`` displaces the
pointer by the bit read: dimension 1 for a one, 0 for a zero.  ``{d`` loops on
a *coordinate* (its ``{`` arm), so the index doubles.

The table is painted in full, two characters an entry: a run of zeros is
a counter loop where that is shorter, any other entry is painted one by
one.  Whichever of the table and its complement paints shorter is painted;
the complement is read out as ``1 - c`` through a fresh cell.  From n=7 a pair
of entries shares one cell (:func:`_packed`) where that is shorter: random and
parity tables, not the looped runs of and, or and thresholds.

From eleven inputs lookups obey a linear paint budget. If the full
lookup exceeds it, coordinate guards select a block to paint before
a common suffix lookup.

Size:
    O(T) for dense tables, O(sqrt(T)+n) for and; n=10 random 1847: 1,981 chars,
    n=10 and: 362 chars, n=10 majority: 1,845 chars.
    n=11 random 1847: 3,822 chars.
    Constants use n+3 chars, n+2 steps and 6+bl(n+3)+bl(2n-1) written bits;
    width 1 at n<=2 clears/increments because a literal needs two columns.

Decisions:
    The bare leaf-coordinate form (width 1, n<=2) is 97-217 characters against
    the shared index form's 66-90, kept only because the index form wraps no
    narrower than two columns.
"""

import re
from collections.abc import Sequence
from itertools import groupby, pairwise
from math import isqrt

from esolangs.generation.helpers import _ASCII_ZERO, _validate_truth_table
from esolangs.generation.lookup import change_points, constant_output
from esolangs.generation.projection import input_weights
from esolangs.generation.reflow import wrap_program
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.token_balance import balanced_token_width
from esolangs.generation.wrap import _DIMENSIONAL_COMMAND
from esolangs.runtime._program import Program

__all__ = ["dimensional"]

_INDEX, _PLANE = 1, 3
# Double on the return pass: 9 steps per unit instead of 13.
_DOUBLE = "{1<1>2}{2<2>1>1}"
_COUNTER, _SPARE = 4, 5
_READ = "d>!0"
_FLIP = str.maketrans("01", "10")
# Move the painted bit c onto a fresh cell as -c; 49 more then prints 1 - c.
_NEGATE = f"[->{_COUNTER}-<{_COUNTER}]>{_COUNTER}"
# Packed cell value for an entry pair; _UNPACK splits it onto dimensions 4, 5.
# Packing won on every random table sampled from n=7 (0 of 300 lost) and lost
# on 8 of 300 at n=6, 114 at n=5.
_PACK_FROM = 7
_PACK = {"00": 0, "10": 1, "11": 2, "01": 3}
_UNPACK = f"[->{_COUNTER}+<{_COUNTER}[->{_SPARE}+<{_SPARE}[->{_COUNTER}-<{_COUNTER}]]]"


def dimensional(truth_table: str, width: int | None = None) -> str:
    """Build a Dimensional program computing the given truth table.

    ``truth_table`` is a binary string of length ``2**n``, MSB first; the
    inputs arrive one per line and the answer prints as a digit. Width one
    paints leaf coordinates through two inputs; larger tables retain the index.
    """
    return _program(truth_table, width)


def _program(truth_table: str, width: int | None = None) -> str:
    """Build an indexed lookup or read into scratch and print a fresh literal."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        if width == 1 and n <= 2:
            # A character literal cannot fit the existing one-column layouts.
            tail = "[-]" + "+" * (_ASCII_ZERO + int(bit)) + "."
        else:
            tail = f":{bit}."
        constant = "d" * n + tail
        return wrap_program(constant, "dimensional", width)
    if width == 1 and n <= 2:
        return wrap_program(_dimensional_bare(truth_table, n), "dimensional", width)
    # An ignored input is a bare ``d``: the next read overwrites its byte.
    original = truth_table
    weights, truth_table = input_weights(truth_table, n)
    index = _index_reads(weights)
    # Complementing changes the bits, not their run boundaries.
    points = [0, *change_points(truth_table), len(truth_table)]
    painted = _paint(truth_table, points)
    flipped = _paint(truth_table.translate(_FLIP), points)
    # Zero runs loop and ones do not, so a ones-heavy table is painted as its
    # complement and read out negated ([ablations.complement_paint]).
    if len(flipped) + len(_NEGATE) < len(painted):
        painted, tail = flipped, _NEGATE + "+" * (_ASCII_ZERO + 1)
    else:
        tail = "+" * _ASCII_ZERO
    program = painted + index + f">{_PLANE}" + tail + "."
    packed = _packed(truth_table, weights) if n >= _PACK_FROM else None
    if n < 11:
        if packed is not None and len(packed) < len(program):
            program = packed
    else:
        # Each statically painted slot has a setup '+'.
        limit = len(original) // n
        eligible = [
            source
            for source in (program, packed)
            if source is not None and source.count("+") <= limit
        ]
        program = min(eligible, key=len) if eligible else _guarded_lookup(original, n)
    return wrap_program(program, "dimensional", width)


def _guarded_lookup(table: str, n: int) -> str:
    """Paint only the prefix-selected block, then read the common suffix."""
    prefix = (n - 1).bit_length()
    suffix = n - prefix
    weights = tuple(1 << (suffix - 1 - i) for i in range(suffix))

    def paint(*, packed: bool) -> str:
        parts: list[str] = []

        def branch(start: int, stop: int, depth: int) -> None:
            if depth == prefix:
                block = table[start:stop]
                parts.append(
                    _packed_paint(block)
                    if packed
                    else _paint(block, [0, *change_points(block), len(block)])
                )
                return
            mid = (start + stop) // 2
            parts.append("d>{!")
            branch(start, mid, depth + 1)
            parts.append("}{1!1")
            branch(mid, stop, depth + 1)
            parts.append("}")

        branch(0, len(table), 0)
        return "".join(parts)

    plain = (
        paint(packed=False)
        + _index_reads(weights)
        + f">{_PLANE}"
        + "+" * _ASCII_ZERO
        + "."
    )
    packed = paint(packed=True) + _packed_read(weights)
    return min(plain, packed, key=len)


def _index_reads(weights: Sequence[int]) -> str:
    """Read in order; the first essential bit needs no zero-index doubling."""
    first = next((i for i, weight in enumerate(weights) if weight), None)
    return "".join(
        (_READ if i == first else _DOUBLE + _READ) if weight else "d"
        for i, weight in enumerate(weights)
    )


def _packed(truth_table: str, weights: Sequence[int]) -> str | None:
    """Pack two entries a cell; the last input is not read but decoded.

    The cell for a doubled index holds 0, 1, 2, 3 for (low, high) = (0,0),
    (1,0), (1,1), (0,1).  ``d`` reads the last bit and ``++++>`` steps onto
    dimension 4 (low) or 5 (high), where the decoder left them.  None unless
    the last input is essential and a second one is read.
    """
    if not weights[-1] or sum(map(bool, weights)) < 2:
        return None
    return _packed_paint(truth_table) + _packed_read(weights)


def _packed_paint(truth_table: str) -> str:
    """Store pair codes on dimension 1 of the lookup plane."""
    values = [_PACK[truth_table[i : i + 2]] for i in range(0, len(truth_table), 2)]
    cells = [
        _advance(len(run))
        if value == 0
        else ("+>" if value == 1 else "+" * value + f">{_INDEX}") * len(run)
        for value, group in groupby(values)
        for run in ["".join(map(str, group))]
    ]
    return f">{_PLANE}" + "".join(cells) + f"+!{_INDEX}<{_PLANE}"


def _packed_read(weights: Sequence[int]) -> str:
    """Address a pair, decode its two bits and select one to print."""
    return (
        _index_reads(weights[:-1])
        + f">{_PLANE}"
        + _UNPACK
        + "d"
        + "+" * _COUNTER
        + ">"
        + "+" * _ASCII_ZERO
        + "."
    )


def _paint(truth_table: str, points: list[int]) -> str:
    """Write the table along dimension 1 and come back to the origin.

    Two characters an entry either way: ``>1`` for a zero, ``+`` and a bare
    ``>`` for a one, whose ``+`` leaves the 1 that names the index axis.
    A long run of zeros is a counter loop (:func:`_advance`); ones are not,
    as a cell is keyed by every nonzero coordinate, counter included.
    """
    cells = [
        _advance(stop - start) if truth_table[start] == "0" else "+>" * (stop - start)
        for start, stop in pairwise(points)
        if start < stop
    ]
    return f">{_PLANE}" + "".join(cells) + f"+!{_INDEX}<{_PLANE}"


def _advance(length: int) -> str:
    """Move along dimension 1 using bare steps or a square-root-stride counted loop."""
    bare = f">{_INDEX}" * length
    # The loop is the build on long-run classes, inert on random tables
    # ([ablations.zero_run_loops]).  Nine is the first zero run that a counted
    # loop shortens.
    if length < 9:
        return bare

    def counted(stride: int) -> str:
        count, rest = divmod(length, stride)
        return (
            f">{_COUNTER}" * count
            + f"{{{_COUNTER}<{_COUNTER}"
            + f">{_INDEX}" * stride
            + "}"
            + f">{_INDEX}" * rest
        )

    return min(bare, counted(max(1, isqrt(length))), key=len)


def _dimensional_bare(table: str, n: int) -> str:
    """Program painting the leaf coordinates (axis 2+2i+bit); width 1, n<=2.

    An ignored input paints nothing.  Before the last essential read its
    ``d`` is overwritten by the next; after it, ``d`` would clobber the leaf,
    so it reads at the leaf and steps off along a fresh axis (``[-]`` fixes
    the dimension) to a second leaf copy.
    """
    weights, painted = input_weights(table, n)
    essential = [i for i, weight in enumerate(weights) if weight]
    m = len(essential)
    last = essential[-1]
    fresh = 2 + 2 * m
    trailing = n - 1 - last
    parts: list[str] = []

    def move(dimension: int, direction: str) -> str:
        return "[-]" + "+" * dimension + direction

    for row, bit in enumerate(painted):
        dimensions = [
            2 + 2 * index + int(value)
            for index, value in enumerate(format(row, f"0{m}b"))
        ] + [fresh] * trailing
        parts.extend(move(dimension, ">") for dimension in dimensions)
        # Leaf values select exit axis zero or one, outside all input axes.
        # Return off-plane until the final move, never erasing a painted leaf.
        parts.append(move(int(bit), ">"))
        parts.extend(move(dimension, "<") for dimension in reversed(dimensions))
        parts.append(move(int(bit), "<"))
    for i in range(n):
        if i in essential:
            parts.append("d" + "+" * (2 + 2 * essential.index(i)) + ">")
        elif i < last:
            parts.append("d")
        else:
            parts.append("d" + move(fresh, ">"))
    parts.append("+" * _ASCII_ZERO + ".")
    return "".join(parts)


def _balance(default: str) -> str:
    """Return a token-balanced layout with a two-column literal floor."""
    tokens = re.findall(_DIMENSIONAL_COMMAND, default)
    width = balanced_token_width(tokens, minimum=2)
    return wrap_program(default, "dimensional", width)


def dimensional_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return dimensional(request.table, request.width)


def dimensional_balance_request(request: BalanceRequest) -> Program:
    """Lay out source through the declared balance request interface."""
    return _balance(request.text_source())
