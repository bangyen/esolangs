"""bit~ Boolean program generator: a weighted walk races marked blocks and a loop.

The answers lie three cells apart, and an input moves the tested bit of one read
window 3 cells a unit of its weight, so the pointer ends on the answer of the
sum (:func:`_counted`).  Few weighted sums may decide the table, else the sum is
the row number.

From three essential inputs the marked blocks race it (:func:`_blocks`): an entry
pair takes three cells, a zero sentinel and ``e0`` and ``e0 ^ e1``, half the first
inputs run to planted marks, one a group of pairs, the later ones step, and the
last clears the cell it does not select (n=12 random 1847: 30,960 -> 9,064 chars).  A
table that at most 127 states answer races one loop that moves a one-hot state
(:func:`_walked`; two adjacent ones at n=12: 32,651 -> 309 chars).  Constants drain
the read window and print from the untouched next one.

Size:
    O(T) cells, three per entry pair; n=10 random 1847: 2,624 chars, n=10 and:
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
    if len(table) >= 8:
        programs.append(_blocks(weights, table))
    if (found := machine(truth_table, STATES)) is not None:
        programs.append(_walked(found, n))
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


#: Cells the prologue plants below the blocks: the ``0`` window at 10..17,
#: the ``1`` window at 1..8, and the two walk terminators at 18 and 27.
_WINDOWS = (3, 4, 8, 12, 13, 18, 27)
#: Read into the seven cells left of the sentinel, undo the digit's two ones
#: there and leave the bit on the sentinel.
_READ = "<<<<<<<)>>~>~>>>>"
#: Clear the unselected difference, XOR both pair cells onto the sentinel.
_SELECT = "~" + _READ + "{~<<{~}>>}<{~>~<}<{~>>~<<}>>"
#: From a 1, step three cells left and flip, which runs on over a zero lane
#: and stops on the planted 1 it clears.
_RUN = "{<<<~}"
#: The same past marks, whose flag two cells left sends the run on.
_PAST_MARKS = _RUN + "<<{>>~" + _RUN + "<<}>>"
#: A 1 runs to the first terminator, then both run one terminator on, each to
#: its print window.
_BLOCKS_FINISH = "{" + _PAST_MARKS + "}~" + _PAST_MARKS + "<" * 17 + "("


def _blocks(weights: Sequence[int], table: str) -> str:
    """Pick a block of cells by running to marks, then stepping.

    Entry pairs occupy blocks ``[e0 ^ e1, e0, sentinel]`` on a lane of stride
    3; the sentinels stay zero, so a conditional jump runs once.  A mark on the
    lane and its flag head every group but the first, which starts on a zero.
    The first half of the inputs before the last run past as many marks as their
    place is worth, the others step over the pairs, and the last selects within
    one; its sentinel then holds the entry.
    """
    steps = sum(map(bool, weights)) - 1
    groups = 1 << steps // 2
    size = (1 << steps) // groups
    cells = [*_WINDOWS]
    head = 30
    for group in reversed(range(groups)):
        for index in reversed(range(size)):
            head += 3
            at = 2 * (group * size + index)
            if table[at] != table[at + 1]:
                cells.append(head - 2)
            if table[at] == "1":
                cells.append(head - 1)
        head += 3
        if group:
            cells += [head - 2, head]
    parts = [_plant(cells).lstrip(">"), ">" * (head - cells[-1])]
    rows = 1 << steps
    for weight in weights:
        if not weight:
            parts.append(">)<")
        elif rows == 1:
            parts.append(_SELECT)
        else:
            rows //= 2
            jump = "~".join([_RUN] * (rows // size)) or "<<<" * rows
            parts.append(f"{_READ}{{{jump}}}" + "<<<" * (rows == size))
    return "".join([*parts, _BLOCKS_FINISH])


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
