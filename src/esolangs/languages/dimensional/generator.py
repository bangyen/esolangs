"""Dimensional Boolean program generator: a painted table indexed by the doubled bits.

A bare ``>`` takes its dimension from the byte it stands on (the interpreter's
``>`` arm parses no number and reads the cell instead), so ``d>`` displaces the
pointer by the bit read: dimension 1 for a one, 0 for a zero.  ``{d`` loops on
a *coordinate* (its ``{`` arm), so the index doubles.

The table is painted in full, two characters an entry: a run of zeros is
a counter loop where that is shorter, any other entry is painted one by
one.  Whichever of the table and its complement paints shorter is painted;
the complement is read out as ``1 - c`` through a fresh cell.  From three
kept inputs a byte holds eight entries (:func:`_byte_lookup`), four
characters a byte, where that is shorter: every table but sparse ones.  Its
complement, decoded through swapped '0'/'1' landings, races it: OR 284 to
226 characters at n=8.
A table symmetric in its essential inputs paints its answers by count; the
index then steps by each bit read and never doubles.
Where the leading inputs leave only two tables, one lookup finds which and a
second moves along that bit as its first read, and so on down a chain
(:func:`_split`; three xored fifths: 970 -> 600 chars).
A table that few states answer (:mod:`esolangs.generation.machine`) paints
their moves and stands on the state's dimension (:func:`_walk`; n=12 two
adjacent ones: 355 chars against 981).

A painted slot's key costs about n workspace bits, so from eleven inputs a
lookup sets at most T/n slots; past that, coordinate guards select the
block a byte lookup paints before a common suffix read.  From thirteen a
block may instead be a chain, three characters a byte (:func:`_chain_paint`):
a bare ``>`` after a byte steps along the dimension the byte names.  Clearing
those dimensions costs at most 910 characters once.

Size:
    O(T) for dense tables, O(sqrt(T)+n) for and; n=10 random 1847: 741 chars,
    n=10 and: 117 chars, n=10 majority: 118 chars.
    n=11 random 1847: 1,435 chars, n=14: 7,513 chars.
    Constants use n+3 chars, n+2 steps and 6+bl(n+3)+bl(2n-1) written bits;
    width 1 at n<=2 clears/increments because a literal needs two columns.

Decisions:
    The bare leaf-coordinate form (width 1, n<=2) is 97-217 characters against
    the shared index form's 66-90, kept only because the index form wraps no
    narrower than two columns.
"""

import re
from collections.abc import Callable, Sequence
from itertools import groupby, pairwise
from math import isqrt

from esolangs.generation.helpers import _ASCII_ZERO, _validate_truth_table
from esolangs.generation.lookup import change_points, constant_output
from esolangs.generation.machine import Machine, machine
from esolangs.generation.projection import (
    WeightedLookup,
    counted_lookup,
    input_weights,
    signed_sums,
    split_chains,
    symmetric_lookup,
)
from esolangs.generation.reflow import wrap_program
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.token_balance import balanced_token_width
from esolangs.generation.wrap import _DIMENSIONAL_COMMAND
from esolangs.runtime._program import Program

__all__ = ["dimensional"]

