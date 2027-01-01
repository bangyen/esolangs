"""Chicken Boolean program generator: the table is the program's own lines.

The answer is a line count read back out of the code region.  The rows sit after the
program as one line each, ``chicken`` for a 1 and a blank line for a 0, so a row is a
cell holding 1 or 0.  The program reads each essential input as ``input[p] == true``
(``"1"`` loosely equals true; ``"0"`` and a missing character do not), folds the bits
into a row number by Horner's rule starting from a pushed base, and loads that cell.
The base is the first multiple of ``2**(m-1)`` past the program, with blank lines
filling the gap; where that takes over some 420 of them it is 0, and the code adds its
own length to the row number (:func:`_placed`).

Consecutive inputs may instead be read by one loop (:func:`_loop`), counting down to
the first, the counter the jump's condition; the program's first line is the counter.
It costs a fixed 1,573+8n characters against about 300 a position unrolled, but aligns
the base to ``2**m`` ([ablations.input_loop_20261217],
[ablations.countdown_20261229]).

From ten inputs the rows may instead lie at the very end, packed (:func:`_packed`)
and popped off the stack two cells at a time (:func:`_scan`), 3.67 characters a row
against 4.5.  The code is longer (1,246 characters on random 1847 at n=12, 2026-12-31),
so a random table takes it from 11 inputs ([ablations.scanned_pairs]).

A table few states answer is walked: one loop moves the state through a table it jumps
over (:func:`_walk`; n=12 two adjacent ones: 2,809 chars, 2026-12-26).

Size:
    O(T+n^2) characters for m essential inputs and T=2**m rows: eight per stored
    one-line, one per blank, and at most some 420 to line the rows up; 11 a row read as
    1 and the row after it, two a 0, when scanned.
    n=4 parity: 1,677 chars; n=8 parity: 2,567 chars; n=10 random 1847: 6,644 chars.
    n=12 random 1847: 18,626 chars, and a row takes O(T) commands.
    Constants: 65/73 chars, 2 commands and
    8n+10/8n+11 written bits for zero/one, including the halt latch.
"""

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import machine
from esolangs.generation.projection import read_at, readings
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

#: Opcodes, as chickens a line.
_CHICKEN, _ADD, _SUB, _MUL, _CMP, _LOAD, _STORE, _JUMP = range(1, 9)
_PUSH = 10


def _line(count: int) -> str:
    return " ".join(["chicken"] * count) + "\n"


def _push(value: int) -> str:
    return _line(_PUSH + value)


#: Turn a position into ``input[position] == true``.
_BIT = [_line(op) for op in (_LOAD, 1, _CHICKEN, _CHICKEN, _CMP, _CMP)]
#: Route switch (``tests/plain.py``): count the loop down to its first input, the
#: counter the jump's condition.
COUNTDOWN = True
#: Load the cell the stack's top names.
_CELL = [_line(_LOAD), "\n"]
#: Cell 2, the program's first line, has run once a loop keeps its count there.
_COUNT = [_push(2), *_CELL]
#: Push ``true``, which adds and subtracts as 1.
_TRUE = [_line(_CHICKEN), _line(_CHICKEN), _line(_CMP)]


