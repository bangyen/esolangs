"""Dimensional Boolean program generator: a decision tree over bytes of the table.

A bare ``>`` takes its dimension from the byte it stands on (the interpreter's
``>`` arm parses no number and reads the cell instead), so ``d>`` displaces the
pointer by the bit read: dimension 1 for a one, 0 for a zero.  ``{d`` loops on
a *coordinate* (its ``{`` arm), so a node runs the child whose coordinate is 1.

Where shorter, a byte holds eight entries (:func:`_packed`), painted after every
input is read, one loop of reads doubling a coordinate to index it, or the inputs
each step it by 1 or -1 along the answers by their sum (:func:`_summed`).  From 13
inputs, or where few bytes differ, each byte also names the dimension the next one
is along (:func:`_chained`).

Size:
    O(T): four characters a byte, then three; n=10 random 1847: 618 chars,
    n=10 and: 93 chars, n=10 majority: 93 chars, n=11 random 1847: 1,130 chars.
    Constants use n+3 chars, n+2 steps and 6+bl(n+3)+bl(2n-1) written bits;
    width 1 at n<=2 clears/increments because a literal needs two columns.

Decisions:
    The bare leaf-coordinate form (width 1, n<=2) is kept only because the tree
    wraps no narrower than two columns.
"""

import re
from collections.abc import Sequence
from itertools import groupby, pairwise

from esolangs.generation.helpers import _ASCII_ZERO, _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.projection import (
    essential_inputs,
    input_weights,
    read_at,
    signed_sum,
)
from esolangs.generation.reflow import wrap_program
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.token_balance import balanced_token_width
from esolangs.generation.wrap import _DIMENSIONAL_COMMAND
from esolangs.runtime._program import Program

__all__ = ["dimensional"]

_INDEX, _PLANE = 1, 3
_DOUBLE = "{1<1>2}{2<2>1>1}"
_READ = "d>!0"
# Adds the bit read to coordinate 1 and leaves its cell 0.
_CLEAN_READ = "d[->1]"
# ``:CH`` sets a byte to ord(CH) % 256; U+0100.. spell every byte with no
# line break or ``*`` among them.
_BYTE_BASE = 0x100
# Halve the byte at P into P+(9:1); an odd byte ends at P+(8:1), an even
# one at P, since only the odd count's last pass skips the inner loop.
_CHAIN_HALVE = "[-[->9+<9<8]>8]"
# The same, the quotient going to P-(7:1).
_HALVE = "[-[-<7+>7<8]>8]"
# P+(5:1) holds '0' and P+(8:1,5:1) holds '1' for the last halving's landing.
_LANDINGS = ">5:0>8:1<8<5"


def dimensional(truth_table: str, width: int | None = None) -> str:
    """Build a Dimensional program computing the given truth table.

    ``truth_table`` is a binary string of length ``2**n``, MSB first; the
    inputs arrive one per line and the answer prints as a digit. Width one
    paints leaf coordinates through two inputs; larger tables retain the default.
    """
    return wrap_program(_program(truth_table, width), "dimensional", width)


def _program(truth_table: str, width: int | None) -> str:
    n = _validate_truth_table(truth_table)
    narrow = width == 1 and n <= 2
    if (bit := constant_output(truth_table)) is not None:
        # A character literal does not fit one column.
        tail = "[-]" + "+" * (_ASCII_ZERO + int(bit)) if narrow else f":{bit}"
        return "d" * n + tail + "."
    if narrow:
        return _dimensional_bare(truth_table, n)
    used = essential_inputs(truth_table, n)
    table = read_at(truth_table, used, n)
    # The ignored inputs before each live one, and after the last; the next
    # read overwrites the byte of an ignored one.
    skips = ["d" * (b - a - 1) for a, b in pairwise([-1, *used, n])]
    routes = [_tree, _packed, _summed]
    # A chain's ``!255`` does not break.
    if width is None or width >= 4:
        routes.append(_chained)
    programs = [route(table, skips) for route in routes]
    return min((program for program in programs if program is not None), key=len)


def _tree(table: str, skips: Sequence[str]) -> str:
    """Branch on each input and print at the leaf.

    A leaf stands at the origin with coordinates 0 and 1 clear.  The inputs
    ignored before a node are read ahead of it.
    """

    def node(depth: int, rows: str) -> str:
        if (bit := constant_output(rows)) is not None:
            return "d".join(skips[depth:]) + f":{bit}."
        half = len(rows) // 2
        zero, one = rows[:half], rows[half:]
        if _agree(zero, one):
            return skips[depth] + "d" + node(depth + 1, zero)
        return (
            f"{skips[depth]}d>{{!{node(depth + 1, zero)}}}{{1!1{node(depth + 1, one)}}}"
        )

    return node(0, table)


def _agree(zero: str, one: str) -> bool:
    return zero == one