_INDEX, _PLANE = 1, 3
# Double on the return pass: 9 steps per unit instead of 13.
_DOUBLE = "{1<1>2}{2<2>1>1}"
_COUNTER = 4
# The plane of answers above two dimensions a class (:func:`_grid_lookup`).
_GRID_PLANE = 9
_READ = "d>!0"
_FLIP = str.maketrans("01", "10")
# Move the painted bit c onto a fresh cell as -c; 49 more then prints 1 - c.
_NEGATE = f"[->{_COUNTER}-<{_COUNTER}]>{_COUNTER}"
# ``:CH`` sets a byte to ord(CH) % 256; U+0100.. spell every byte with no
# line break or ``*`` among them.
_BYTE_BASE = 0x100
# Halve the byte at P into P+(9:1); an odd byte ends at P+(8:1), an even
# one at P, since only the odd count's last pass skips the inner loop.
_HALVE = "[-[->9+<9<8]>8]"
# P+(5:1) holds '0' and P+(8:1,5:1) holds '1' for the last halving's landing;
# swapped, the same decode prints the complement of the stored bit.
_LANDINGS = ">5:0>8:1<8<5"
_SWAPPED = ">5:1>8:0<8<5"
# A split paints its second table in the space where coordinate 10 is one, and
# carries the first's bit through the space where coordinate 11 is.
_LATER, _CARRY = 10, 11
# Swap landings for 0 and 1 themselves.
_BITS = ">5:\u0100>8:\u0101<8<5"
_SWAPPED_BITS = ">5:\u0101>8:\u0100<8<5"
# The 3-pointer's origin holds the chain's tape and its next place the index's.
_TO_CHAIN, _FROM_CHAIN = "$3<0$2", "$3>0$2"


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
        return wrap_program(_drop_opening_shift(constant), "dimensional", width)
    if width == 1 and n <= 2:
        return wrap_program(
            _drop_opening_shift(_dimensional_bare(truth_table, n)), "dimensional", width
        )
    # An ignored input is a bare ``d``: the next read overwrites its byte.
    original = truth_table
    weights, truth_table = input_weights(truth_table, n)
    program = _painted_lookup(truth_table, _index_reads(weights))
    byte = _byte_lookup(truth_table, weights)
    candidates = [program] if byte is None else [program, byte]
    # Interchangeable inputs step the index undoubled along the answers by
    # count: majority at n=12 1,729 -> 121 chars.
    if counted := symmetric_lookup(WeightedLookup(weights, truth_table)):
        reads = "".join(_READ if weight else "d" for weight in counted.weights)
        candidates.append(_painted_lookup(counted.table, reads))
    elif (counted := counted_lookup(WeightedLookup(weights, truth_table))) and (
        grid := _grid_lookup(counted)
    ):
        candidates.append(grid)
    if not symmetric_lookup(WeightedLookup(weights, truth_table)):
        for signs, low, answers in signed_sums(WeightedLookup(weights, truth_table)):
            # A read moves one cell either way, so only weights of 1 and -1 fit.
            if set(map(abs, signs)) <= {0, 1}:
                reads = ">1" * -low + "".join(
                    ("d" + "<>"[weight > 0] + "!0") if weight else "d"
                    for weight in signs
                )
                candidates.append(_painted_lookup(answers, reads))
    for tables in split_chains(original, n):
        candidates += _split(tables)
    walk = [] if (found := machine(original)) is None else [_walk(found, n)]
    if n >= 11:
        # A painted slot's key costs about n workspace bits, so from eleven
        # inputs a lookup sets at most T/n slots: '+' runs or ':' bytes.
        limit = len(original) // n
        candidates, walk = (
            [c for c in found if c.count("+") + c.count(":") <= limit]
            for found in (candidates, walk)
        )
        candidates = candidates or [_guarded_lookup(original, n)]
    return wrap_program(
        _drop_opening_shift(min(candidates + walk, key=len)), "dimensional", width
    )


def _walk(found: Machine, n: int) -> str:
    """Return the program whose pointer stands on the state's dimension.

    States take dimensions from 2, one set for even steps and another for odd,
    as a move is added before the old one is cleared.  The read goes to a
    scratch cell, a bare ``>`` steps along the bit, and the cell there names the
    next dimension, which another bare ``>`` takes.
    """
    states = len(found.answers)
    sets = [range(2 + p * states, 2 + (p + 1) * states) for p in (0, 1)]
    scratch = 2 + 2 * states

    def byte(value: int) -> str:
        return min("+" * value, f"={value:02X}", key=len)

    paint = []
    for parity, dims in enumerate(sets):
        for state, dim in enumerate(dims):
            zero, one = (row[state] for row in found.moves)
            cells = [
                "" if to is None else byte(sets[1 - parity][to]) for to in (zero, one)
            ]
            paint.append(
                f">{dim}>{scratch}>0{cells[0]}<0>1{cells[1]}<1<{scratch}<{dim}"
            )
    paint += [
        f">{dim}:{int(bool(answer))}<{dim}"
        for dim, answer in zip(sets[n % 2], found.answers, strict=True)
    ]
    steps = [
        f">{scratch}d>>!0!1!{scratch}" + "".join(f"!{dim}" for dim in sets[i % 2])
        for i in range(n)
    ]
    return "".join(paint) + f">{sets[0][found.start]}" + "".join(steps) + "."