def chicken(truth_table: str) -> str:
    """Build a Chicken program printing ``truth_table[row]`` for the inputs."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        # The pad is undefined, so a jump pops it with a blank line as its false
        # condition; the cell below is then the top, and the blank line 3 exits.
        return _line(_JUMP) + ("\nchicken\n" if bit == "1" else "\n")
    programs = [_walk(truth_table, n)]
    for used in readings(truth_table, n):
        rows = read_at(truth_table, used, n)
        programs += _lookup(rows, used), _loop(rows, used), _scan(rows, used)
    # The text after the last newline is a line even when empty, so the closing
    # newline would add a blank line past the end: drop it.
    return min((each for each in programs if each), key=len).removesuffix("\n")


def _lookup(rows: str, used: list[int]) -> str:
    """Read each input on its own and double the row number between them."""
    body = [_push(used[0]), *_BIT, _line(_ADD)]
    for position in used[1:]:
        body += [_push(2), _line(_MUL), _push(position), *_BIT, _line(_ADD)]
    return _placed([], body, len(rows) // 2, rows)


def _loop(rows: str, used: list[int]) -> str | None:
    """Read the inputs by one loop, or None unless they are consecutive.

    Each trip doubles the row number, adds ``input[i] == true`` and jumps back
    while the bumped counter is short of the last; or (:func:`_countdown`) the
    counter starts past the last, lowered before each read.
    """
    stop = used[0] + len(used)
    if used[-1] >= stop:
        return None
    if COUNTDOWN:
        return _countdown(rows, used[0], stop)
    body = [_push(2), _line(_MUL), *_COUNT, *_BIT, _line(_ADD), *_next(stop)]
    setup = [_push(used[0]), _push(2), _line(_STORE)]
    return _placed(setup, [*body, *_back(len(body))], len(rows), rows)


def _reversed(rows: str, m: int) -> str:
    """Return ``rows`` ordered by their numbers read with the ``m`` bits reversed."""
    return "".join(rows[int(f"{at:0{m}b}"[::-1], 2)] for at in range(len(rows)))


#: Opcodes a first line may run as, by the cells it pops: the pad, then a sacrificial
#: last line.  A load (6) would eat the next line and a store (7) write cell 0.
_SEED_POPS = {1: 0, 2: 2, 3: 2, 4: 2, 5: 2, 8: 2, 9: 1}
#: Lower the counter by one.
_DOWN = [*_COUNT, *_TRUE, _line(_SUB), _push(2), _line(_STORE)]


def _seed(stop: int) -> tuple[list[str], str]:
    """Return the lines putting ``stop`` in cell 2, and what the program ends with.

    The first line is cell 2, so a line of ``stop`` chickens is the counter, and runs
    once as junk: a push from ten, else an opcode popping the pad, or the pad and a
    blank line written past the rows for it; the junk is never read.
    """
    pops = 0 if stop >= _PUSH else _SEED_POPS.get(stop)
    if pops is None:
        return [_push(stop), _push(2), _line(_STORE)], ""
    # The program's closing newline is stripped, so its last line is the last row;
    # each newline more is a blank line past it, one for each cell popped.
    return [_line(stop)], "\n" * pops


def _countdown(rows: str, start: int, stop: int) -> str:
    """Read ``input[stop-1]`` down to ``input[start]``, the counter the condition.

    The last input read is the low bit, so row ``i`` sits where ``i`` reversed over
    its ``m`` bits would.
    """
    m = stop - start
    cond = [*_COUNT, *([_push(start), _line(_SUB)] if start else [])]
    body = [_push(2), _line(_MUL), *_DOWN, *_COUNT, *_BIT, _line(_ADD), *cond]
    ordered = _reversed(rows, m)
    setup, tail = _seed(stop)
    return _placed(setup, [*body, *_back(len(body))], len(rows), ordered) + tail


def _next(stop: int) -> list[str]:
    """Bump the counter and push what it is short of ``stop`` by."""
    bump = [*_COUNT, _push(1), _line(_ADD), _push(2), _line(_STORE)]
    return [*bump, *_COUNT, _push(stop), _line(_SUB)]


def _back(size: int) -> list[str]:
    """Jump back over ``size`` lines and this if the stack's top is not 0."""
    return [_push(0), _push(size + 4), _line(_SUB), _line(_JUMP)]


def _placed(setup: list[str], body: list[str], grown: int, rows: str) -> str:
    """Write the code, then the rows, the shorter way to have them line up."""
    lines = "".join(_line(1) if row == "1" else "\n" for row in rows)
    programs = (_aligned(setup, body, grown), _added(setup, body))
    return min(filter(None, programs), key=len) + lines