def _cells(characters: Sequence[str]) -> str:
    """Paint a character a cell along the index's dimension and come back."""
    paint = "".join(f":{c}>{_INDEX}" if c else f">{_INDEX}" for c in characters)
    return f">{_PLANE}{paint}!{_INDEX}<{_PLANE}"


def _packed(table: str, skips: Sequence[str]) -> str | None:
    """Store eight entries a byte, read every input first and paint after.

    The index counts along dimension 1 and the three last inputs a+2b+4c along
    7; byte i is painted i back along 1 from there, so ``!1`` stands on the
    indexed one.  ``>7`` and a loop on coordinate 7 halve it that count plus one
    times, each quotient a step down 7, and the last halving's landing picks a
    digit painted first at P+(5:1) or P+(8:1,5:1).  None below three inputs.
    """
    n = len(skips) - 1
    if n < 3:
        return None
    count = "".join(
        f"{skip}d[-{'>7' * times}]"
        for skip, times in zip(skips[n - 3 : n], (1, 2, 4), strict=True)
    )
    # A last ignored read would stand on byte 0, painted only if not 0.
    trail = f"{skips[n]}[-]" if skips[n] else ""
    paint = "<1".join(f":{chr(_BYTE_BASE + v)}" if v else "" for v in _bytes(table))
    return (
        f"{_LANDINGS}{_index(skips[: n - 3], _CLEAN_READ, 6)}{count}{trail}{paint}"
        f"!1>7{{7!8<7{_HALVE}}}>5."
    )


def _chained(table: str, skips: Sequence[str]) -> str | None:
    """Store eight entries a byte that also names the dimension the next is along.

    That is a character a byte less, at up to four for each of 256 coordinates to
    clear for the way back to the first: shorter from 13 inputs, or at fewer
    where few bytes differ.  The index
    counts steps on a second tape, whose moves leave the chain where it is, and
    takes the byte over to decode.  None below four inputs.
    """
    n = len(skips) - 1
    if n < 4:
        return None
    values = _bytes(table)
    chain = ">".join(f":{chr(_BYTE_BASE + v)}" for v in values)
    clear = "".join(f"!{v}" for v in sorted(set(values[:-1])))
    away, back = f"$3>{_INDEX}$2", f"$3<{_INDEX}$2"
    follow = f"{{{_INDEX}<{_INDEX}{back}>{away}}}"
    take = f">{_PLANE}{back}[-{away}+{back}]{away}"
    return (
        f"{chain}{clear}{away}{_index(skips[: n - 3])}{follow}{skips[n - 3]}"
        f"{take}{_decode(skips[n - 2 :])}."
    )


def _index(skips: Sequence[str], read: str = _READ, loop: int = 5) -> str:
    """Double the index and add an input for each of ``skips``.

    Inputs alike in what is ignored before them share a loop, counted along
    dimension ``loop``.
    """
    code = ""
    for skip, run in groupby(skips):
        times, step = len(list(run)), _DOUBLE + skip + read
        # The first index is 0, with nothing to double.
        steps = step * times if code else (step * times).removeprefix(_DOUBLE)
        code += min(steps, f"{f'>{loop}' * times}{{{loop}<{loop}{step}}}", key=len)
    return code


def _bytes(table: str) -> list[int]:
    """Return each eight-entry block as a byte, its entry abc at bit a+2b+4c."""
    return [
        sum(int(table[j + (s & 1) * 4 + (s & 2) + (s >> 2)]) << s for s in range(8))
        for j in range(0, len(table), 8)
    ]


def _decode(skips: Sequence[str]) -> str:
    """Stand on the digit of the byte's bit that three inputs a, b and c pick.

    P+(7:1) counts the halvings, a+2b+4c, and the last one's landing cell holds
    the digit.  ``skips`` are the inputs ignored before b, before c and at the end.
    """
    count = ">7d" + "".join(
        ">9" + skip + "d[-<9" + "+" * times + ">9]<9"
        for skip, times in zip(skips, (2, 4), strict=False)
    )
    if skips[-1]:
        count += f">6{skips[-1]}<6"
    return f"{_LANDINGS}{count}[-<7{_CHAIN_HALVE}!8>9[-<9+>9]<9>7]<7{_CHAIN_HALVE}>5"


def _summed(table: str, skips: Sequence[str]) -> str | None:
    """Move by each input along the answers by their sum.

    A read moves one cell either way, so None where a weight is not 1 or -1.
    """
    found = signed_sum(table, len(skips) - 1)
    if found is None or {*map(abs, found.weights)} != {1}:
        return None
    reads = "".join(
        skip + ("d>!0" if weight > 0 else "d<!0")
        for skip, weight in zip(skips, found.weights, strict=False)
    )
    start = f">{_INDEX}" * -found.low
    return f"{_cells(found.outputs)}{start}{reads}{skips[-1]}>{_PLANE}."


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