def _drop_opening_shift(program: str) -> str:
    """Drop an opening ``>d``/``<d`` along an axis nothing reads absolutely.

    Every cell starts at 0, so the run from a shifted origin is the run
    translated along ``d``; only ``?d``, ``!d`` and ``{d`` see the shift.
    """
    move = re.match(r"[<>](\d+)", program)
    if move is None or "$" in program or "*" in program:
        return program
    if re.search(rf"[?!{{]{move[1]}(?!\d)", program):
        return program
    return program[move.end() :]


def _split(tables: tuple[str, ...]) -> list[str]:
    """Return the program looking each table up behind the bit of the one before.

    The later tables are painted first, each off to one side.  A bit is carried
    down the index's coordinate and moved along there, as a read's ``>``
    would, and the pointer then stands where the next table's first read
    leaves it.
    """
    bit, *middle, rest = tables
    first = min(
        _bit_stages(bit, len(bit).bit_length() - 1),
        key=lambda s: len("".join(s)),
        default=None,
    )
    stages = []
    for table in middle:
        found = [
            (paint, tail.removeprefix(_READ))
            for paint, tail in _bit_stages(table, len(table).bit_length() - 1)
            # A byte's decoder takes the last three kept reads itself.
            if tail.startswith(_READ)
        ]
        if not found:
            return []
        stages.append(min(found, key=lambda s: len("".join(s))))
    later = []
    for paint, tail in _later_stages(rest, len(rest).bit_length() - 1):
        later.append((paint, tail.removeprefix(_READ)))
    if first is None or not later:
        return []
    stages.append(min(later, key=lambda s: len("".join(s))))
    shift = f">{_LATER}"
    paint = "".join(shift + paint for paint, _ in stages)
    body = "".join(shift + tail for _, tail in stages)
    return [paint + f"<{_LATER}" * len(stages) + "".join(first) + body]


def _bit_stages(table: str, n: int) -> list[tuple[str, str]]:
    """Return each lookup's paint and its reads, ending in the carry of its bit.

    The carry ends at the origin, or one step along coordinate 1.
    """
    weights, reduced = input_weights(table, n)
    reads = _index_reads(weights)
    clear = f"<{_CARRY}"
    carry = f"[->{_CARRY}+<{_CARRY}]>{_CARRY}{{1[-<1+>1]<1}}>!0"
    found = []
    points = [0, *change_points(reduced), len(reduced)]
    for flip in (False, True):
        stored = reduced.translate(_FLIP) if flip else reduced
        negate = _NEGATE + "+" if flip else ""
        dims = f"!{_PLANE}" + (f"!{_COUNTER}" if flip else "")
        tail = f"{reads}>{_PLANE}{negate}{carry}{dims}{clear}"
        found.append((_paint(stored, points), tail))
        if sum(map(bool, weights)) >= 3:
            kept = [i for i, weight in enumerate(weights) if weight]
            decode = _byte_decode(
                weights[kept[-3] :], landings=_SWAPPED_BITS if flip else _BITS
            )
            head = _index_reads(weights[: kept[-3]]) + f">{_PLANE}"
            tail = f"{head}{decode}{carry}!{_PLANE}!5!8{clear}"
            found.append((_byte_paint(stored), tail))
    return found


def _later_stages(table: str, n: int) -> list[tuple[str, str]]:
    """Return each lookup's paint and its reads, where the first comes first."""
    weights, reduced = input_weights(table, n)
    reads = _index_reads(weights)
    points = [0, *change_points(reduced), len(reduced)]
    found = []
    for flip in (False, True):
        stored = reduced.translate(_FLIP) if flip else reduced
        tail = _NEGATE + "+" * (_ASCII_ZERO + 1) if flip else "+" * _ASCII_ZERO
        found.append((_paint(stored, points), f"{reads}>{_PLANE}{tail}."))
        kept = [i for i, weight in enumerate(weights) if weight]
        # With three kept inputs the decoder takes the first read itself.
        if len(kept) > 3:
            found.append((_byte_paint(stored), _byte_read(weights, flip=flip)))
    return found


