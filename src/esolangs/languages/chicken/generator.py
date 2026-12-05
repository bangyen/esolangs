"""Chicken Boolean program generator: the table is the program's own lines.

The answer is a line count read back out of the code region.  The rows sit
after the program as one line each, ``chicken`` for the chosen stored value and a
blank line for the other, so a row is a cell holding 1 or 0.  The program
reads each essential input as ``input[p] == true`` (``"1"`` loosely equals
true; ``"0"`` and a missing character do not), folds the bits into a row
number by Horner's rule starting from a pushed base, and loads that cell.  The
base is the first multiple of ``2**(m-1)`` past the program, with blank lines
filling the gap, so no address constant grows with the program.  A table that
is mostly 1 stores its zeros as lines and subtracts the loaded cell from a 1
pushed first.  While a leading input has a constant side, its test jumps
over an exit pushing that side's bit, and only the rest's rows are stored,
when that is shorter.

Size:
    O(T+n^2) characters for m essential inputs and T=2**m rows: eight per
    stored one-line, one per blank, plus fewer than T/2 alignment lines.
    n=4 parity: 1,678 chars; n=16 zero half: 170,352 chars against
    219,408 unfolded. Constants: 1/24 chars, 1/2 commands and
    8n+5/8n+9 written bits for zero/one, including the halt latch.

Decisions:
    * Rows are the cheaper of the two polarities, inverted only past the 112
      characters the inversion costs (see [ablations.polarity]).
"""

from collections.abc import Sequence

from esolangs.generation.helpers import _validate_truth_table, constant_span_test
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

#: Opcodes, as chickens a line.
_CHICKEN, _ADD, _SUB, _MUL, _CMP, _LOAD = 1, 2, 3, 4, 5, 6
_PUSH = 10
_JUMP = 8
#: Ones past the zeros that repay what inversion adds ([ablations.polarity]).
_INVERT_MARGIN = 16


def _line(count: int) -> str:
    return " ".join(["chicken"] * count) + "\n"


def _push(value: int) -> str:
    return _line(_PUSH + value)


def _bit(position: int) -> list[str]:
    """Push ``input[position] == true``: ``"1"`` loosely equals true."""
    return [
        _push(position),
        _line(_LOAD),
        _line(1),
        _line(_CHICKEN),
        _line(_CHICKEN),
        _line(_CMP),
        _line(_CMP),
    ]


def _folded(truth_table: str, n: int) -> str | None:
    """Answer each leading input's constant side first, then index the rest.

    While one half of the span is constant, its input's test jumps over a
    two-line exit pushing that half's bit when the input takes the other
    side (``== 0`` negates a test whose one side is constant).  The rest's
    rows follow as in :func:`_program`, so a constant half stores no rows.
    None when the table has no constant half.
    """
    constant = constant_span_test(truth_table)
    start, stop, depth = 0, len(truth_table), 0
    prefix: list[str] = []
    while not constant(start, stop):
        mid = (start + stop) // 2
        if constant(start, mid):
            test, bit, start = _bit(depth), truth_table[start], mid
        elif constant(mid, stop):
            test, bit, stop = (
                [*_bit(depth), _push(0), _line(_CMP)],
                truth_table[mid],
                mid,
            )
        else:
            break
        prefix += [*test, _push(2), _line(_JUMP), _push(int(bit)), "\n"]
        depth += 1
    if not prefix:
        return None
    rest = truth_table[start:stop]
    if constant(start, stop):
        return "".join([*prefix, _push(int(rest[0])), "\n"])
    essential = essential_inputs(rest, n - depth)
    rows = read_at(rest, essential, n - depth)
    return _program(rows, [depth + k for k in essential], prefix)


def _program(rows: str, positions: list[int], prefix: Sequence[str] = ()) -> str:
    """Return the program reading ``positions`` and answering ``rows[index]``.

    ``rows`` has one character a row; its chosen polarity is stored as
    ``chicken`` lines, inverted only when that repays the extra instructions.
    """
    ones = rows.count("1")
    invert = 2 * ones - len(rows) > _INVERT_MARGIN
    cells = [_push(1)] if invert else []
    body = []
    for step, position in enumerate(positions):
        if step:
            body += [_push(2), _line(_MUL)]
        body += [*_bit(position), _line(_ADD)]
    tail = [_line(_LOAD), "\n"] + ([_line(_SUB)] if invert else []) + ["\n"]
    stride = 1 << (len(positions) - 1)
    # Cells before the base: registers, the program, and the pushed base.
    used = 2 + len(prefix) + len(cells) + 1 + len(body) + len(tail)
    base = -(-used // stride)
    program = [*prefix, *cells, _push(base), *body, *tail]
    program.append("\n" * (base * stride - used))
    stored = "1" if not invert else "0"
    program += [_line(1) if row == stored else "\n" for row in rows]
    return "".join(program)


def chicken(truth_table: str) -> str:
    """Build a Chicken program printing ``truth_table[row]`` for the inputs."""
    n = _validate_truth_table(truth_table)
    essential = essential_inputs(truth_table, n)
    if not essential:
        # Explicit exit prints the pad zero; add the final data cell 1 for one.
        return _line(_ADD) + "\nchicken" if truth_table[0] == "1" else "\n"
    shipped = _program(read_at(truth_table, essential, n), essential)
    folded = _folded(truth_table, n)
    return folded if folded is not None and len(folded) < len(shipped) else shipped


def chicken_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return chicken(request.table)
