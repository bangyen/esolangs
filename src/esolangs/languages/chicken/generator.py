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
when that is shorter.  A constant quarter under the next two inputs exits
the same way through both tests, and those inputs index the other three
quarters read as matching its sides, so it indexes last and is not stored.

A run of consecutive inputs read unnegated may instead be read by one loop
(:func:`_loop`), its counter stored in the program's spent first line.  It
costs a fixed 1,933+8n characters against about 300 a position unrolled,
but aligns the base to ``2**m`` rather than ``2**(m-1)``; the shorter
program ships ([ablations.input_loop_20261217]).

A table symmetric in its essential inputs adds the bits without doubling.
The row is the count of ones and the rows its ``m + 1`` answers by count,
at a base pushed as a product of two factors near its square root.

Size:
    O(T+n^2) characters for m essential inputs and T=2**m rows: eight per
    stored one-line, one per blank, plus fewer than T/2 alignment lines
    unrolled or T looped.  n=4 parity: 1,406 chars; n=8 parity: 2,102
    chars; n=16 zero half: 170,352 chars against 219,408 unfolded; n=16
    zero quarter: 261,748 against 276,955.
    Constants: 1/24 chars, 1/2 commands and
    8n+5/8n+9 written bits for zero/one, including the halt latch.

Decisions:
    * Rows are the cheaper of the two polarities, inverted only past the 112
      characters the inversion costs (see [ablations.polarity]).
"""

from collections.abc import Sequence
from math import isqrt

from esolangs.generation.helpers import _validate_truth_table, constant_span_test
from esolangs.generation.lookup import symmetric_outputs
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


def _folded(truth_table: str, n: int, *, quarter: bool = False) -> str | None:
    """Answer each leading input's constant side first, then index the rest.

    While one half of the span is constant, its input's test jumps over a
    two-line exit pushing that half's bit when the input takes the other
    side (``== 0`` negates a test whose one side is constant).  The rest's
    rows follow as in :func:`_program`, so a constant half stores no rows.
    ``quarter`` then exits a constant quarter of the rest (:func:`_quarter`).
    None when there is nothing to fold.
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
    rest = truth_table[start:stop]
    if quarter:
        found = _quarter(rest, n - depth, depth)
        if found is None:
            return None
        exit_, rows, positions, flips = found
        return _program(rows, positions, [*prefix, *exit_], flips)
    if not prefix:
        return None
    if constant(start, stop):
        return "".join([*prefix, _push(int(rest[0])), "\n"])
    essential = essential_inputs(rest, n - depth)
    rows = read_at(rest, essential, n - depth)
    return _program(rows, [depth + k for k in essential], prefix)


def _away(position: int, side: int) -> list[str]:
    """Push whether input ``position`` is not ``side``."""
    return _bit(position) if side == 0 else [*_bit(position), _push(0), _line(_CMP)]


