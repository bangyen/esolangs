"""bit~ Boolean program generator: split planting and three-cell weighted jumps.

A block is a zero sentinel and the two cells ``e0``, ``e0 ^ e1`` of an entry
pair; the sentinel lane has stride 3, so the one-shot jump loops land on a zero
cell and each walk is 1.5 cells an entry, not 2 ([ablations.block_lane]). The
first essential input is read between planting the two table halves; its one
path skips the upper half. The next inputs run to planted marks, one a group of
blocks, and later weighted jumps select a block; the last input clears the cell
it does not select. The minority ``e0`` is planted, the print windows swapped
when it is 0 ([ablations.minority_planting]).  An affine table XORs its inputs
into one window instead ([ablations.xor_window]).  Inputs the table cannot tell
apart share a weight in a counted walk (:func:`_counted`): the tested bit of
one read window moves 3 cells a unit of a 1's weight, so the position is a
count a class ([ablations.class_weights]).  Where the leading inputs leave only
two tables, one walk counts to which and a second steps on that bit
(:func:`_split`), and so on down a chain (three random 5-input tables xored:
6,531 -> 1,324 chars).  A table that at most 127 states answer races one loop
that moves a one-hot state (:func:`_walked`; two adjacent ones at n=12: 6,297
-> 309 chars), or takes two numbers' bits in step (:func:`_paired_walk`; a < b
1,218 -> 292). Constants drain the affine window and print from the untouched
next one. A constant half of the first input guards the other half's program
behind flags left of the origin; with neither half constant, a constant quarter
branches to each half's program.

Size:
    O(T) cells, three per entry pair; n=10 random 1847: 2,583 chars, n=10 and:
    216 chars. A counted walk over m interchangeable essential inputs is
    24m+63 characters and 1 a one output; an ignored input is 3, or 16 and
    1 each after the last essential one. Constants: n+17+9b characters and commands,
    23+4b+bl(n+17+9b)+bl(n) written bits, b the answer.
"""

from collections.abc import Sequence
from functools import partial
from itertools import groupby, pairwise
from typing import cast

