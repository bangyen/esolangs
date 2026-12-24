"""Vertical bar Boolean generator: a table on the tape, read at a weighted offset.

Two rows.  The table's complement is written one cell an index, the index 0
cell last, parking the pointer just above it: row 0 writes the first half
and turns down, and row 1 writes the rest leftward and wraps round into the
detours, which are laid out turned 180 degrees.  Each input with
weight ``w`` then writes its bit and tests it; a 1 turns into the other
row, which runs back, moves the pointer ``w`` cells down, and turns back
just before the test, now reading 0.  The pointer ends one cell
above its table cell, so the scratch it wrote never covers the cell read.

The last ``?`` reads the complement: a 1 turns onto a ``0`` and loops in
that column; a 0 passes into a ``?1?`` over ``?1?`` square, which it
enters by writing 1.  Either loop keeps the pointer still, on the answer.
Every cell is written before it is read, so the answers do not depend on
the tape's unstated starting value.

Balanced, a decision tree folded square (:func:`_tree`) replaces it once
squarer: the detours are straight runs of up to T/2 cells.

Interchangeable inputs share a weight, so a symmetric table writes its
answers by count.

Where the trailing inputs leave only two tables, one lookup finds which; the
detour test then reads that cell and writes one of two second tables below it
(:func:`_split`), and so on down a chain (three random 5-input tables xored:
3,030 -> 1,230 chars).

A table few states answer also races a walk from the last input: the state is
one-hot cells, a detour a state writes where each input's bit leads from it,
and the input's detour picks the entry (:func:`_walk`): n=12 two adjacent
ones 2,512 chars against 16,590.

Size:
    O(T) characters: as one lookup 4*2^k+12k+4n+14 for k >= 1 inputs of
    nonzero weight, 2 less for each ignored input after the last read one
    (2n+18 for none); at most 4T+16n+14.  n=4 parity: 106 chars.
"""

from collections.abc import Sequence

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.machine import Machine, machine
from esolangs.generation.projection import (
    SignedSum,
    SplitLookup,
    chained_lookups,
    input_weights,
    read_at,
    reflected_table,
    signed_sums,
)
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import (
    InputSlot,
    TemplateLayout,
    TemplateToken,
    layout_fragments,
)
from esolangs.generation.token_balance import rendered_side
from esolangs.languages.vertical_bar.descriptor import PAIR

_INPUT = InputSlot(1, PAIR)
_COMPLEMENT = str.maketrans("01", "10")


def _layout(truth_table: str) -> TemplateLayout:
    n = _validate_truth_table(truth_table)
    lookup = input_weights(truth_table, n)
    # Interchangeable inputs share a weight, a class of g a digit of g + 1
    # values: majority at n=12 16,590 -> 282 chars.
    plain = SignedSum(lookup.weights, 0, lookup.table)
    drawn = [_drawn(found) for found in (plain, *signed_sums(lookup))]
    # Execution takes the last input first, so the split is of the table
    # with its inputs reversed.
    drawn += [
        _split(split)
        for split in chained_lookups(
            input_weights(reflected_table(truth_table, n), n),
            lambda found: len(found.table) + sum(map(abs, found.weights)),
        )
    ]
    # Execution takes the last input first, and so does the machine.
    if found := machine(read_at(truth_table, list(range(n - 1, -1, -1)), n)):
        drawn.append(_walk(found, n))
    return min(drawn, key=lambda layout: len(layout.source))


#: Top-row code and, under it, its row-0 columns.
type _Part = tuple[list[TemplateToken], list[str]]


