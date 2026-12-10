"""EGL Boolean program generator: a painted grid indexed by weighted guards.

Each three-row block holds reads, counters and painted table cells; each input's
``(-...)`` guard runs once when the bit is 1 and walks right by its low weight
or down three rows per high block, with no branch per level; a symmetric
table walks one cell a 1 over m + 1 entries ([ablations.symmetric_count]).
A constant reads into a scratch cell and prints a literal cell; a constant
half of the first input is raced as a guard over the other half's grid, and a
constant quarter of the first two as nested guards over three quarters.

Size:
    O(T) grid cells.  n=10 parity: 288 chars, n=10 and: 284
    chars, n=10 random 1847: 1,936 chars.

Decisions:
    An indexed row is a cell, with no subtrees to fold or share.
"""

from collections.abc import Sequence

from esolangs.generation.helpers import _validate_truth_table, constant_span_test
from esolangs.generation.lookup import constant_output
from esolangs.generation.projection import input_weights, symmetric_lookup
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.wrap import balance_score, balance_width
from esolangs.runtime._program import Program


def egl(truth_table: str, width: int | None = None) -> str:
    """Build an EGL program computing ``truth_table``; ``width`` wraps it."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        return _wrap("2,1:" + "x" * n + ">" + "+" * int(bit) + "=", width)
    projected = input_weights(truth_table, n)
    builds = (projected, symmetric_lookup(projected))
    # A symmetric table walks one cell a 1 over m + 1 entries
    # ([ablations.symmetric_count]).
    programs = [
        _grid(*build, width, folded=k == 0)
        for k, build in enumerate(builds)
        if build is not None
    ]
    for rest, lead in _constant_halves(truth_table, n):
        live = input_weights(rest, n - 1)
        # Projection can leave the live grid under the lead's four columns.
        if len(live[1]) >= 4:
            programs.append(_grid(*live, width, folded=True, lead=lead))
    programs.extend(
        _wrap(_quartered(truth_table, n, q), width)
        for q in _constant_quarters(truth_table, n)
    )
    return min(programs, key=len)


def _constant_halves(truth_table: str, n: int) -> list[tuple[str, tuple[int, str]]]:
    """The live half and (side, digit) for each constant half of the first input.

    The flags sit at columns 1 and 2, so the live grid needs four columns;
    the caller checks that after projecting the live half.
    """
    half = len(truth_table) // 2
    constant = constant_span_test(truth_table)
    return [
        (
            truth_table[(1 - side) * half : (2 - side) * half],
            (side, truth_table[side * half]),
        )
        for side in range(2 if n >= 3 else 0)
        if constant(side * half, (side + 1) * half)
    ]


def _constant_quarters(truth_table: str, n: int) -> list[int]:
    """Each constant quarter of the first two inputs, when neither half is."""
    quarter = len(truth_table) // 4
    constant = constant_span_test(truth_table)
    if n < 4 or constant(0, 2 * quarter) or constant(2 * quarter, 4 * quarter):
        return []
    return [q for q in range(4) if constant(q * quarter, (q + 1) * quarter)]


def _quartered(truth_table: str, n: int, q: int) -> str:
    """Paint the other half and the live quarter; steer quarter q to its digit.

    b0 sets (1,1) = [b0 == s] and (0,1) = [b0 != s] for q = 2s + t.  Under
    (1,1), b1 sets (1,1) = [b1 == t] and (1,2) = [b1 != t]: the constant arm
    reads the rest and prints the digit, ending at (1,1); the quarter arm
    walks from offset 2Q and ends on a cleared counter cell.  Either way the
    cell above is 0, so only b0 != s enters the last arm, which walks the
    other half.  EGL has no halt, so only the last arm may end anywhere.
    """
    quarter = len(truth_table) // 4
    side, half = divmod(q, 2)
    digit = truth_table[q * quarter]
    other = truth_table[(1 - side) * 2 * quarter : (2 - side) * 2 * quarter]
    own = truth_table[side * 2 * quarter : (side + 1) * 2 * quarter]
    table = other + own[(1 - half) * quarter : (2 - half) * quarter]
    m = len(table).bit_length() - 1
    # The three quarters split into whole rows: at most Q columns.
    columns = min(1 << min(m, (m + 3) // 2), quarter)
    pieces = [*_paint(table, columns)]
    sub = "v" + "+" * 6 + "(-^" + "-" * 8 + "v)^"
    outer = ">+<(-v>+^-<)" if side else "v>+<^(-v>-^+<)"
    inner = "v>>+<<^(-v>+>-<<^)" if half else "v>+<^(-v>->+<<^)"
    reads = "x" * (n - 2) + "v" + "+" * int(digit) + "=>"
    pieces += [
        f"x{sub}{outer}v>(-<^x{sub}{inner}v>(-<^{reads})>(-<<^",
        _move(2 * quarter, columns),
        _walk([1 << (n - 3 - i) for i in range(n - 2)], columns),
        "vv=^))^(-<",
        _walk([1 << (n - 2 - i) for i in range(n - 1)], columns),
        "vv=)",
    ]
    return "".join(pieces)


def _paint(table: str, columns: int) -> list[str]:
    """Header and three-row blocks of ``table``, returning to (0,0)."""
    blocks = len(table) // columns
    pieces = [f"{columns},{3 * blocks}:", "vv"]
    for row in range(blocks):
        cells = table[row * columns : (row + 1) * columns]
        if row % 2:
            cells = cells[::-1]
        step = "<" if row % 2 else ">"
        pieces.append(step.join("+" if bit == "1" else "" for bit in cells))
        if row + 1 < blocks:
            pieces.append("vvv")
    # An even block count ends in column0, row3R-1: reflection lands at row1;
    # an odd one ends at the right edge, so both coordinates reflect.
    pieces.append("_^" if blocks % 2 == 0 else "%^<")
    return pieces


def _move(weight: int, columns: int) -> str:
    return "v" * (3 * (weight // columns)) if weight >= columns else ">" * weight


def _walk(weights: Sequence[int], columns: int) -> str:
    sub = "v" + "+" * 6 + "(-^" + "-" * 8 + "v)^"
    return "".join(f"x{sub}(-{_move(weight, columns)})" for weight in weights)


def _grid(
    weights: Sequence[int],
    truth_table: str,
    width: int | None,
    *,
    folded: bool = False,
    lead: tuple[int, str] | None = None,
) -> str:
    """Paint three-row blocks, then walk by binary or population-count weights.

    With ``lead = (side, digit)`` the grid holds only the first input's live
    half: its bit b sets the counter-row flags (1,1) = 1-b and (1,2) = b; the
    constant arm reads the rest and prints the digit from (1,0), then the live
    arm walks.  Walk reads land on read rows and its counters return to 0, so
    the flags stay clear.
    """
    size = len(truth_table)
    m = size.bit_length() - 1
    # [ablations.trick_prototype_20261102_folded_rows]: minimize W+5R
    # over power-of-two widths analytically; the count reader has one block.
    columns = 1 << min(m, (m + 3) // 2) if folded else size
    pieces = _paint(truth_table, columns)
    sub = "v" + "+" * 6 + "(-^" + "-" * 8 + "v)^"
    if lead is not None:
        side, digit = lead
        reads = "x" * len(weights) + "v" + "+" * int(digit) + "="
        pieces.append(f"x{sub}v>+<^(-v>->+<<^)")
        if side:
            pieces.append(f"v>>(-<<^{reads}>>)<(-<^")
        else:
            pieces.append(f"v>(-<^{reads}>)>(-<<^")
    for weight in weights:
        if not weight:
            pieces.append("x")
            continue
        move = _move(weight, columns)
        pieces.append(f"x{sub}(-{move})")
    pieces.append("vv=" if lead is None else "vv=)")
    return _wrap("".join(pieces), width)


def _wrap(program: str, width: int | None) -> str:
    """Fold the body without splitting the dimension header."""
    if width is None:
        return program
    header, rest = program.split(":", 1)
    header += ":"
    room = max(1, width)
    first = max(0, room - len(header))
    rows = [header + rest[:first]]
    rows.extend(rest[start : start + room] for start in range(first, len(rest), room))
    return "\n".join(rows)


def _balance(default: str) -> str:
    """Return the fold at the balanced width, never narrower than the header.

    The neighbouring widths and ``floor - 1`` never won on 564 tables at
    n=1..12 (``[ablations.balance_width_search]``).
    """
    floor = len(default.partition(":")[0]) + 1
    return min(
        default, _wrap(default, max(floor, balance_width(default))), key=balance_score
    )


def egl_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return egl(request.table, request.width)


def egl_balance_request(request: BalanceRequest) -> Program:
    """Lay out source through the declared balance request interface."""
    return _balance(request.text_source())