from esolangs.generation.algebraic import affine_form
from esolangs.generation.helpers import (
    _validate_truth_table,
    constant_span_test,
    move_text,
)
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import Machine, paired
from esolangs.generation.projection import (
    SignedSum,
    SplitLookup,
    chained_lookups,
    essential_inputs,
    input_weights,
    read_at,
    signed_sums,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.tape_walk import walks
from esolangs.runtime._program import Program

__all__ = ["bit_tilde"]


#: Cells the prologue plants below the table: the ``0`` window at 10..17,
#: the ``1`` window at 1..8, and the two walk terminators at 18 and 27.
_BIT_TILDE_PLANTED = (3, 4, 8, 12, 13, 18, 27)
#: The windows swapped (``0`` at 1..8, ``1`` at 10..17) for a table planted
#: by its zeros, when ones are the majority ([ablations.minority_planting]).
_BIT_TILDE_SWAPPED = (3, 4, 12, 13, 17, 18, 27)

#: From a 1, step three cells left and flip, which runs on over a zero lane
#: and stops on the planted 1 it clears.
_BIT_TILDE_RUN = "{<<<~}"
#: Read the selector, clear the unselected difference, XOR both pair cells.
_SELECTOR = "~" + "<" * 7 + ")" + ">" * 7 + "{~<<{~}>>}<{~>~<}<{~>>~<<}>>"
#: Route the selected bit along the sentinel lane to its print window: a 1
#: runs to the first terminator, then both run one terminator on.
_FINISH = _BIT_TILDE_RUN + "~" + _BIT_TILDE_RUN + "<" * 17 + "("
#: The same past marks, whose flag two cells left sends the run on.
_PAST_MARKS = _BIT_TILDE_RUN + "<<{>>~" + _BIT_TILDE_RUN + "<<}>>"
_FINISH_MARKED = "{" + _PAST_MARKS + "}~" + _PAST_MARKS + "<" * 17 + "("


def bit_tilde(truth_table: str) -> str:
    """Return a bit~ program for a binary, MSB-first ``2**n`` truth table.

    Entry pairs occupy blocks ``[e0 ^ e1, e0, sentinel]`` on a lane of stride
    3; the sentinels stay zero so weighted conditional left jumps run once.
    Each read XORs its bit into the sentinel; Horner-weighted jumps select the
    block, the last input selects within it, and the sentinel then holds the
    entry. Its bit selects one of two walks, whose final positions print
    distinct eight-cell windows planted as ASCII zero and one in the prologue.
    An opening move is dropped: on a uniform two-way tape it only
    relabels cells.
    """
    best = _program(truth_table).lstrip("<>")
    n = _validate_truth_table(truth_table)
    projected = input_weights(truth_table, n)
    # A lone essential input is its own count.
    halves = map(_split, chained_lookups(projected, lambda stage: len(stage.table)))
    programs = [best, *map(_counted, signed_sums(projected)), *halves]
    programs += [_walked(*walk, n) for walk in walks(truth_table, n)]
    if n % 2 == 0 and (found := paired(truth_table, n)):
        programs.append(_paired_walk(found, n))
    return min(programs, key=len)


#: From the output at the count: a 1 runs the lane of ones and sets its
#: terminator; then both run the lane, a 0 stopping at the terminator and a 1
#: nine cells on, each eight cells left of its ASCII window.
_COUNTED_FINISH = ">{>{>>>}~<}>{>>>}>>>>>>>>("


def _counted(lookup: SignedSum) -> str:
    """Step 3 cells a unit of a 1's weight, onto the output at the index.

    Every essential read XORs into the window whose low bit is cell
    ``7 + 3c`` at index ``c``.  A read leaves ones at window offsets 2 and
    3 and a set low bit behind; none reaches offset 7 again, so nothing is
    cleaned.  An ignored byte goes into the window eight cells left, which
    holds only cells of lower counts.  Planted first, right to left: the
    ASCII windows, the lane at ``9 + 3i`` with its terminator after a one an
    entry and two more ones beyond, and the table at ``8 + 3c``.
    """
    weights, _, outputs = lookup
    planting, at = _planted(_counted_cells(outputs))
    reads, at = _steps(weights, at)
    return planting + reads + _move(at, 0) + _COUNTED_FINISH


def _counted_cells(outputs: str) -> set[int]:
    """Return the cells :func:`_counted` plants for ``outputs``."""
    m = len(outputs) - 1
    end = 3 * m + 12
    return {
        *_block_cells(outputs),
        *(end + at for at in (3, 6, 10, 11, 19, 20, 24)),
    }


def _block_cells(outputs: str) -> set[int]:
    """Return the table and the lane."""
    cells = {8 + 3 * c for c, bit in enumerate(outputs) if bit == "1"}
    return cells | {9 + 3 * i for i in range(len(outputs))}


def _planted(cells: set[int]) -> tuple[str, int]:
    """Plant right to left; return where that leaves the pointer.

    The position is from the low bit of the window at count 0.
    """
    parts, at = [], max(cells)
    for cell in sorted(cells, reverse=True):
        parts.append("<" * (at - cell) + "~")
        at = cell
    return "".join(parts), at - 7


def _steps(weights: tuple[int, ...], at: int) -> tuple[str, int]:
    """Read each input and step its weight; return where the pointer is."""
    parts = []
    for weight in weights:
        offset = -7 if weight else -8
        parts.append(_move(at, offset) + ")")
        at = offset
        if weight:
            # A negative weight steps on a 0: the low bit is flipped first.
            flip = "~" * (weight < 0)
            parts.append(_move(at, 0) + flip + "{" + ">>>" * abs(weight) + "}")
            at = 0
    return "".join(parts), at


#: From the first table's bit: a 1 sets the lane's terminator, which holds it.
#: Both then stop three or no cells past it, meet at nine past, clear the one
#: that met them and return to it.
_HELD = ">{>{>>>}~<}>{>>>}>>>>>>{>>>}<<<~<<<<<<"


def _split(splits: Sequence[SplitLookup]) -> str:
    """Count to a bit, then step on it into the next table, down the chain.

    The bit is left on the lane's terminator, which is the next walk's low
    bit at count 0: no read, one step of ``far``
    (:func:`~esolangs.generation.projection.chained_lookups`).
    """
    weights = splits[0].first.weights
    table = splits[0].first.table
    cut = max(i for i, weight in enumerate(weights) if weight) + 1
    end = 3 * len(table) + 9
    cells = _block_cells(table) | {end + 6}
    later: list[str] = []
    shift, last = end - 7, 0
    for split in splits:
        low, high = split.blocks()
        far = max(len(low), 3)
        outputs = low.ljust(far, "0") + high
        rest = split.second.weights
        final = split is splits[-1]
        stop = len(rest) if final else max(i for i, w in enumerate(rest) if w) + 1
        steps, last = _steps(rest[cut:stop], 0)
        later += ["{" + ">>>" * far + "}", steps, _move(last, 0)]
        cut = stop
        if final:
            cells |= {shift + cell for cell in _counted_cells(outputs)}
        else:
            # The next table starts at this one's terminator, a one past it.
            end = 3 * len(outputs) + 9
            cells |= {shift + cell for cell in _block_cells(outputs) | {end + 6}}
            shift += end - 7
            later.append(_HELD)
    planting, at = _planted(cells)
    reads, at = _steps(weights[: max(i for i, w in enumerate(weights) if w) + 1], at)
    # The meeting cell is below every cell of the next table.
    return "".join([planting, reads, _move(at, 0), _HELD, *later]) + _COUNTED_FINISH


def _walked(found: Machine, used: set[int], n: int) -> str:
    """Run a state machine, one loop pass an input it moves on, a frame a pass.

    A frame is a flag (1 while a pass is left), a cell a state, the live one
    set, and the read window; a pass clears its state and sets the next
    frame's, so the pointer's drift is the input count.  Ignored inputs are
    read into the window just left of the frame, which is spent.  Between two
    loops the frame's flag is planted 0 and set after those reads.
    """
    states = len(found.answers)
    window = states + 1
    frame = window + 8
    runs = [
        (kept, len(list(run))) for kept, run in groupby(range(n), used.__contains__)
    ]
    bounds, passes = set[int](), 0
    for at, (kept, length) in enumerate(runs):
        if kept:
            passes += length
            if at + 2 < len(runs):
                bounds.add(passes)
    # The last flag first, so planting ends on the first frame.
    flags = [i for i in reversed(range(passes)) if i not in bounds]
    code = ["~", *("<" * (frame * (a - b)) + "~" for a, b in pairwise(flags))]
    code += [_move(0, 1 + found.start), "~", _move(1 + found.start, 0)]
    loop = "{" + _pass(found) + "}"
    done = 0
    for kept, length in runs:
        if kept:
            code.append("~" * (done in bounds) + loop)
            done += length
        else:
            code.append("<" * 8 + ")" * length + ">" * 8)
    return "".join(code) + _answered(found.answers, window)


def _paired_walk(found: Machine, n: int) -> str:
    """Walk the halves of ``n`` even inputs in step, ``found`` taking a bit of each.

    A frame is a flag, a cell a state and two read windows, a cell apart: a
    digit leaves its two first cells alone, so the first two may be states', and
    the two last cells hold the bits.  The first number is read down the frames
    as their flags are planted; a loop goes back to the first.
    """
    states, half = len(found.answers), n // 2
    frame = states + 8
    window = frame - 9
    code = [f"~{_move(0, window)}){_move(window, frame)}" * half]
    code += [_move(frame, 0), "{", _move(frame, 0), "}", _move(0, frame)]
    code += [_move(0, 1 + found.start), "~", _move(1 + found.start, 0)]
    code += ["{", _paired_pass(found), "}"]
    return "".join(code) + _answered(found.answers, states + 1)


def _paired_pass(found: Machine) -> str:
    """Return one pass of :func:`_paired_walk`, from a flag to the next one."""
    frame = len(found.answers) + 8
    code = [_move(0, frame - 8), ")"]
    at = frame - 8

    def go(cell: int, text: str) -> None:
        nonlocal at
        code.append(_move(at, cell) + text)
        at = cell

    for state, halves in enumerate(zip(*found.moves, strict=True)):
        seen = [to for to in halves if to is not None]
        if not seen:
            continue
        # A move that no row makes goes where another does.
        none, second, first, both = (
            frame + 1 + (seen[0] if to is None else to) for to in halves
        )
        one, other = frame - 2, frame - 1
        if none == first:
            # The first bit matters beside a set second one alone, if at all.
            one, other, first, second = other, one, second, first
        go(1 + state, "{~")
        go(none, "~")
        if first != none or both != second:
            go(one, "{~")
            if first != none:
                go(none, "~")
                go(first, "~")
            if both != first or second != none:
                # Spent here, so the test below passes it by.
                go(other, "{~")
                if both != first:
                    go(first, "~")
                    go(both, "~")
                go(other, "}")
            go(one, "}")
        if second != none:
            go(other, "{~")
            go(none, "~")
            go(second, "~")
            go(other, "}")
        go(1 + state, "}")
    go(frame, "")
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


def _move(here: int, there: int) -> str:
    return move_text(here, there, ">", "<")


def _program(truth_table: str, *, branch: bool = True) -> str:
    """Build the planted lookup, or the XOR window for an affine table.

    ``branch=False`` leaves out :func:`_branched`, whose end the next arm's
    ``>{`` does not skip, here and in a fold's live arm, which ends the fold.
    """
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        # Reads share one window; the untouched next window holds the answer.
        flips = [2, 3] + ([7] if bit == "1" else [])
        return ")" * n + ">" * 8 + _plant(flips) + "<" * max(flips) + "("
    programs = [_lookup(truth_table, n)]
    if (form := affine_form(truth_table, n)) is not None:
        programs.append(_xor_window(form.bias, form.coefficients))
    programs.extend(
        _folded(rest, side, digit, n, branch=branch)
        for rest, side, digit in _constant_halves(truth_table, n)
    )
    if branch and _constant_quarter(truth_table, n):
        programs.append(_branched(truth_table))
    return min(programs, key=len)


def _constant_quarter(truth_table: str, n: int) -> bool:
    """Whether a quarter of the first two inputs is constant and neither half is."""
    quarter = len(truth_table) // 4
    constant = constant_span_test(truth_table)
    if n < 3 or constant(0, 2 * quarter) or constant(2 * quarter, 4 * quarter):
        return False
    return any(constant(q * quarter, (q + 1) * quarter) for q in range(4))


def _branched(truth_table: str) -> str:
    """Branch on the first input to each half's own program.

    The half holding the constant quarter folds it on the second input.  The
    lead leaves flags -2 = 1-b and -1 = b and its window -10..-4 at 0011000;
    a nested fold's lead XORs its byte over that window, leaving just its bit
    at -3, and its digit window -20..-13 is untouched, so both arms start at
    the origin.  The first arm ends on a print window's leading 0, whose
    right neighbour is 0 too, so the second arm's ``>{`` skips; a branched
    first arm would end elsewhere, so it is never one.
    """
    half = len(truth_table) // 2
    return "".join(
        [
            "<<~" + "<" * 8 + ")" + ">" * 7 + "{~>~>~<<}",
            ">{~>>" + _program(truth_table[:half], branch=False) + "}",
            ">{~>" + _program(truth_table[half:]) + "}",
        ]
    )


def _constant_halves(truth_table: str, n: int) -> list[tuple[str, int, str]]:
    """The live half, side and digit for each constant half of the first input."""
    half = len(truth_table) // 2
    constant = constant_span_test(truth_table)
    return [
        (
            truth_table[(1 - side) * half : (2 - side) * half],
            side,
            truth_table[side * half],
        )
        for side in range(2 if n >= 2 else 0)
        if constant(side * half, (side + 1) * half)
    ]


def _folded(rest: str, side: int, digit: str, n: int, *, branch: bool = True) -> str:
    """Guard the other half's program on the first input, left of the origin.

    The lead reads into cells -10..-3, leaving its bit b at -3, which sets the
    flags -2 = 1-b and -1 = b.  The constant arm reads the rest into that
    window and prints a digit planted at -20..-13; the live arm runs the
    other half's program from the origin, whose print leaves the pointer on
    an ASCII digit's leading 0, closing the loop.
    """
    constant, live = (-1, -2) if side else (-2, -1)
    digit_cells = ">>~>~" + (">>>>~" + "<" * 7 if digit == "1" else "<" * 3)
    return "".join(
        [
            "<<~" + "<" * 8 + ")" + ">" * 7 + "{~>~>~<<}",
            ">" * (constant + 3) + "{~" + "<" * (constant + 10) + ")" * (n - 1),
            "<" * 10 + digit_cells + "(" + ">" * (constant + 20) + "}",
            (">" if live > constant else "<") + "{~" + ">" * -live,
            _program(rest, branch=branch),
            "}",
        ]
    )


def _plant(cells: list[int]) -> str:
    """Walk right to each ascending cell and flip it with ``~``."""
    return "".join(">" * (b - a) + "~" for a, b in pairwise([0, *cells]))


def _xor_window(bias: int, coefficients: tuple[int, ...]) -> str:
    """XOR every counted input into one window and fix it up to ASCII.

    k digits XOR to ``0011000b`` for odd k and ``0000000b`` for even, so an
    even count flips cells 2 and 3 back; the bias flips cell 7.  An ignored
    input is read into a scratch window ([ablations.xor_window]).
    """
    reads = "".join(")" if c else ">" * 8 + ")" + "<" * 8 for c in coefficients)
    flips = ([2, 3] if sum(coefficients) % 2 == 0 else []) + ([7] if bias else [])
    return reads + _plant(flips) + "<" * max(flips, default=0) + "("


def _lookup(truth_table: str, n: int) -> str:
    """Return the projected block lookup, split while reading its first bit."""
    used = essential_inputs(truth_table, n)
    return _block_lookup(used, read_at(truth_table, used, n), n)


def _single_lookup(used: list[int], table: str, n: int) -> str:
    """Handle the base case with no non-selector bit to split on."""
    e0 = int(table[0])
    diff = int(table[0]) ^ int(table[-1])
    cells = [*(_BIT_TILDE_SWAPPED if e0 else _BIT_TILDE_PLANTED)]
    if diff:
        cells.append(31)
    prog = [_plant(cells), ">" * (33 - cells[-1])]
    prog.extend(_SELECTOR if i in used else ">)>>~<<<" for i in range(n))
    # Without a selector, cell32 stays zero; ignored reads touch cells34..41.
    return "".join([*prog, _FINISH])


def jump_cost(runs: int, steps: int) -> int:
    """Return the characters ``steps`` jumps take when the first ``runs`` seek marks.

    A run of ``k`` groups takes ``7k - 1`` characters against three a pair.
    Each half's groups gain a three-cell head and, past the first, a mark and
    its flag; stepping off the head, restoring the flag below the selector and
    finishing past marks take the last 41.
    """
    strides = 3 * ((1 << steps - runs) - 1)
    if not runs:
        return strides
    groups = 1 << runs
    return strides + 6 * groups + 11 * (groups - 1) - runs + 41


def run_inputs(steps: int) -> int:
    """Return how many of the ``steps`` jumps seek marks, at the fewest characters."""
    return min(range(steps + 1), key=partial(jump_cost, steps=steps))


def _pair_cells(
    pairs: list[tuple[int, int]], top: int, groups: int, *, swapped: bool
) -> list[int]:
    """Return one half's planted cells in ascending order, without sorting."""
    cells = []
    size = len(pairs) // groups
    for group in range(groups - 1, -1, -1):
        head = top - 3 * group * (size + 1) if groups > 1 else top + 3
        for index in range(size - 1, -1, -1):
            e0, diff = pairs[group * size + index]
            sentinel = head - 3 * (index + 1)
            if diff:
                cells.append(sentinel - 2)
            if e0 != swapped:
                cells.append(sentinel - 1)
        if group:
            cells += [head - 2, head]
    return cells


def _split_head(cells: list[int], prefix: int) -> str:
    """Plant the lower half, folding preceding ignored reads into the walk."""
    if not prefix:
        return _plant(cells)
    # Prefix ASCII reads alter cells2/3 and7. Fold the fixed garbage into
    # planting; clear their unknown low bit en route, before the next window.
    if prefix % 2:
        cells[0] = 2  # cell3 already holds its planted one
    cells.insert(2, 7)
    return ")" * prefix + "".join(
        ">" * (b - a) + ("{~}" if b == 7 else "~") for a, b in pairwise([0, *cells])
    )


def _block_lookup(used: list[int], table: str, n: int) -> str:
    """Read the first bit between planting the lower and upper table halves."""
    width = len(used)
    if width < 2:
        return _single_lookup(used, table, n)
    pairs = [
        (int(table[i]), int(table[i]) ^ int(table[i + 1]))
        for i in range(0, len(table), 2)
    ]
    half = len(pairs) // 2
    runs = run_inputs(width - 2)
    groups = 1 << runs
    units = half + (groups if runs else 0)
    lower_top = 3 * units + 30
    upper_top = lower_top + 3 * units + 6
    swapped = 2 * sum(e0 for e0, _ in pairs) > len(pairs)
    lower = [
        *(_BIT_TILDE_SWAPPED if swapped else _BIT_TILDE_PLANTED),
        *_pair_cells(pairs[half:], lower_top, groups, swapped=swapped),
    ]
    prog = [_split_head(lower, used[0]), ">" * (lower_top - 1 - lower[-1])]
    # [ablations.split_first_input_20261102]: the six-cell gap keeps read
    # garbage above the lower half. Both exits land on their own top sentinel.
    prog.append(")" + ">" * 7 + "~{~" + "<" * 5 + "~>~")
    upper = _pair_cells(pairs[:half], upper_top, groups, swapped=swapped)
    pos = lower_top + 2
    for cell in upper:
        prog.append(">" * (cell - pos) + "~")
        pos = cell
    prog.append(">" * (upper_top + 6 - pos) + "}" + "<" * 6)
    depth = {stream: level for level, stream in enumerate(used)}
    for i in range(used[0] + 1, n):
        if i not in depth:
            prog.append(">)>>~<<<")
        elif depth[i] == width - 1:
            # A digit's high bits would flip the flag of a head just below.
            restored = _SELECTOR.replace(")>>>>>>>", ")>>~>~>>>>")
            prog.append(restored if runs else _SELECTOR)
        else:
            weight = 1 << (width - 2 - depth[i])
            size = half // groups
            jump = "<" * 3 * weight
            if depth[i] <= runs:
                jump = "~".join([_BIT_TILDE_RUN] * (weight // size))
            prog.append("<" * 7 + ")>>~>~>>>>{" + jump + "}")
        if runs and depth.get(i) == runs:
            prog.append("<<<")
    return "".join([*prog, _FINISH_MARKED if runs else _FINISH])


def bit_tilde_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return bit_tilde(request.table)
