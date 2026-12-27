"""Jumpless Language Boolean program generator: the table as cells, indexed.

No instruction branches, so the program is straight-line.  Cell 48 holds 0 and
cell 49 an input's weight, both relative, so ``Set 1 ||0`` adds the one that the
digit read into cell 0 names, and cell 1 ends at the row's entry.
Inputs may weigh by a signed sum that decides the table (:func:`_summed`).
A line past ``Halt`` can instead answer 32 rows (:func:`_windowed`).
A table that few states answer walks them (:func:`_walked`).

Size:
    O(T): up to 5n lines for the reads, then about 16 chars a block of 32 entries;
    a walk is about 30 chars a state and O(log^2 n) copying ones;
    n=4 parity: 134 chars, n=12 random 1847: 2,727 chars.

Decisions:
    There is no branch to skip a subtree.  Retired for the 12 benchmark tables'
    bar of 10%, priced on what stays: the reads as equal lines to copy 3.7%, a
    walk of two numbers' bits in step 5.8% on one table, the states placed by
    use 1.6%, the table as instructions 0.3%; counts of a class, two tables in
    turn and blocks of 2 or 8 at most 0.1%.  None saves 10% of the steps.
"""

from collections.abc import Iterable
from functools import lru_cache

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import machine
from esolangs.generation.projection import WeightedLookup, input_weights, signed_sum
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

#: The first cell past the two that a digit names.
_BASE = 50
#: The string's recurrence: a bit is the xor of those this many places before it.
_LAG, _NEAR = 17, 14


