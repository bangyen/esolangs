"""bit~ Boolean program generator: a weighted walk races marked blocks and a loop.

The answers lie three cells apart, and an input moves the tested bit of one read
window 3 cells a unit of its weight, so the pointer ends on the answer of the
sum (:func:`_counted`).  Few weighted sums may decide the table, else the sum is
the row number.

From three essential inputs the marked blocks race it (:func:`_blocks`): two,
four or eight rows stand beside one zero sentinel, half the first inputs run to
planted marks, one a group of blocks, the later ones step, and the last fold
the block onto one cell (n=12 random 1847: 9,064 -> 7,743 chars, 2026-12-26).
Blocks of eight or sixteen rows also race printing in place: the folded block
is the print window, and a group's mark is its first sentinel (n=12 random
1847: 7,743 -> 7,474 chars, 2026-12-26).  Such a block also races in row
order, a set late input shifting the pointer onto its upper half
(:func:`_shifted`), and a read in a block printed in place undoes its ones only
in cells still in use (n=8 random 1847: 801 -> 723 chars, 2026-12-28).

A table that at most 127 states answer races one loop that moves a one-hot state
(:func:`_walked`; two adjacent ones at n=12: 32,651 -> 309 chars, 2026-12-26).
Constants drain the read window and print from the untouched next one.

Size:
    O(T) cells, nine per eight rows; n=10 random 1847: 2,122 chars, n=10 and:
    233 chars. A counted walk over m interchangeable essential inputs is
    24m+63 characters and 1 a one output; an ignored input is 3, or 16 and
    1 each after the last essential one. Constants: n+17+9b characters and commands,
    23+4b+bl(n+17+9b)+bl(n) written bits, b the answer.
"""

from collections.abc import Sequence
from itertools import pairwise
from typing import cast

from esolangs.generation.helpers import _validate_truth_table, move_text
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import STATES, Machine, machine
from esolangs.generation.projection import input_weights, signed_sum
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

__all__ = ["bit_tilde"]


def bit_tilde(truth_table: str) -> str:
    """Return a bit~ program for a binary, MSB-first ``2**n`` truth table."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        # Reads share one window; the untouched next window holds the answer.
        flips = [2, 3] + ([7] if bit == "1" else [])
        return ")" * n + ">" * 8 + _plant(flips) + "<" * max(flips) + "("
    weights, table = input_weights(truth_table, n)
    programs = [_summed(weights, table)]
    # Eight rows a block from n=10 random, two or four below.
    programs += [
        _blocks(weights, table, low) for low in (1, 2, 3) if 2 << low < len(table)
    ]
    # Eight or sixteen rows fill a print window: the block prints itself.
    programs += [
        _blocks(weights, table, low, in_place=True)
        for low in (3, 4)
        if 2 << low < len(table)
    ]
    if (found := machine(truth_table, STATES)) is not None:
        programs.append(_walked(found, n))
    # Or the block lies in row order and a set input shifts the pointer.
    programs += [
        _shifted(weights, table, low) for low in (3, 4) if 2 << low < len(table)
    ]
    return min(programs, key=len)


def _summed(weights: Sequence[int], table: str) -> str:
    """Count a weighted sum: few may decide the table, else the row number."""
    used = [i for i, weight in enumerate(weights) if weight]
    if (signed := signed_sum(table, len(used))) is not None:
        by_input = dict(zip(used, signed.weights, strict=True))
        weights = [by_input.get(i, 0) for i in range(len(weights))]
        table = signed.outputs
    return _counted(weights, table)


#: From the output at the count: a 1 runs the lane of ones and sets its
#: terminator; then both run the lane, a 0 stopping at the terminator and a 1
#: nine cells on, each eight cells left of its ASCII window.
_COUNTED_FINISH = ">{>{>>>}~<}>{>>>}>>>>>>>>("


def _counted(weights: Sequence[int], outputs: str) -> str:
    """Step 3 cells a unit of a 1's weight, onto the output at the index.

    Every essential read XORs into the window whose low bit is cell
    ``7 + 3c`` at index ``c``.  A read leaves ones at window offsets 2 and
    3 and a set low bit behind; none reaches offset 7 again, so nothing is
    cleaned.  An ignored byte goes into the window eight cells left, which
    holds only cells of lower counts.  Planted first, right to left: the
    ASCII windows, the lane at ``9 + 3i`` with its terminator after a one an
    entry and two more ones beyond, and the table at ``8 + 3c``.
    """
    end = 3 * len(outputs) + 9
    cells = {end + at for at in (3, 6, 10, 11, 19, 20, 24)}
    cells |= {9 + 3 * i for i in range(len(outputs))}
    cells |= {8 + 3 * c for c, bit in enumerate(outputs) if bit == "1"}
    order = sorted(cells, reverse=True)
    parts = ["~", *("<" * (a - b) + "~" for a, b in pairwise(order))]
    # From the low bit of the window at count 0.
    at = order[-1] - 7
    for weight in weights:
        if not weight:
            parts.append(_move(at, -8) + ")")
            at = -8
            continue
        # A negative weight steps on a 0: the low bit is flipped first.
        flip = "~" * (weight < 0)
        parts.append(f"{_move(at, -7)}){'>' * 7}{flip}{{{'>>>' * abs(weight)}}}")
        at = 0
    return "".join(parts) + _move(at, 0) + _COUNTED_FINISH


#: Read into the seven cells left of the sentinel, undo the digit's two ones
#: there and leave the bit on the sentinel.
_READ = "<<<<<<<)>>~>~>>>>"
#: A block printed in place keeps only the cells still in use: before the
#: last input none (its ones lie in cells 4 and 5 left of the sentinel, which
#: :data:`_IN_PLACE` clears), before the one ahead of it cell 4 alone (cell 5 is
#: outside the four cells the fold of two rows uses).
_LIVE_READS = {1: "<<<<<<<)>>>>>>>", 2: "<<<<<<<)>>>~>>>>"}
#: Cells left of the first block of :func:`_shifted`: its pointer ends up to
#: seven cells left of the sentinel and prints the eight cells left of that,
#: so nothing reaches left of where the program starts (the page names no edge).
_PAD = 6


def _planted_block(rows: str) -> list[int]:
    """Return the cells left of a sentinel, nearest first, that hold a one.

    The half a set input picks is kept as its difference from the other.
    """
    if len(rows) == 1:
        return [1] * int(rows)
    half = len(rows) // 2
    low, high = rows[:half], rows[half:]
    changed = "".join(str(int(a != b)) for a, b in zip(low, high, strict=True))
    return _planted_block(low) + [half + at for at in _planted_block(changed)]


def _select(half: int) -> str:
    """At a set sentinel, clear it and add a block's upper half to its lower."""
    code, at = "~", 0
    for cell in range(half + 1, 2 * half + 1):
        code += f"{'<' * (cell - at)}{{~{'>' * half}~{'<' * half}}}"
        at = cell
    return code + ">" * at


