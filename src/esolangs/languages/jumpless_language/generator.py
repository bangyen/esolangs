"""Jumpless Language Boolean program generator: the table as cells, indexed.

No instruction branches, so the program is straight-line.  Cell 48 holds 0 and
cell 49 an input's weight, both relative, so ``Set 1 ||0`` adds the one that the
digit read into cell 0 names, and cell 1 ends at the row's entry.
Inputs may weigh by a signed sum that decides the table (:func:`_summed`).
A line past ``Halt`` can instead answer four rows (:func:`_windowed`).
A table that few states answer walks them (:func:`_walked`).

Size:
    O(T): up to 5n lines for the reads, then about 9 chars a block of 4 entries;
    a walk is about 30 chars a state and O(log^2 n) copying ones;
    n=4 parity: 134 chars, n=12 random 1847: 7,727 chars.

Decisions:
    There is no branch to skip a subtree.  Retired for the 12 benchmark tables'
    bar of 10%, priced on what stays: the reads as equal lines to copy 3.7%, a
    walk of two numbers' bits in step 5.8% on one table, the states placed by
    use 1.6%, the table as instructions 0.3%; counts of a class, two tables in
    turn and blocks of 2 or 8 at most 0.1%.  None saves 10% of the steps.
"""

from collections.abc import Iterable

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output, de_bruijn
from esolangs.generation.machine import machine
from esolangs.generation.projection import WeightedLookup, input_weights, signed_sum
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

#: The first cell past the two that a digit names.
_BASE = 50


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


def _windowed(lookup: WeightedLookup) -> str | None:
    """Store a line a block of 4 rows, or None for a single block.

    Every block is a window of a de Bruijn string held in cells.  Cell 1 is the
    number of the block's line, ``Move`` to its window (none for the first), which
    ``Copy`` lays after itself; cell 2 is the row within the block.
    """
    weights, table = lookup
    if len(table) <= 4:
        return None
    string = de_bruijn(4)
    cells = [f"Set {_BASE + at} *{48 + int(bit)}" for at, bit in enumerate(string)]
    reads = _reads((2, w) if w < 4 else (1, w // 4) for w in weights)
    tail = ["Toggle 2", f"Set 2 {_BASE}", "Copy +1 |1 1", "", "Output |*2", "Halt"]
    # The lines so far, the one that sets cell 1, and one on.
    first = len(cells) + len(reads) + len(tail) + 2
    windows = [string.find(table[at : at + 4]) for at in range(0, len(table), 4)]
    while not windows[-1]:
        windows.pop()
    blocks = [f"Move {window}" if window else "" for window in windows]
    return "\n".join([*cells, f"Set 1 {first}", *reads, *tail, *blocks])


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