def _detour(test: TemplateToken, body: str) -> _Part:
    """Test ``test``'s cell and, on a 1, run ``body`` in the other row.

    ``body`` is any code of odd length, free of turns, that ends ``0``,
    ``>1``: the return path steps back onto the 0 and passes the test.
    """
    pad = "><" * ((len(body) - 1) // 2)
    return [test, ">0?<" + pad + "?"], ["   ?" + body[::-1] + "?"]


def _reads(weights: Sequence[int]) -> _Part:
    """Read the inputs, the last first: rotated, the slots read left to right."""
    top: list[TemplateToken] = []
    bottom = []
    for weight in reversed(weights):
        if not weight:
            # An ignored input's write is overwritten; the 0 keeps slots apart.
            top += [_INPUT, "0"]
            bottom.append("  ")
            continue
        # Down ``weight``, clear the landing cell, and set the one above for
        # the two turns back.  An odd body gets a ``?`` that reads the cleared
        # cell.  A negative weight goes up on a 1, then down either way.
        span = abs(weight)
        body = "<>"[weight < 0] * span + "0" + "?" * (span % 2) + ">1"
        over, under = _detour(_INPUT, body)
        top += over
        bottom += under
        if weight < 0:
            top.append("<" * span)
            bottom.append(" " * span)
    return top, bottom


def _writes(table: str) -> str:
    """Write ``table``'s complement: entry i ends i + 1 cells below the pointer."""
    return ">".join(table[::-1].translate(_COMPLEMENT)) + ">"


def _split(splits: Sequence[SplitLookup]) -> TemplateLayout:
    """Find a bit, then write the next table it picks and read that, in turn."""
    first = splits[0].first.weights
    lead = max(i for i, weight in enumerate(first) if weight) + 1
    top, bottom = _reads(first[:lead][::-1])
    for split in splits:
        # Each row is written downward from the bit's cell, and the pointer
        # returns there; the bit's cell holds its complement, so a 1 runs the
        # detour and overwrites the bit-1 row with the bit-0 row.
        clear, held = (
            "".join("<" + bit for bit in row.translate(_COMPLEMENT)) + ">" * len(row)
            for row in split.blocks()
        )
        top.append("<" + held)
        bottom.append(" " * (len(held) + 1))
        second = split.second.weights
        stop = len(second)
        if split is not splits[-1]:
            stop = max(i for i, weight in enumerate(second) if weight) + 1
        body = clear + "0" + "?" * (len(clear) % 2) + ">1"
        for over, under in (_detour(" ", body), _reads(second[lead:stop][::-1])):
            top += over
            bottom += under
        lead = stop
    return _closed(splits[0].first.table, top, bottom)


def _walk(found: Machine, n: int) -> TemplateLayout:
    """Walk ``found``, the state one-hot in the cells from the pointer down.

    With the pointer at ``p`` and ``S`` states, the next entries are written
    from ``p - 2S``, the bit-0 one first; state 0's outright, and each other
    state's by a detour its cell drives.  That leaves the pointer at ``p - S``,
    and the input's detour, started one up, moves it an entry down on a 1; the
    pointer then goes to the entry, the next state's cells.  The last entries
    are one cell, the answer's complement, read where the pointer ends.
    """
    states = len(found.moves[0])
    top: list[TemplateToken] = []
    bottom: list[str] = []

    def run(code: str) -> None:
        top.append(code)
        bottom.append(" " * len(code))

    for stage in range(n):
        last = stage == n - 1
        width = 1 if last else states
        entries = []
        for state in range(states):
            cells = ""
            for bit in (0, 1):
                to = found.moves[bit][state]
                if last:
                    one = to is not None and found.answers[to]
                    cells += "0" if one else "1"
                else:
                    cells += "".join("1" if to == t else "0" for t in range(states))
            entries.append("<".join(cells))
        back = len(entries[0]) // 2
        if stage == 0:
            down = 2 * states
            run("<" * down + entries[found.start] + ">" * (down + back) + "<" * states)
        else:
            down = 2 * states
            run("<" * down + entries[0] + ">" * (down + back) + "<")
            for state in range(1, states):
                down = 2 * states - state
                code = "<" * down + entries[state] + ">" * (down + back)
                over, under = _detour(" ", code + "0" + "?" * (len(code) % 2) + ">1")
                top.extend(over)
                bottom.extend(under)
                run("<")
        run(">")
        over, under = _reads([width])
        top.extend(over)
        bottom.extend(under)
        run("<" * (states if last else states + 1))
    return _closed("0", top, bottom)


def _drawn(lookup: SignedSum) -> TemplateLayout:
    """Draw the table's writes and a detour an input."""
    top, bottom = _reads(lookup.weights)
    return _closed(lookup.outputs, top, bottom)


def _closed(table: str, top: list[TemplateToken], bottom: list[str]) -> TemplateLayout:
    """Write ``table`` ahead of the parts, and read the cell they reach."""
    writes = _writes(table)
    top.append("<??1?" + writes[0])
    bottom.append(" 0?1?")
    width = sum(map(len, top))
    # The writes fold: row 0 runs its half rightward and ``1?`` turns down into
    # row 1, which runs the rest leftward and wraps into the detours, turned
    # 180 degrees.  The ``1`` lands on a cell the next write covers.
    first = writes[: (len(table) + 1) & ~1]
    folded = writes[len(first) :][::-1].rjust(len(first) + 1) + "?"
    rotated = (part[::-1] if isinstance(part, str) else part for part in top[::-1])
    row0 = first + "1?" + "".join(bottom).ljust(width)[::-1]
    return layout_fragments((row0.rstrip(), "\n", folded, *rotated))


def vertical_bar(truth_table: str) -> str:
    """Return the program with every input 0 (the template's zero fill)."""
    return _layout(truth_table).source.replace("$", PAIR[0])


def vertical_bar_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)