def _shifted(weights: Sequence[int], table: str, low: int) -> str:
    """Print a block in place, its rows in order, a set late input moving on.

    Row ``r`` of a block is the cell ``r + 1`` left of the sentinel.  An input
    with ``h`` rows left picks the upper half by stepping ``h`` cells left and
    clearing the cell there, the last row of the lower half, so the loop ends on
    it as the new sentinel; a 0 keeps the lower half.
    """
    return _blocks(weights, table, low, in_place=True, shifted=True)


def _blocks(
    weights: Sequence[int],
    table: str,
    low: int,
    *,
    in_place: bool = False,
    shifted: bool = False,
) -> str:
    """Pick a block of ``2**low`` rows by running to marks, then stepping.

    A block is its rows left of a sentinel, on a lane of zeros, so a conditional
    jump runs once.  A mark on the lane and its flag two cells left head every
    group but the first, which starts on a zero.  Half the inputs before the last
    ``low`` run past as many marks as their place is worth, the others step over
    the blocks, and the last fold the block onto its first cell
    (:func:`_select`).  A 1 there runs to the first terminator, then both run one
    terminator on, each to its print window.

    ``in_place`` (eight rows or more) plants no windows, terminators or flags: a
    group's mark is its first block's sentinel, which a run stops on and clears.
    The folded block is the print window, its answer the low bit once the rest
    of the block is cleared and offsets 2 and 3 set (:data:`_IN_PLACE`).
    ``shifted`` plants the rows as they are and moves the pointer instead
    (:func:`_shifted`).
    """
    kept = sum(map(bool, weights))
    steps = kept - low
    groups = 1 << steps // 2
    size = (1 << steps) // groups
    stride = (1 << low) + 1
    # The windows of "1" and "0" end a cell short of their terminators.
    apart = stride * -(-9 // stride)
    head = 2 * apart + 9
    cells = [3, 4, 8, apart + 3, apart + 4, apart + 9, head]
    if in_place:
        head, cells = _PAD * shifted, []
    for group in reversed(range(groups)):
        for index in reversed(range(size)):
            head += stride
            at = (group * size + index) << low
            block = table[at : at + stride - 1]
            planted = (
                [1 + row for row, bit in enumerate(block) if bit == "1"]
                if shifted
                else _planted_block(block)
            )
            cells += [head - cell for cell in reversed(planted)]
        if in_place:
            cells += [head] * bool(group)
            continue
        head += stride
        if group:
            cells += [head - 2, head]
    # From a 1, step a block left and flip, which runs on over a zero lane and
    # stops on the planted 1 it clears; a mark's flag sends the run on.
    run = f"{{{'<' * stride}~}}"
    past = f"{run}<<{{>>~{run}<<}}>>"
    parts = [_plant(cells), ">" * (head - cells[-1])]
    rows = 1 << kept
    for weight in weights:
        if not weight:
            parts.append(">)<")
            continue
        rows //= 2
        blocks = rows >> low
        if not blocks:
            read = _LIVE_READS.get(rows, _READ) if in_place else _READ
            fold = f"{'<' * rows}{{~}}" if shifted else _select(rows)
            parts.append(f"{read}{{{fold}}}")
            continue
        jump = "~".join([run] * (blocks // size)) or "<" * (stride * blocks)
        # A run stops on a mark slot, a stride right of the group's first block.
        slot = blocks == size and not in_place
        parts.append(f"{_READ}{{{jump}}}" + "<" * (stride * slot))
    if in_place:
        return "".join([*parts, _IN_PLACE])
    finish = f"<{{~>~<}}>{{{past}}}~{past}" + "<" * (apart + 8) + "("
    return "".join([*parts, finish])


#: From the sentinel, a folded block's cells 2 to 8 hold zeros or the halves an
#: input of 0 left: clear them, set cells 5 and 6 and print cells 8 to 1.
_IN_PLACE = "<<{~}<{~}<{~}<{~}~<{~}~<{~}<{~}("


def _walked(found: Machine, n: int) -> str:
    """Run a state machine, one loop pass an input, a frame a pass.

    A frame is a flag (1 while a pass is left), a cell a state, the live one
    set, and the read window; a pass clears its state and sets the next
    frame's, so the pointer's drift is the input count.
    """
    window = len(found.answers) + 1
    # The last flag first, so planting ends on the first frame.
    flags = ("<" * (window + 8)).join("~" * n)
    start = _move(0, 1 + found.start) + "~" + _move(1 + found.start, 0)
    return f"{flags}{start}{{{_pass(found)}}}{_answered(found.answers, window)}"


def _pass(found: Machine) -> str:
    """Return one pass of :func:`_walked`, from a frame's flag to the next one's."""
    states = len(found.answers)
    window = states + 1
    bit, frame = window + 7, window + 8
    code = [_move(0, window), ")"]
    at = window

    def go(cell: int) -> None:
        nonlocal at
        code.append(_move(at, cell))
        at = cell

    for state, (zero, one) in enumerate(zip(*found.moves, strict=True)):
        if zero is None and one is None:
            continue
        low = frame + 1 + (zero if zero is not None else cast(int, one))
        high = low if one is None else frame + 1 + one
        go(1 + state)
        code.append("{~")
        go(low)
        code.append("~")
        if high != low:
            # A one moves the mark; spending the bit ends this loop.
            go(bit)
            code.append("{~")
            go(low)
            code.append("~")
            go(high)
            code.append("~")
            go(bit)
            code.append("}")
        go(1 + state)
        code.append("}")
    go(frame)
    return "".join(code)


def _answered(answers: Sequence[bool | None], window: int) -> str:
    """Print a one-hot state's answer from the cell before the states.

    "0" is offsets 2 and 3 of a window, "1" also offset 7.
    """
    code = []
    at = 0

    def go(cell: int) -> None:
        nonlocal at
        code.append(_move(at, cell))
        at = cell

    go(window + 2)
    code.append("~>~")
    at += 1
    for state, answer in enumerate(answers):
        if answer:
            go(1 + state)
            code.append("{~")
            go(window + 7)
            code.append("~")
            go(1 + state)
            code.append("}")
    go(window)
    return "".join(code) + "("


def _move(here: int, there: int) -> str:
    return move_text(here, there, ">", "<")


def _plant(cells: Sequence[int]) -> str:
    """Walk right to each ascending cell and flip it with ``~``."""
    return "".join(">" * (b - a) + "~" for a, b in pairwise([0, *cells]))


def bit_tilde_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return bit_tilde(request.table)