def _aligned(setup: list[str], body: list[str], grown: int) -> str:
    """Start from a base that the body multiplies by ``grown``, and fill up to it."""
    # Two registers, the program and the pushed base come before the rows.
    used = 3 + len(setup) + len(body) + 3
    base = -(-used // grown)
    return "".join([*setup, _push(base), *body, *_CELL, "\n"]) + "\n" * (
        base * grown - used
    )


def _added(setup: list[str], body: list[str]) -> str:
    """Start from 0, and add the line right after the code to the row number."""
    start = 3 + len(setup) + len(body) + 5
    code = [*setup, _push(0), *body, _push(start), _line(_ADD), *_CELL, "\n"]
    return "".join(code)


#: Cell 1, the input until it is read, then holds the rows still to pass.
_LEFT = [_push(1), *_CELL]


def _packed(rows: str) -> list[int]:
    """Return the cells holding ``rows``: ``00`` a 0, ``b(1-b)`` a 1 and then ``b``.

    A pair is worth one row more than its sum.  No pair is two 1s, 16 characters.
    """
    cells: list[int] = []
    at = 0
    while at < len(rows):
        if rows[at] == "0":
            cells += [0, 0]
            at += 1
        else:
            after = int(rows[at + 1 : at + 2] == "1")
            cells += [after, 1 - after]
            at += 2
    return cells


def _scan(rows: str, used: list[int]) -> str | None:
    """Pop pairs off the table until they have passed the row; None unless it applies.

    The rows are the last lines, so the table is the stack.  Cell 2 is spent after the
    first line runs, and that line's own count, ``m`` chickens, starts the counter: from
    ten on a line pushes a number, and a jump that never jumps (the undefined pad its
    condition) pops it with the pad, leaving the program's closing blank line, 0, as the
    number.  The inputs are read last to first, each doubling the number and taken
    off, which leaves minus the row.  Each pair adds its worth, and the first number
    not negative is 0 or 1: only those two name a cell that holds something, the array
    and the 1 itself.
    """
    m = len(used)
    if m < _PUSH or used != list(range(m)):
        return None
    ordered = _reversed(rows, m)
    trip = [_push(2), _line(_MUL), *_COUNT, *_TRUE, _line(_SUB), _push(2)]
    trip += [_line(_STORE), *_COUNT, *_BIT, _line(_SUB), *_COUNT]
    program = [_line(m), _line(_JUMP), *trip, *_back(len(trip))]
    # Before any pair the number is 0 only at row 0, and the answer then is cell 2:
    # the spent counter, 0.  A 1 there is a row to pass like the others.
    if ordered[0] == "1":
        program += [*_TRUE, _line(_SUB)]
    else:
        ordered = ordered[1:]
    check = [_push(1), _line(_STORE), *_LEFT, *_CELL]
    # Cell 2 keeps the pair's first cell, the row after a 1.
    pair = [_push(2), _line(_STORE), *_COUNT, _line(_ADD), *_LEFT, _line(_ADD)]
    pair += [*_TRUE, _line(_ADD), _line(_CHICKEN)]
    leave = [_push(len(pair) + 4), _line(_JUMP)]
    program += [*check, *leave, *pair, *_back(len(check) + len(leave) + len(pair))]
    # A number of 1 is itself the answer, in cell 1; at 0 the answer is in cell 2.
    program += [_push(2), *_LEFT, _line(_SUB), *_CELL, "\n"]
    cells = _packed(ordered)[::-1]
    # The closing empty line is the number's first 0, the top once the pad is gone.
    return "".join([*program, *(_line(1) if cell else "\n" for cell in cells), "\n"])


#: The first line after the jump over a state machine's table.
_TABLE = 5


def _walk(truth_table: str, n: int) -> str | None:
    """Return one loop moving a state machine whose table is lines it jumps over.

    A state is the address of its two lines, each holding its move's address;
    its answer is the line two rows a state further on.  The stack holds the
    address, and cell 2 the inputs read, as in :func:`_loop`.
    """
    if (found := machine(truth_table)) is None:
        return None
    states = len(found.answers)
    table = [0] * (4 * states - 1)
    for state, (zero, one, answer) in enumerate(
        zip(*found.moves, found.answers, strict=True)
    ):
        for bit, to in enumerate((zero, one)):
            table[2 * state + bit] = 0 if to is None else _TABLE + 2 * to
        table[2 * (states + state)] = int(bool(answer))
    body = [*_COUNT, *_BIT, _line(_ADD), *_CELL, *_next(n)]
    program = [
        _push(1),
        _push(len(table)),
        _line(_JUMP),
        *(_line(value) if value else "\n" for value in table),
        _push(0),
        _push(2),
        _line(_STORE),
        _push(_TABLE + 2 * found.start),
        *body,
        *_back(len(body)),
        _push(2 * states),
        _line(_ADD),
        *_CELL,
        # The exit a last empty line stands for: the load's operand stays.
        "\n",
    ]
    return "".join(program)


def chicken_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return chicken(request.table)
