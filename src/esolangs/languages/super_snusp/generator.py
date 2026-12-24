"""Super SNUSP Boolean program generator: a packed-integer lookup.

Horner's rule folds the inputs into a row in cell 0; cell 1 holds the table
as one decimal literal (a digit run is ``cell * 10 + digit``), shifts it by
the row and takes the low bit.  A constant run of 64 or more rows is shifted
in (``[``) rather than written, when that is shorter.  Where the leading
inputs leave only two tables, one lookup's bit heads the next row, and so
on down a chain (three xored fifths: 471 -> 201 chars).  The random ``=``
opcode is never used.  At n=2 four nonconstant tables use a fixed short form.

Complementing a common prefix can move the contrasting rows to the low end
of the packed integer. The shorter program wins.

State walk (:mod:`.walk`).  A table that a machine of at most 63 states
answers races one step in a three-row loop, on area
([ablations.state_machine]).

Inputs that interchange only within classes count by a weight a class
(:func:`_class_reads`; two classes of six: 141 chars against 1,334).

Size:
    The table's decimal digits, at most ceil(0.30103(T-1)), plus 8n + 19
    chars; constants use n + 4 cells (read each byte, then overwrite with 48/49).
    n=2 parity: 16 chars, n=16 and: 49 chars, n=16 parity: 49 chars.
    At n=16 a zero half takes 10,035 chars against 19,875 random.
    Symmetric tables, also on their essential inputs alone, count set bits.
    A walk grows by a digit of n: n=8 parity: 47 chars, n=8 and: 47 chars.

Decisions:
    A packed integer has no subtrees to share.  A bounded ANF
    evaluator beat the former ``*``-per-entry lookup by only 2.83% at its n=4
    cap (all 65,536 tables; 0.80% without the polarity pass), under the 10%
    bar, and the decimal literal is smaller still.  The balanced layout writes
    the literal as Horner chunks (:func:`_chunked`), since a fold cannot split
    a digit run and one run ~0.3T wide made the balanced area T**2.
"""

import re
from math import isqrt
from typing import NamedTuple