# Tree leaves: write 0 to pass the first ``?``, then a loop whose ``?``s read
# 1.  The run first repeats at the cell after the last write: a 0 leaf
# writes 0 there and 1 after, so the pointer's cell is the leaf's bit.
_LEAVES = {"0": ("0?01?", " ?  ?"), "1": ("0?11?", " ?  ?")}


def _shapes(n: int) -> list[tuple[int, int, bool]]:
    """Height, width and stacking of a subtree over ``h`` inputs, by ``h``.

    Its entry is the node ``?`` at (0, 0), heading right; column -1 holds
    counter-clockwise bends below row 0.  Stacked, the 1-child sits under
    the 0-child; otherwise beside it, under a row-0 corridor.  Each depth
    takes the squarer, so the area grows as T.
    """
    shapes = [(2, 5, False)]
    for _ in range(n):
        height, width, _ = shapes[-1]
        stacked = (2 * height, width + 2, True)
        beside = (height + 1, 2 * width + 5, False)
        shapes.append(min(stacked, beside, key=lambda s: rendered_side(s[1], s[0])))
    return shapes


def _tree(truth_table: str) -> TemplateLayout:
    """A decision tree: input i's bit is read once, so its cell is free scratch.

    The inputs go on cells 0..n-1; each node reads one and moves right.  A
    turn after a read needs only that cell set to 1, and a counter-clockwise
    bend is three ``?``s in a 2x2 block.  The 1-branch turns down at the
    node and is already on a 1.
    """
    n = _validate_truth_table(truth_table)
    shapes = _shapes(n)
    prefix = len(">".join("$" * n)) + n - 1
    height, width, _ = shapes[n]
    grid = [[" "] * (prefix + 1 + width) for _ in range(height)]

    def cell(row: int, col: int, char: str) -> None:
        grid[row][col] = char

    def place(h: int, row: int, col: int, index: int) -> None:
        if not h:
            for dr, line in enumerate(_LEAVES[truth_table[index]]):
                for dc, char in enumerate(line):
                    cell(row + dr, col + dc, char)
            return
        child_height, child_width, _ = shapes[h - 1]
        stacked = shapes[h][2]
        zero, one = 2 * index, 2 * index + 1
        cell(row, col, "?")
        if stacked:
            cell(row, col + 1, ">")
            place(h - 1, row, col + 2, zero)
            bend = row + child_height + 1
            for r, c in ((bend, col), (bend, col - 1), (bend - 1, col - 1)):
                cell(r, c, "?")
            cell(bend - 1, col + 1, ">")
            place(h - 1, bend - 1, col + 2, one)
            return
        for r, c in ((row + 2, col), (row + 2, col - 1), (row + 1, col - 1)):
            cell(r, c, "?")
        cell(row + 1, col + 1, ">")
        place(h - 1, row + 1, col + 2, one)
        turn = col + child_width + 3
        cell(row, col + 1, "1")
        for r, c in (
            (row, turn),
            (row + 2, turn),
            (row + 2, turn - 1),
            (row + 1, turn - 1),
        ):
            cell(r, c, "?")
        cell(row + 1, turn + 1, ">")
        place(h - 1, row + 1, turn + 2, zero)

    place(n, 0, prefix + 1, 0)
    lines = ["".join(row).rstrip() for row in grid]
    head: list[TemplateToken] = []
    for i in range(n):
        head += [">"] * bool(i) + [_INPUT]
    head.append("<" * (n - 1) + lines[0][prefix:])
    # The start cell runs first: it must be a no-op.
    if len(lines[0]) == max(map(len, lines)):
        head.append(" ")
    return layout_fragments((*head, "\n", "\n".join(lines[1:])))


def vertical_bar_balance_request(request: BalanceRequest) -> TemplateLayout:
    """The default layout or a decision tree folded square, whichever is squarer."""
    default = request.template_source()
    tree = _tree(request.table)

    def score(layout: TemplateLayout) -> tuple[int, int]:
        rows = layout.source.split("\n")
        return rendered_side(max(map(len, rows)), len(rows)), len(layout.source)

    return min(default, tree, key=score)