def _painted_lookup(table: str, reads: str) -> str:
    """Return the program painting ``table`` and printing the cell ``reads`` index."""
    # Complementing changes the bits, not their run boundaries.
    points = [0, *change_points(table), len(table)]
    painted = _paint(table, points)
    flipped = _paint(table.translate(_FLIP), points)
    # Zero runs loop and ones do not, so a ones-heavy table is painted as its
    # complement and read out negated ([ablations.complement_paint]).
    if len(flipped) + len(_NEGATE) < len(painted):
        painted, tail = flipped, _NEGATE + "+" * (_ASCII_ZERO + 1)
    else:
        tail = "+" * _ASCII_ZERO
    return painted + reads + f">{_PLANE}" + tail + "."


def _grid_lookup(counted: WeightedLookup) -> str | None:
    """Return the program counting each class of inputs along its own axis.

    A read of a 1 moves along the dimension it holds, so ``+`` twice more a
    class sends class c's ones along dimension 2c + 1; its zeros move
    along 2c, which the read clears.  The answers stand at the counts, on
    plane 9.  None past the four classes nine dimensions hold.  Two classes
    of six at n=12: 1,903 -> 206 chars.
    """
    weights, table = counted
    classes = sorted(set(weights) - {0})
    if len(classes) > (_GRID_PLANE - 1) // 2:
        return None
    painted, at = [f">{_GRID_PLANE}"], [0] * len(classes)
    for index in (i for i, bit in enumerate(table) if bit == "1"):
        left = index
        to: list[int] = []
        for weight in reversed(classes):
            to.insert(0, left // weight)
            left %= weight
        for c, (old, new) in enumerate(zip(at, to, strict=True)):
            axis = 2 * c + 1
            painted.append(f"!{axis}" if new < old else "")
            painted.append(f">{axis}" * (new if new < old else new - old))
        painted.append("+")
        at = to
    painted += [f"!{2 * c + 1}" for c, old in enumerate(at) if old]
    reads = [
        "d" + "++" * (c := classes.index(w)) + f">!{2 * c}" if w else "d"
        for w in weights
    ]
    ends = [f"<{_GRID_PLANE}", *reads, f">{_GRID_PLANE}", "+" * _ASCII_ZERO, "."]
    return "".join(painted + ends)


def _guarded_lookup(table: str, n: int) -> str:
    """Paint only the prefix-selected block, then read the common suffix.

    The shorter of byte slots along dimension 1 and a chain of bytes.
    """
    prefix = (n - 1).bit_length()
    suffix = n - prefix
    weights = tuple(1 << (suffix - 1 - i) for i in range(suffix))
    forms = []
    for flip in (False, True):
        stored = table.translate(_FLIP) if flip else table
        forms.append(
            _guarded(stored, prefix, _byte_paint) + _byte_read(weights, flip=flip)
        )
        chain = _guarded(stored, prefix, _chain_paint)
        forms.append(chain + _chain_read(stored, weights, flip=flip))
    return min(forms, key=len)


def _guarded(table: str, prefix: int, paint: Callable[[str], str]) -> str:
    """Branch on ``prefix`` inputs, painting one block at each leaf."""
    parts: list[str] = []

    def branch(start: int, stop: int, depth: int) -> None:
        if depth == prefix:
            parts.append(paint(table[start:stop]))
            return
        mid = (start + stop) // 2
        parts.append("d>{!")
        branch(start, mid, depth + 1)
        parts.append("}{1!1")
        branch(mid, stop, depth + 1)
        parts.append("}")

    branch(0, len(table), 0)
    return "".join(parts)


def _chain_paint(block: str) -> str:
    """Link each byte to the next by a bare ``>``, along the byte's own dimension.

    Coordinates only grow, so no slot repeats.  The guards above retest
    dimensions 0 and 1, so those are cleared here.
    """
    links = (f":{chr(_BYTE_BASE + v)}>" if v else ">" for v in _bytes(block))
    return "".join(links) + "!!1"


def _chain_read(table: str, weights: Sequence[int], *, flip: bool) -> str:
    """Return to the chain's start, follow it to the indexed byte and decode.

    The index counts down as a coordinate of a second tape, which then takes
    the byte: the decoder's slots would run into the chain's.
    """
    reset = "".join(f"!{value}" for value in sorted({*_bytes(table)} - {0, 1}))
    follow = f"{{1<1{_TO_CHAIN}>{_FROM_CHAIN}}}"
    fetch = f"{_TO_CHAIN}[-{_FROM_CHAIN}+{_TO_CHAIN}]{_FROM_CHAIN}"
    return (
        reset
        + _FROM_CHAIN
        + _index_reads(weights[:-3])
        + follow
        + f">{_PLANE}"
        + fetch
        + _byte_decode(weights[-3:], landings=_SWAPPED if flip else _LANDINGS)
        + "."
    )


def _byte_lookup(truth_table: str, weights: Sequence[int]) -> str | None:
    """Store eight entries a byte; the last three kept inputs pick the bit.

    Inputs a, b, c select bit a+2b+4c of the indexed byte: S counts the
    halvings, and the last halving's landing cell prints the remainder.
    None below three kept inputs.  The complement stored under swapped
    landings races the table.
    """
    if sum(map(bool, weights)) < 3:
        return None
    return min(
        (
            _byte_paint(truth_table.translate(_FLIP) if flip else truth_table)
            + _byte_read(weights, flip=flip)
            for flip in (False, True)
        ),
        key=len,
    )


def _bytes(truth_table: str) -> list[int]:
    """Return each eight-entry block as a byte, its entry abc at bit a+2b+4c."""
    return [
        sum(
            int(truth_table[j + (s & 1) * 4 + (s & 2) + (s >> 2)]) << s
            for s in range(8)
        )
        for j in range(0, len(truth_table), 8)
    ]


def _byte_paint(truth_table: str) -> str:
    """Store eight entries in one ':' byte along dimension 1."""
    paint = [
        _advance(len(run))
        if value == 0
        else f":{chr(_BYTE_BASE + value)}>{_INDEX}" * len(run)
        for value, group in groupby(_bytes(truth_table))
        for run in [list(group)]
    ]
    return f">{_PLANE}" + "".join(paint) + f"!{_INDEX}<{_PLANE}"


def _byte_read(weights: Sequence[int], *, flip: bool) -> str:
    """Index a byte by all but the last three kept inputs, then decode its bit."""
    kept = [i for i, weight in enumerate(weights) if weight]
    return (
        _index_reads(weights[: kept[-3]])
        + f">{_PLANE}"
        + _byte_decode(weights[kept[-3] :], landings=_SWAPPED if flip else _LANDINGS)
        + "."
    )


def _byte_decode(weights: Sequence[int], *, landings: str) -> str:
    """Stand on the bit of the byte here that the last three kept inputs pick.

    ``landings`` are what the last halving's two cells hold.
    """
    low, reads = 0, []
    for weight in weights:
        if not weight:
            reads.append(">6d<6")
        else:
            # S at P+(7:1) takes a; b and c are added twice and four times.
            reads.append(">7d" if low == 0 else f">9d[-<9{'+' * (1 << low)}>9]<9")
            low += 1
    return f"{landings}{''.join(reads)}[-<7{_HALVE}!8>9[-<9+>9]<9>7]<7{_HALVE}>5"


def _index_reads(weights: Sequence[int]) -> str:
    """Read in order; the first essential bit needs no zero-index doubling."""
    first = next((i for i, weight in enumerate(weights) if weight), None)
    return "".join(
        (_READ if i == first else _DOUBLE + _READ) if weight else "d"
        for i, weight in enumerate(weights)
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
    # The loop is the build on long-run classes, inert on random tables
    # ([ablations.zero_run_loops]).  Nine is the first zero run that a counted
    # loop shortens, and from there it always does: at most 2(3*sqrt(L) + 7)
    # characters against 2L, exact through L = 200,000.
    if length < 9:
        return f">{_INDEX}" * length
    stride = isqrt(length)
    count, rest = divmod(length, stride)
    return (
        f">{_COUNTER}" * count
        + f"{{{_COUNTER}<{_COUNTER}"
        + f">{_INDEX}" * stride
        + "}"
        + f">{_INDEX}" * rest
    )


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
