"""EGL Boolean program generator: a painted grid indexed by weighted guards.

Each three-row block holds reads, counters and painted table cells; each input's
``(-...)`` guard runs once when the bit is 1 and walks right by its low weight
or down three rows per high block, with no branch per level; a symmetric
table walks one cell a 1 over m + 1 entries ([ablations.symmetric_count]),
and inputs the table cannot tell apart otherwise walk a shared weight over a
count a class ([ablations.class_weights]).
Where the leading inputs leave only two tables, a walk finds which and a
second takes that bit for its first input (:func:`_split`).  A table that at
most 127 states answer races one loop over the inputs (:func:`_walked`; two
adjacent ones at n=12: 2,965 -> 115 chars), or a column of two numbers' bits in
step (:func:`_walked_halves`; a & b nonzero on six bits each, 1,140 -> 258).
A constant reads into a scratch cell and prints a literal cell; a constant
half of the first input is raced as a guard over the other half's grid.  A
constant quarter's own fold stopped winning once cells held two rows.

A grid cell can instead hold two rows, as 0, 1, -1 or 2 (:func:`_pairing`).
The last live input then adds 1 to the cell rather than walking, and a nest
of four guards counts it down, writing the answer under the read cell.
Balanced tables ship it from six inputs.

Size:
    O(T) chars: at most one a row and the decoder's, from n=6.  n=10 parity:
    102 chars, n=10 and: 110 chars, n=10 random 1847: 1,367 chars.

Decisions:
    An indexed row is a cell or half of one, with no subtrees to fold or share.
    Three rows a cell cost as much: eight values average 2 in magnitude.
"""

from collections import Counter
from collections.abc import Sequence
from itertools import pairwise

from esolangs.generation.helpers import _validate_truth_table, constant_span_test
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import Machine, halves_machine
from esolangs.generation.projection import (
    SplitLookup,
    input_weights,
    signed_sums,
    split_lookups,
    symmetric_lookup,
)
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.tape_walk import (
    cancelled,
    walk_answer,
    walk_loop,
    walk_passes,
    walks,
)
from esolangs.generation.wrap import balance_score, balance_width
from esolangs.runtime._program import Program

#: The commands raising a cell to -1, 0, 1 and 2.
_CELLS = ("-", "", "+", "++")

#: Read a bit into the cell, leaving the counter below it at 0.
_SUB = "v" + "+" * 6 + "(-^" + "-" * 8 + "v)^"