from esolangs.generation.helpers import _validate_truth_table, constant_spans
from esolangs.generation.lookup import counted_outputs
from esolangs.generation.projection import (
    background_prefixes,
    essential_inputs,
    input_weights,
    read_at,
    signed_sums,
    split_chains,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.token_balance import CELL_ASPECT
from esolangs.generation.wrap import balance_score
from esolangs.languages.super_snusp.walk import area, walked
from esolangs.runtime._program import Program
from esolangs.runtime.memory import format_integer

__all__ = ["super_snusp"]


def _decimal(value: int, width: int = 0) -> str:
    """Return ``value`` in decimal, zero-padded to ``width``.

    Halve large values by powers of ten. The shared formatter handles
    each base case even under a lower process-wide digit limit.
    """
    if value.bit_length() <= 12000:
        return format_integer(value).zfill(width)
    half = value.bit_length() * 3 // 20
    high, low = divmod(value, 10**half)
    return _decimal(high, max(width - half, 0)) + _decimal(low, half)


def _chunked(value: int, bits: int) -> str:
    """Return the Horner code that leaves ``value`` in cell 1, stack as before.

    Cell 2 holds the shift ``bits``; each
    chunk is cell 1 ``<<= bits`` then ``+= chunk`` (pushed, added, popped).
    """
    count = -(-value.bit_length() // bits)
    mask = (1 << bits) - 1
    chunks = [
        _decimal((value >> (bits * (count - 1 - i))) & mask) for i in range(count)
    ]
    steps = [f"<[>{chunk}{{<+$" for chunk in chunks[1:]]
    return f"<{chunks[0]}>{bits}{{" + ">".join(steps) + "$"


class _Lookup(NamedTuple):
    prefix: str
    decimal: str
    value: int
    flip: bool
    rows: int = 0


#: Shortest constant run shifted in rather than written: 64 rows are 19
#: digits against the 12 or so commands of a shift.
_LEAST_RUN = 64


def _folded(value: int, rows: int) -> str | None:
    """Leave ``value`` in cell 1 from cell 2, its constant runs shifted in.

    Rows run from the top by Horner's rule, cell 2 staging each operand on
    the stack: a dense stretch shifts cell 1 left by its length (``[``) and
    adds its literal, a zero run only shifts, and a one run adds one before
    the shift and subtracts it after.  None when no run is 64 rows long.
    """
    bits = format(value, f"0{rows}b")[::-1]
    runs = constant_spans(bits, _LEAST_RUN)
    if not runs:
        return None
    parts: list[str] = []
    done = rows
    for start, stop, bit in [*reversed(runs), (0, 0, "0")]:
        # A block outside every run is not constant, so no stretch is zero.
        if stretch := bits[stop:done]:
            literal = _decimal(int(stretch[::-1], 2))
            if parts:
                parts.append(f"{len(stretch)}{{<[>${literal}{{<+>$")
            else:
                parts.append(f"<{literal}>")
        if stop > start and (parts or bit == "1"):
            shift = f"{stop - start}{{<[>$"
            if bit == "0":
                parts.append(shift)
            elif parts:
                parts.append(f"1{{<+>${shift}1{{<->$")
            else:
                parts.append(f"<1>{shift}1{{<->$")
        done = start
    return "".join(parts) + "<"


def _lookup_plan(truth_table: str, n: int) -> _Lookup:
    """Prepare the row reader and the shorter decimal polarity."""
    used = essential_inputs(truth_table, n)
    outputs = counted_outputs(read_at(truth_table, used, n), len(used))
    if outputs is None:
        weights, projected = input_weights(truth_table, n)
        read = "*>,%{<+$"
    else:
        # An ignored input weighs nothing: it is read into scratch.
        weights, projected = tuple(int(i in used) for i in range(n)), outputs
        read = ">,%{<+$"
    lookup = _indexed_lookup(projected, weights, read, 0)
    if outputs is None:
        for weighed, low, answers in signed_sums(
            input_weights(truth_table, n, essential=used)
        ):
            classed = _packed(answers, _class_reads(weighed, -low))
            lookup = min(lookup, classed, key=lambda plan: len(_emit_lookup(plan)))
    if outputs is None and len(projected) >= 256:
        for mask, _ in background_prefixes(projected):
            shifted = "".join(projected[row ^ mask] for row in range(len(projected)))
            candidate = _indexed_lookup(shifted, weights, read, mask)
            lookup = min(lookup, candidate, key=lambda plan: len(_emit_lookup(plan)))
    return lookup


def _indexed_lookup(
    projected: str, weights: tuple[int, ...], read: str, mask: int
) -> _Lookup:
    # Keep the persistent 2 above the ASCII offset. Ignored inputs use
    # scratch cell 1, which the next read or literal overwrites.
    # See [ablations.stacked_two_horner] and [ablations.stacked_ascii_zero].
    inverted_read = read.replace(",%", ",)%")
    reads = "".join(
        inverted_read if weight & mask else read if weight else ">,<"
        for weight in weights
    )
    head = "0" + reads
    if head.startswith("0" + read):
        # The first read's accumulator is still 0, so it need not be cleared,
        # doubled or added to: the read cell becomes the accumulator, and the
        # relative run continues one cell right.
        head = ">,%{$" + head[1 + len(read) :]
    return _packed(projected, head)


def _class_reads(weights: tuple[int, ...], start: int = 0) -> str:
    """Leave in cell 0 ``start`` and the weights of the set inputs.

    Cell 1 takes every read.  A weight-1 bit is added to cell 0.  A heavier
    class either adds its bit w times, or counts in a cell of its own (2,
    -1, 3, ...) that is multiplied by w and added once the reads are done:
    whichever is shorter for it.
    """
    heavy = sorted({weight for weight in weights if abs(weight) > 1})
    cells: dict[int, int] = {}
    for weight in heavy:
        # The k-th own cell is 2, -1, 3, -2, ...: out and back from cell 1.
        k = len(cells)
        cell = k // 2 + 2 if k % 2 == 0 else -(k // 2 + 1)
        out = (">" if cell > 1 else "<") * abs(cell - 1)
        back = ("<" if cell > 0 else ">") * abs(cell)
        own = weights.count(weight) * len(out + back) + len(
            f">{abs(weight)}{{{out}*${{{back}+$"
        )
        if own < weights.count(weight) * abs(weight):
            cells[weight] = cell
    parts = [str(start)]
    for weight in weights:
        if weight in cells:
            cell = cells[weight]
            out = (">" if cell > 1 else "<") * abs(cell - 1)
            back = ("<" if cell > 0 else ">") * abs(cell)
            parts.append(f">,%{{{out}+${back}")
        elif weight:
            parts.append(">,%{<" + ("+" if weight > 0 else "-") * abs(weight) + "$")
        else:
            parts.append(">,<")
    for weight, cell in cells.items():
        out = (">" if cell > 1 else "<") * abs(cell - 1)
        back = ("<" if cell > 0 else ">") * abs(cell)
        sign = "+" if weight > 0 else "-"
        parts.append(f">{abs(weight)}{{{out}*${{{back}{sign}$")
    return "".join(parts)


def _packed(projected: str, head: str) -> _Lookup:
    """Return the lookup of ``projected`` behind ``head``, in its shorter polarity."""
    value = int(projected[::-1], 2)
    opposite = (1 << len(projected)) - 1 - value
    plain, other = _decimal(value), _decimal(opposite)
    flip = len(other) < len(plain)
    return _Lookup(
        f'"{49 if flip else 48}{{2{{{head}',
        other if flip else plain,
        opposite if flip else value,
        flip,
        len(projected),
    )


def _split_lookups(truth_table: str, n: int) -> list[str]:
    """Return the programs that look up a bit and then the next part by it.

    Each lookup but the last stops at ``%``, its bit in the pointed cell: the
    top digit of the next one's Horner row, so the later reads double it in
    place (:func:`~esolangs.generation.projection.split_chains`).
    """
    programs = []
    for bit, *tables in split_chains(truth_table, n):
        stages = [_lookup_plan(bit, len(bit).bit_length() - 1)]
        for table in tables:
            # A complemented literal leaves the complemented bit.
            half = len(table) // 2
            rest = table[half:] + table[:half] if stages[-1].flip else table
            weights, projected = input_weights(rest, len(rest).bit_length() - 1)
            reads = "".join("*>,%{<+$" if weight else ">,<" for weight in weights[1:])
            stages.append(_packed(projected, reads))
        # The last's two pushes open the program; every stage shares them.
        opening = len('"48{2{')
        body = [_shifted(stage) for stage in stages]
        programs.append(
            body[-1][:opening]
            + "".join(part[opening:] for part in body)
            + _printed(stages[-1])
        )
    return programs


def _flat(truth_table: str, n: int) -> str:
    """Return the shortest single line."""
    short = _short_program(truth_table, n)
    if short is not None:
        return short
    whole = _emit_lookup(_lookup_plan(truth_table, n))
    return min([whole, *_split_lookups(truth_table, n)], key=len)


def _emit_lookup(lookup: _Lookup, chunk_digits: int = 0) -> str:
    """Shift the table by the input row, optionally storing it in Horner chunks."""
    return _shifted(lookup, chunk_digits) + _printed(lookup)


def _shifted(lookup: _Lookup, chunk_digits: int = 0) -> str:
    """Leave the row's stored bit in the pointed cell, the 2 still stacked."""
    if chunk_digits and len(lookup.decimal) > chunk_digits:
        # The largest bit count whose chunk, 2**bits - 1, fits the digits.
        bits = (10**chunk_digits).bit_length() - 1
        literal = _chunked(lookup.value, bits)
    else:
        literal = "<" + lookup.decimal
        folded = _folded(lookup.value, lookup.rows)
        if folded is not None and len(folded) < len(literal):
            literal = folded
    return lookup.prefix + ">>" + literal + "<{>]$%"


def _printed(lookup: _Lookup) -> str:
    """Print the digit of the bit left by :func:`_shifted`."""
    return "$^." if lookup.flip else "$+."


def _short_program(truth_table: str, n: int) -> str | None:
    """Return a native constant or a two-input short form, if available."""
    if truth_table.count(truth_table[0]) == len(truth_table):
        return '"' + "," * n + f"{48 + int(truth_table[0])}."
    if n == 2:
        # Native projections (3/5) and XOR/OR (6/7); explicit START pins heading.
        # Compile-time pieces avoid allocation ([ablations.two_input_short_forms]).
        word = int(truth_table, 2)
        if word in (3, 5):
            return '"48{,-> ,-<' + "^." if word == 3 else '"48{,-> ,-<' + ">^."
        if word in (6, 7):
            return '"48{,-> ,-<^{>' + "|." if word == 7 else '"48{,-> ,-<^{>' + "^."
    return None


def _super_snusp_tokens(program: str) -> list[str]:
    """Split ``program`` into the pieces a fold may not break apart.

    Every command is one cell except a run of digits: a digit multiplies
    what the cell already holds by ten, and *any* non-digit clears that, so
    the mirrors of a fold between ``4`` and ``8`` would leave 4 and 8
    instead of 48.
    """
    return re.findall(r"\d+|.", program, re.DOTALL)


def _super_snusp_folded(tokens: list[str], limit: int) -> str:
    r"""Fold ``program`` into a boustrophedon inside ``width`` columns.

    ``\\`` then ``/`` stacked turn an eastward row round in one row and one
    column; at the west edge ``/`` then ``\\`` turn it back.  A westward row
    is written in the order the pointer meets its cells (right to left on the
    page).  Mirrors sit at the far edges with a blank gap before them, which
    the pointer walks over, so no padding commands are needed. The limit
    is at least two more than the longest token.
    """
    cells: dict[tuple[int, int], str] = {}
    row, col, step = 0, 0, 1
    index = 0
    # One row per iteration; the last breaks out before placing mirrors.
    while True:
        edge = limit - 1 if step == 1 else 0
        mirror, under = ("\\", "/") if step == 1 else ("/", "\\")
        room = abs(edge - col)
        taken: list[str] = []
        used = 0
        while index < len(tokens):
            token = tokens[index]
            if taken and used + len(token) > room:
                break
            taken.append(token)
            used += len(token)
            index += 1
        for i, char in enumerate("".join(taken)):
            cells[row, col + i * step] = char
        if index == len(tokens):
            break
        cells[row, edge] = mirror
        cells[row + 1, edge] = under
        row += 1
        step = -step
        col = edge + step
    height = max(r for r, _ in cells) + 1
    ends: dict[int, int] = {}
    for r, c in cells:
        ends[r] = max(ends.get(r, 0), c)
    return "\n".join(
        "".join(cells.get((r, c), " ") for c in range(ends.get(r, -1) + 1)).rstrip()
        for r in range(height)
    )


def super_snusp(truth_table: str, width: int | None = None) -> str:
    """Build a Super SNUSP program; ``width`` folds it (:func:`_super_snusp_folded`).

    Positive widths below the fold floor use the vertical layout;
    nonpositive widths fold at the floor.
    """
    n = _validate_truth_table(truth_table)
    flat = _short_program(truth_table, n)
    if flat is None:
        flat = _flat(truth_table, n)
        walk = _walk(truth_table)
        if (
            walk is not None
            and area(walk) < len(flat)
            and (width is None or max(map(len, walk.split("\n"))) <= width)
        ):
            return walk
    if width is None or len(flat) <= width:
        return flat
    return _FoldPlan(flat).layout(width)


class _FoldPlan:
    """Keep the tokens and whole-token width floor for every fold."""

    def __init__(self, flat: str) -> None:
        self.flat = flat
        self.tokens = _super_snusp_tokens(flat)
        self.floor = max(len(token) for token in self.tokens) + 2

    def layout(self, width: int) -> str:
        if len(self.flat) <= width:
            return self.flat
        if 0 < width < self.floor:
            # The wiki permits an unmarked entry. The bottom-right entry climbs
            # the evaluator, saving 53% at width 3 (356 tables through n=7).
            return "\n".join(reversed("/" + self.flat[1:]))
        return _super_snusp_folded(self.tokens, max(width, self.floor))


def balance_super_snusp(flat: str, *, plan: _FoldPlan | None = None) -> str:
    """Return the best-balanced supported layout of a generated straight line.

    For A=CELL_ASPECT and s=ceil(sqrt(A*L)), the normal fold's W=A*H crossing
    and its predecessor lie in [s-1, s+(4+A)//2] when every token has at most
    two cells.  Row count decreases with width, so only crossing neighbors can
    win.  The decimal literal cannot be split, so the narrowest fold that
    holds it whole is a candidate too.
    """
    side = isqrt(CELL_ASPECT * len(flat) - 1) + 1
    # H rows hold at most (W-1)+(H-1)(W-2) cells and at least
    # (W-2)+(H-2)(W-3)+1: first-row room is W-1, later room W-2, and each
    # row wastes at most one.  So H >= (L-1)/(W-2) and H <= (L+W-5)/(W-3).
    if plan is None:
        plan = _FoldPlan(flat)
    floor = plan.floor
    widths = dict.fromkeys(
        max(floor, width)
        for width in (*range(side - 1, side + (4 + CELL_ASPECT) // 2 + 1), floor)
    )
    return min(
        flat,
        *(plan.layout(width) for width in widths),
        plan.layout(1),
        key=balance_score,
    )


def _balance(table: str) -> str:
    """Balance the straight line, or the same lookup with a chunked literal.

    A digit run is one unsplittable token, so every fold of the plain
    literal is that wide (T**2 area).  The chunked literal's tokens are
    a fraction of the fold side, so the fold is O(T); chunk widths of 1/2, 1/4
    and 1/8 of the side are tried against the plain layout.
    """
    n = _validate_truth_table(table)
    default = _flat(table, n)
    plan = _FoldPlan(default)
    balanced = balance_super_snusp(default, plan=plan)
    if plan.floor <= 6:
        return balanced
    # A short form's longest token is the two-digit "48", so its floor is 4.
    lookup = _lookup_plan(table, n)
    side = isqrt(CELL_ASPECT * len(default) - 1) + 1
    widths = dict.fromkeys(max(2, side // divisor) for divisor in (2, 4, 8))
    programs = dict.fromkeys(_emit_lookup(lookup, width) for width in widths)
    return min(
        [
            balanced,
            *(
                balance_super_snusp(program)
                for program in programs
                if program != default
            ),
        ],
        key=balance_score,
    )


def _walk(table: str) -> str | None:
    n = _validate_truth_table(table)
    kept = essential_inputs(table, n)
    return walked(table, kept, n) if kept else None


def super_snusp_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    if request.balance:
        flat = _balance(request.table)
        walk = _walk(request.table)
        return flat if walk is None else min(flat, walk, key=balance_score)
    return super_snusp(request.table, request.width)