def _quarter(
    span: str, m: int, depth: int
) -> tuple[list[str], str, list[int], set[int]] | None:
    """Exit a constant quarter of ``span`` under inputs ``depth``, ``depth + 1``.

    Returns the exit, the other quarters' rows, their positions and the
    positions read negated.  Each of the two inputs is read as whether it
    matches the constant quarter's side, so that quarter indexes last and
    is not stored.  None when ``span`` has no constant quarter.
    """
    constant = constant_span_test(span)
    size = len(span) // 4
    found = [q for q in range(4) if size and constant(q * size, (q + 1) * size)]
    if not found:
        return None
    s, t = divmod(found[0], 2)
    inner = [*_away(depth + 1, t), _push(2), _line(_JUMP)]
    inner += [_push(int(span[found[0] * size])), "\n"]
    exit_ = [*_away(depth, s), _push(len(inner)), _line(_JUMP), *inner]
    order = sorted(range(4), key=lambda q: (q >> 1 == s, q & 1 == t))
    quarters = [span[q * size : (q + 1) * size] for q in order]
    # The last quarter repeats the first, so it adds no essential input.
    filled = "".join([*quarters[:3], quarters[0]])
    essential = [0, 1, *(e for e in essential_inputs(filled, m) if e >= 2)]
    rows = read_at(filled, essential, m)
    flips = {depth + i for i, side in enumerate((s, t)) if side == 0}
    return exit_, rows[: 3 * len(rows) // 4], [depth + e for e in essential], flips


def _program(
    rows: str,
    positions: list[int],
    prefix: Sequence[str] = (),
    flips: frozenset[int] | set[int] = frozenset(),
    *,
    count: bool = False,
) -> str:
    """Return the program reading ``positions`` and answering ``rows[index]``.

    ``rows`` has one character a row; its chosen polarity is stored as
    ``chicken`` lines, inverted only when that repays the extra instructions.
    With ``count`` the index is the number of ones among ``positions``.
    """
    ones = rows.count("1")
    invert = 2 * ones - len(rows) > _INVERT_MARGIN
    cells = [_push(1)] if invert else []
    tail = [_line(_LOAD), "\n"] + ([_line(_SUB)] if invert else []) + ["\n"]
    stored = "1" if not invert else "0"
    data = [_line(1) if row == stored else "\n" for row in rows]
    unrolled: list[str] = []
    for step, position in enumerate(positions):
        if step and not count:
            unrolled += [_push(2), _line(_MUL)]
        bit = _away(position, 1) if position in flips else _bit(position)
        unrolled += [*bit, _line(_ADD)]
    layouts: list[tuple[list[str], list[str], int]] = [
        (unrolled, [], 1 << (len(positions) - 1))
    ]
    start = positions[0]
    if not flips and positions == list(range(start, start + len(positions))):
        looped = _loop(start, start + len(positions), double=not count)
        layouts.append((*looped, 1 << len(positions)))
    programs = []
    for body, setup, stride in layouts:
        head = [*prefix, *cells, *setup]
        # Cells before the base: registers, the program, and the pushed base.
        used = 2 + len(head) + 1 + len(body) + len(tail)
        scale: list[str] = []
        factor = stride
        if count:
            # Nothing doubles the base, so it is pushed whole: as a product,
            # since a push costs a chicken a unit.
            used += 2
            factor = isqrt(used)
            scale = [_push(factor), _line(_MUL)]
        base = -(-used // factor)
        program = [*head, _push(base), *scale, *body, *tail]
        program.append("\n" * (base * factor - used))
        programs.append("".join(program + data))
    return min(programs, key=len)


def _loop(start: int, stop: int, *, double: bool = True) -> tuple[list[str], list[str]]:
    """Return a loop reading inputs ``start`` to ``stop - 1`` and its setup.

    Cell 2, the program's first line, has run by the time the setup stores
    the counter there; each trip doubles the row (unless it counts), adds
    ``input[i] == true`` and jumps back while the bumped counter is short
    of ``stop``.
    """
    counter = [_push(2), _line(_LOAD), "\n"]
    body = [
        *([_push(2), _line(_MUL)] if double else []),
        *counter,
        _line(_LOAD),
        _line(1),
        _line(_CHICKEN),
        _line(_CHICKEN),
        _line(_CMP),
        _line(_CMP),
        _line(_ADD),
        *counter,
        _push(1),
        _line(_ADD),
        _push(2),
        _line(7),
        *counter,
        _push(stop),
        _line(_SUB),
    ]
    back = len(body) + 4
    body += [_push(0), _push(back), _line(_SUB), _line(_JUMP)]
    return body, [_push(start), _push(2), _line(7)]


def chicken(truth_table: str) -> str:
    """Build a Chicken program printing ``truth_table[row]`` for the inputs."""
    n = _validate_truth_table(truth_table)
    essential = essential_inputs(truth_table, n)
    if not essential:
        # Explicit exit prints the pad zero; add the final data cell 1 for one.
        return _line(_ADD) + "\nchicken" if truth_table[0] == "1" else "\n"
    rows = read_at(truth_table, essential, n)
    shipped = _program(rows, essential)
    folds = [_folded(truth_table, n, quarter=q) for q in (False, True)]
    if (counts := symmetric_outputs(rows, len(essential))) is not None:
        folds.append(_program(counts, essential, count=True))
    best = min([shipped, *(f for f in folds if f is not None)], key=len)
    # The loader pads the code with one EXIT, so a closing empty line (an
    # explicit EXIT) is the same cell: drop it.
    return best.removesuffix("\n")


def chicken_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return chicken(request.table)