def jumpless_language(truth_table: str) -> str:
    """Build a program printing ``truth_table[row]``, the table stored in cells."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        return "\n".join(
            ["Input 0"] * n + [f"Set 0 *{48 + int(bit)}", "Output 0", "Halt"]
        )
    lookup = input_weights(truth_table, n)
    programs = [
        _looked_up(lookup),
        _summed(lookup),
        _windowed(lookup),
        _walked(truth_table, n),
    ]
    return min((program for program in programs if program is not None), key=len)


def _reads(moves: Iterable[tuple[int, int]]) -> list[str]:
    """Read an input a move ``(cell, weight)``, adding the weight where it is 1."""
    lines, held = ["Toggle 48", "Toggle 49"], 0
    for cell, weight in moves:
        lines.append("Input 0")
        if not weight:
            continue
        if weight != held:
            lines.append(f"Set 49 {weight - held}")
            held = weight
        lines.append(f"Set {cell} ||0")
    return lines


def _looked_up(lookup: WeightedLookup, low: int = 0) -> str:
    """Store the ones, a cell each, and add the indexed cell to a 0 to print.

    The table's first entry is for the weights' sum ``low``.
    """
    weights, table = lookup
    lines = [f"Set {_BASE + at} 1" for at, bit in enumerate(table) if bit == "1"]
    lines += [f"Set 1 {_BASE - low}", *_reads((1, weight) for weight in weights)]
    lines += ["Set 2 ||1", "Toggle 2", "Set 3 *48", "Set 3 |2", "Output 3", "Halt"]
    return "\n".join(lines)


def _summed(lookup: WeightedLookup) -> str | None:
    """Store a cell a sum of the live inputs, or None without a sum of fewer cells."""
    live = [at for at, weight in enumerate(lookup.weights) if weight]
    if (found := signed_sum(lookup.table, len(live))) is None:
        return None
    weights = [0] * len(lookup.weights)
    for at, weight in zip(live, found.weights, strict=True):
        weights[at] = weight
    return _looked_up(WeightedLookup(tuple(weights), found.outputs), found.low)


@lru_cache(maxsize=1)
def _string() -> str:
    """Return bits with every block of 16 among them, each the xor of two before.

    Every 17 of them in a row but 17 zeros come once, x^17 + x^14 + 1 being
    primitive (the test looks for each block).
    """
    bits = [1] * _LAG
    for _ in range(1 << _LAG):
        bits.append(bits[-_LAG] ^ bits[-_NEAR])
    return "".join(map(str, bits))


def _windowed(lookup: WeightedLookup) -> str | None:
    """Store a line a block of 32 rows, or None for a single block.

    A half block is a window of a string that a loop writes into the cells below 0,
    one digit a pass, right to left (:func:`_string`).  Cell 1 is the number of the
    block's line, a ``Move`` that holds both windows: it goes to the first and up by
    as many hops as the second is below 0.  Another loop hops down to the string,
    whose cells alone are not 0 there, and counts in cell 4.  Cell 5 names the cell
    that leads to the row's digit: cell 2 from the pointer, cell 4 from 0.
    """
    weights, table = lookup
    if len(table) <= 32:
        return None
    string = _string()
    blocks = [table[at : at + 16] for at in range(0, len(table), 16)]
    passes = max(string.index(block[::-1]) for block in blocks) + 16
    # As the cells hold it, from the last pass's digit rightwards.
    written = string[:passes][::-1]
    setup = _reads(
        (2, w) if w < 16 else (5, 2) if w == 16 else (1, w // 32) for w in weights
    )
    setup += ["Set 5 2", "Toggle 2", "Set 48 2", "Set 49 2"]
    setup += ["Set 50 *48", "Set 51 *49", "Set 52 *48"]
    # Six lines more; the loop's cell must not be one of 48 to 52.
    start = len(setup) + 7
    if 48 <= start <= 52:
        setup += [""] * (53 - start)
        start = 53
    # The string and the 0s before it fill the cells from -``end`` to -1.  The hops end
    # at the first cell that is not empty, in the string, so none may land on another:
    # those from ``top`` down to 0, the loop's own and the highest that a line above
    # names among them (the rest of the program names no cell past 5).  They land
    # whole hops above the string, so on no cell below ``hop - end``, ``top + 1``.
    end = passes + _LAG
    top = max(start, *(int(line.split()[1]) for line in setup if line))
    hop = end + top + 1
    # ``Copy 1 ||0 8`` copies the loop: an empty cell leads by cell 0 to the lines from
    # 2 before it on.  A digit leads by cell 48 or 49 to those from 2 or 3 after it
    # on, past the first blank or both.
    # The first loop copies five lines a pass, so the tail's fifth copies the rest.
    far = start + 5 * passes + 5
    tail = ["Copy 1 |*1 1", "", "Set *0 *-2", "Toggle *0", f"Copy 1 *{far + 5} 8"]
    tail += [f"Move -{hop}", "Set *4 -1", "Copy 1 ||0 8", "", ""]
    tail += ["Set *4 |*2", "Output ||*5", "Halt"]
    size = len(tail)
    # Digits u and v lead by cell 48 or 49, now a relative 2 or 3, to the cell
    # u + 2 + v - 48, from 50 to 52: their xor.  An unwritten digit is 0 and leads
    # by cell 0 to the loop's line number, whose cell holds the first digits, 1.
    # The last line copies the loop after itself, from the line that cell 0 names,
    # until the cell past the string says 3 and cell 3 names the lines in ``tail``.
    loop = [
        "Move -1",
        f"Set -{_LAG} |{_NEAR - _LAG}",
        f"Set -{_LAG} ||0",
        f"Set -{_LAG} ||-{_LAG}",
        f"Copy 1 ||-{_LAG + 1} 5",
    ]
    # The second window at its last place: the fewest hops, the least Move.
    at = [
        written.rindex(block) if k % 2 else written.index(block)
        for k, block in enumerate(blocks)
    ]
    moves = [
        f"Move {first - _LAG + (end - second) * hop}"
        for first, second in zip(at[::2], at[1::2], strict=True)
    ]
    # The loop writes over what follows it, so the tail moves past it first.
    setup += [f"Set 1 {far + size}", f"Set 0 *{start}", f"Set {start} *49"]
    setup += [f"Set 3 *{far}", f"Set -{end + 1} *3"]
    setup.append(f"Copy *{far} 6 {size + len(moves)}")
    return "\n".join([*setup, *loop, *tail, *moves])


def _walked(table: str, n: int) -> str | None:
    """Walk a state machine: the pointer is three times the state.

    From there cells 48 and 49 hold the pointers that a 0 and a 1 lead to,
    absolute, and cell 50 the answer's character.  ``Move |*0`` steps by the
    toggled input's character and ``Move |0`` on to the next state.  One ``Move
    ||*0`` would do both, but the page does not say that an inner ``|`` adds the
    pointer to a relative value.  An unset cell leads to state 0, the start.
    """
    if (found := machine(table)) is None:
        return None
    lines = []
    for state, answer in enumerate(found.answers):
        for bit, row in enumerate(found.moves):
            if to := row[state]:
                lines.append(f"Set {3 * state + 48 + bit} {3 * to}")
        if answer is not None:
            lines.append(f"Set {3 * state + 50} {48 + answer}")
    step = ["Input *0", "Toggle *0", "Move |*0", "Move |0"]
    return "\n".join(lines + _repeated(step, n, ["Output 50", "Halt"]))


def _repeated(step: list[str], times: int, rest: list[str]) -> list[str]:
    """Return ``step`` that many times and ``rest``, the step written once.

    ``rest`` is copied past where the steps go, and each copy after the first
    doubles the steps that stand after the copies.
    """
    left = len(step) * (times - 1)
    if not left:
        return step + rest
    sizes = [len(step)]
    while (done := sum(sizes)) < left:
        sizes.append(min(done, left - done))
    room = len(step) + 1 + len(sizes)
    lines = [*step, _copy(len(step), room + left, room, len(rest))]
    to, source = room, 0
    for size in sizes:
        lines.append(_copy(len(lines), to, source, size))
        to, source = to + size, room
    return lines + rest


def _copy(here: int, to: int, source: int, size: int) -> str:
    return f"Copy {to - here} {source - here} {size}"


def jumpless_language_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return jumpless_language(request.table)