def egl(truth_table: str, width: int | None = None) -> str:
    """Build an EGL program computing ``truth_table``; ``width`` wraps it."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        return _wrap("2,1:" + "x" * n + ">" + "+" * int(bit) + "=", width)
    projected = input_weights(truth_table, n)
    symmetric = symmetric_lookup(projected)
    # A symmetric table walks one cell a 1 over m + 1 entries
    # ([ablations.symmetric_count]); interchangeable inputs otherwise walk
    # their class's weight over a count a class, in one block alike.
    programs = [_grid(*projected, width, folded=True)]
    if symmetric is not None:
        programs.append(_grid(*symmetric, width))
    else:
        programs += [
            _grid(weights, outputs, width, start=-low)
            for weights, low, outputs in signed_sums(projected)
        ]
    if len(projected[1]) >= 4:
        programs.append(_grid(*projected, width, folded=True, paired=True))
    for rest, lead in _constant_halves(truth_table, n):
        live = input_weights(rest, n - 1)
        # Projection can leave the live grid under the lead's four columns.
        if len(live[1]) >= 4:
            programs.append(_grid(*live, width, folded=True, lead=lead))
        if len(live[1]) >= 8:
            programs.append(_grid(*live, width, folded=True, lead=lead, paired=True))
    programs += [
        _wrap(_split(split), width)
        for split in split_lookups(projected, lambda lookup: len(lookup.table))
    ]
    programs += [
        _wrap(_walked(found, used, n), width) for found, used in walks(truth_table, n)
    ]
    if (stepped := halves_machine(truth_table, n)) is not None:
        programs.append(_wrap(_walked_halves(stepped, n), width))
    return min(programs, key=len)


#: Brainfuck's loop, read and print in EGL.
_FROM_BRAINFUCK = str.maketrans("[],.", "()x=")


def _walked(found: Machine, used: set[int], n: int) -> str:
    """Run a state machine in a five-cell row, one loop pass an input.

    A ``)`` tests its ``(``'s cell and keeps the pointer, so balanced
    brainfuck (:func:`~esolangs.generation.tape_walk.walk_passes`)
    runs as it is; ``=`` prints the answer cell's number.
    """
    body = ">>>>" + walk_passes(found, used, n) + walk_answer(found) + "."
    return "5,1:" + cancelled(body).translate(_FROM_BRAINFUCK)


def _walked_halves(found: Machine, n: int) -> str:
    """Run :func:`_walked` on two halves in step, all read into a column first.

    The column is the byte's, under it: row ``1 + 2 i`` takes input i of the
    first half and the next row the second's.  A pass shifts it up a row.  ``_``
    sends row r to ``n + 1 - r``: row n - 1 to 2, and row n to 1.
    """
    down = "vvx" * (n // 2 - 1)
    shift = "v(-^+v)" * n + "_^"
    body = cancelled(walk_loop(found) + walk_answer(found) + ".")
    walked = body.translate(_FROM_BRAINFUCK).replace("x", shift)
    return f"5,{n + 1}:>vx{down}_x{down}_^>>>{'+' * n}{walked}"


def _guard(weight: int, columns: int) -> str:
    """Read an input and walk ``weight`` if it is 1."""
    return f"x{_SUB}(-{_move(weight, columns)})" if weight else "x"


def _split(split: SplitLookup) -> str:
    """Paint two tables; walk the first, then the second on the first's answer.

    Row 2 holds the first table and the blocks from row 4 the second.  A walk
    ends at an unknown column, so row 3 holds ones right of column 0: a nest of
    guards takes one a step left and stops there.  A one answer walks first,
    sets its flag in row 1 and returns, leaving the second nest nothing to do.
    """
    first, (state, *later) = split.first, (split.state, *split.second.weights)
    table = split.second.table
    lead = max(i for i, weight in enumerate(first.weights) if weight) + 1
    reach = len(first.table) - 1
    powers = sorted(weight for weight in (state, *later) if weight)
    m = len(powers)
    folded = powers == [1 << k for k in range(m)] and len(table) == 1 << m
    columns = 1 << min(m, (m + 3) // 2) if folded else len(table)
    blocks = len(table) // columns
    header = f"{max(reach + 1, columns)},{4 + 3 * blocks}:"

    cells = _units(table)
    pieces = [header, "vv", ">".join(_units(first.table)), "v", "+<" * reach]
    for block in range(blocks):
        row = cells[block * columns : (block + 1) * columns]
        pieces.append(
            "vvv" + ("<" if block % 2 else ">").join(row[:: -1 if block % 2 else 1])
        )
    pieces.append("<" * (columns - 1) * (blocks % 2) + "_^")

    start = -sum(min(weight, 0) for weight in first.weights)
    pieces.append(">" * start)
    pieces.extend(_guard(weight, reach + 1) for weight in first.weights[:lead])
    start = -sum(min(weight, 0) for weight in (state, *later))
    home = "(-<" * reach + ")" * reach
    flag = ">" * start
    pieces.append(f"vv(-v{home}^^{flag}+{'<' * start}v)v{home}^^{flag}")
    pieces.append(f"(-{_move(state, columns)})vvv")
    pieces.extend(_guard(weight, columns) for weight in later[lead:])
    pieces.append("vv=")
    return "".join(pieces)


def _constant_halves(truth_table: str, n: int) -> list[tuple[str, tuple[int, str]]]:
    """The live half and (side, digit) for each constant half of the first input.

    The flags sit at columns 1 and 2, so the live grid needs four columns;
    the caller checks that after projecting the live half.
    """
    half = len(truth_table) // 2
    constant = constant_span_test(truth_table)
    return [
        (
            truth_table[(1 - side) * half : (2 - side) * half],
            (side, truth_table[side * half]),
        )
        for side in range(2 if n >= 3 else 0)
        if constant(side * half, (side + 1) * half)
    ]


def _pairing(table: str) -> tuple[list[str], str]:
    """Return the cells holding two rows each, and their decoder.

    A pair is the window at v + 1 of a de Bruijn word, so the last input
    reads the second answer by adding one.  Each of the four words starting
    anew puts another pair at v = 0; take the one shortest in all.
    """
    rows = [table[i : i + 2] for i in range(0, len(table), 2)]
    counts = Counter(rows)
    options = []
    for word in ("00110", "01100", "11001", "10011"):
        steps = "".join(
            "(-" + ("" if a == b else "^+v" if b == "1" else "^-v")
            for a, b in pairwise(word)
        )
        decoder = "vv+" + "^+v" * (word[0] == "1") + steps + "))))^="
        cell = dict(zip(map("".join, pairwise(word)), _CELLS, strict=True))
        paint = sum(len(cell[pair]) * count for pair, count in counts.items())
        options.append((paint + len(decoder), decoder, cell))
    _, decoder, cell = min(options, key=lambda option: option[0])
    return [cell[row] for row in rows], decoder


def _paint(table: Sequence[str], columns: int) -> list[str]:
    """Header and three-row blocks of ``table``, returning to (0,0)."""
    blocks = len(table) // columns
    pieces = [f"{columns},{3 * blocks}:", "vv"]
    for row in range(blocks):
        cells = table[row * columns : (row + 1) * columns]
        if row % 2:
            cells = cells[::-1]
        step = "<" if row % 2 else ">"
        pieces.append(step.join(cells))
        if row + 1 < blocks:
            pieces.append("vvv")
    # An even block count ends in column0, row3R-1: reflection lands at row1;
    # an odd one ends at the right edge, so both coordinates reflect.
    pieces.append("_^" if blocks % 2 == 0 else "%^<")
    return pieces


def _units(table: str) -> list[str]:
    """One cell a row: an increment for a one."""
    return ["+" if bit == "1" else "" for bit in table]


def _move(weight: int, columns: int) -> str:
    if weight < 0:
        return "<" * -weight
    return "v" * (3 * (weight // columns)) if weight >= columns else ">" * weight


def _grid(
    weights: Sequence[int],
    truth_table: str,
    width: int | None,
    *,
    folded: bool = False,
    lead: tuple[int, str] | None = None,
    paired: bool = False,
    start: int = 0,
) -> str:
    """Paint three-row blocks, then walk by binary or population-count weights.

    With ``lead = (side, digit)`` the grid holds only the first input's live
    half: its bit b sets the counter-row flags (1,1) = 1-b and (1,2) = b; the
    constant arm reads the rest and prints the digit from (1,0), then the live
    arm walks.  Walk reads land on read rows and its counters return to 0, so
    the flags stay clear.

    ``paired`` cells hold two rows (:func:`_pairing`); the last live input,
    of weight 1, picks between them once every input is read.
    """
    cells, decoder = _pairing(truth_table) if paired else (_units(truth_table), "vv=")
    size = len(cells)
    m = size.bit_length() - 1
    # [ablations.trick_prototype_20261102_folded_rows]: minimize W+5R
    # over power-of-two widths analytically; the count reader has one block.
    columns = 1 << min(m, (m + 3) // 2) if folded else size
    pieces = [*_paint(cells, columns), ">" * start]
    if lead is not None:
        side, digit = lead
        reads = "x" * len(weights) + "v" + "+" * int(digit) + "="
        pieces.append(f"x{_SUB}v>+<^(-v>->+<<^)")
        if side:
            pieces.append(f"v>>(-<<^{reads}>>)<(-<^")
        else:
            pieces.append(f"v>(-<^{reads}>)>(-<<^")
    for weight in weights:
        if not weight:
            pieces.append("x")
            continue
        if not paired:
            move = _move(weight, columns)
        elif weight > 1:
            move = _move(weight // 2, columns)
        else:
            move = "vv+^^"
        pieces.append(f"x{_SUB}(-{move})")
    if lead is not None:
        # A paired answer may sit on the live arm's flag: clear it, or the arm
        # runs again.
        decoder += "(-))" if paired else ")"
    pieces.append(decoder)
    return _wrap("".join(pieces), width)


def _wrap(program: str, width: int | None) -> str:
    """Fold the body without splitting the dimension header."""
    if width is None:
        return program
    header, rest = program.split(":", 1)
    header += ":"
    room = max(1, width)
    first = max(0, room - len(header))
    rows = [header + rest[:first]]
    rows.extend(rest[start : start + room] for start in range(first, len(rest), room))
    return "\n".join(rows)


def _balance(default: str) -> str:
    """Return the fold at the balanced width, never narrower than the header.

    The neighbouring widths and ``floor - 1`` never won on 564 tables at
    n=1..12 (``[ablations.balance_width_search]``).
    """
    floor = len(default.partition(":")[0]) + 1
    return min(
        default, _wrap(default, max(floor, balance_width(default))), key=balance_score
    )


def egl_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return egl(request.table, request.width)


def egl_balance_request(request: BalanceRequest) -> Program:
    """Lay out source through the declared balance request interface."""
    return _balance(request.text_source())
