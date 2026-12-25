"""Chicken Boolean program generator: the table is the program's own lines.

The answer is a line count read back out of the code region.  The rows sit after the
program as one line each, ``chicken`` for a 1 and a blank line for a 0, so a row is a
cell holding 1 or 0.  The program reads each essential input as ``input[p] == true``
(``"1"`` loosely equals true; ``"0"`` and a missing character do not), folds the bits
into a row number by Horner's rule starting from a pushed base, and loads that cell.
The base is the first multiple of ``2**(m-1)`` past the program, with blank lines
filling the gap; where that takes over some 420 of them it is 0, and the code adds its
own length to the row number (:func:`_placed`).

Consecutive inputs may instead be read by one loop (:func:`_loop`), its counter stored
in the program's spent first line.  It costs a fixed 1,933+8n characters against about
300 a position unrolled, but aligns the base to ``2**m``
([ablations.input_loop_20261217]).

A table few states answer is walked: one loop moves the state through a table it jumps
over (:func:`_walk`; n=12 two adjacent ones: 2,809 chars).

Size:
    O(T+n^2) characters for m essential inputs and T=2**m rows: eight per stored
    one-line, one per blank, and at most some 420 to line the rows up.
    n=4 parity: 1,677 chars; n=8 parity: 2,567 chars; n=10 random 1847: 7,020 chars.
    Constants: 1/24 chars, 1/2 commands and
    8n+5/8n+9 written bits for zero/one, including the halt latch.
"""

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import machine
from esolangs.generation.projection import essential_inputs, read_at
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
#: Load the cell the stack's top names.
_CELL = [_line(_LOAD), "\n"]
#: Cell 2, the program's first line, has run once a loop keeps its count there.
_COUNT = [_push(2), *_CELL]


def chicken(truth_table: str) -> str:
    """Build a Chicken program printing ``truth_table[row]`` for the inputs."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        # Explicit exit prints the pad zero; add the final data cell 1 for one.
        return _line(_ADD) + "\nchicken" if bit == "1" else "\n"
    used = essential_inputs(truth_table, n)
    rows = read_at(truth_table, used, n)
    programs = (_lookup(rows, used), _loop(rows, used), _walk(truth_table, n))
    # The loader pads the code with one EXIT, so a closing empty line (an
    # explicit EXIT) is the same cell: drop it.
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
    while the bumped counter is short of the last.
    """
    stop = used[0] + len(used)
    if used[-1] >= stop:
        return None
    body = [_push(2), _line(_MUL), *_COUNT, *_BIT, _line(_ADD), *_next(stop)]
    setup = [_push(used[0]), _push(2), _line(_STORE)]
    return _placed(setup, [*body, *_back(len(body))], len(rows), rows)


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
