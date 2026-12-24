"""Collatz Multiverse Boolean program generator: a coded cell table and a decoder.

Packed builds read inputs into registers; the essential ones are summed into an
address that indexes an array ``A`` of packed cells; the last two or three
inputs select a bit inside the decoded cell. From sixteen essential inputs
the cell width is a power of two near half that arity. Under a width
request affine tables stream through two registers instead. A constant
table reads every input and
prints one constant, deriving its ASCII byte by signed halving with odd
precursors. The shortest build over the essential inputs wins.  From nine
essential inputs the default build
races longer cells (horner.py), built digit by digit in one register and
shifted to the row by a computed jump into a run of halvings, and from
five it races cells of plain bits (quotients.py), spelled as ``a q + b``
from any constants (n=16 random: 187,263 -> 115,939 chars).  A table
symmetric in its essential inputs chains them into a count that indexes
its answers by count (:func:`_cm_counted`); inputs that interchange only
within classes share a weight, each class one digit of the count.  Where the
leading inputs leave only two tables, one cell table finds which and a second
reads that bit as its first input, and so on (:func:`_cm_split`; ``f ^ g ^ h``
over thirds at n=15: 5,198 chars, 9,187 as two).  A last table in
quotient cells encloses the earlier ones, as its loop jumps to absolute lines
(:func:`_cm_split_quotients`; n=12 xor of halves: 4,187 chars against 5,833).
A table that few states answer
(:mod:`esolangs.generation.machine`) keeps their moves in ``A``, three lines
an input (:func:`_cm_walk`; n=12 two adjacent ones:
1,182 chars against 6,236), in any order: two numbers' bits in step, either
number backwards, or the first input with the last (n=12 palindromes: 5,470 ->
1,305 chars).  A walk in the inputs' order, or a count over all of them, reads
in a loop (loops.py; n=12 two adjacent ones: 1,182 -> 740 chars).

Size:
    O(T) for packed tables, O(n) for affine ones.
    n=10 parity: 631 chars, n=10 and: 631 chars,
    n=10 random 1847: 5,412 chars. Constants use 23n+228+20bit chars;
    n=8 zero: 412 chars. n=16 random 1847: 115,939 chars.

Decisions:
    Below sixteen essential inputs, eight-row cells serve endpoint
    products; dense tables pay for too many distinct decoders
    ([ablations.eight_row_cells]).
    A decoder indexed by cell value rather than code, and the empty cell on
    top code, lose or fall under the 10% bar
    (:func:`_cm_codes`).
"""

import re
from collections import Counter
from collections.abc import Iterator, Sequence
from functools import cached_property
from itertools import pairwise

from esolangs.generation.algebraic import affine_form
from esolangs.generation.grid import grid_width
from esolangs.generation.helpers import _ASCII_ZERO, _validate_truth_table
from esolangs.generation.lookup import (
    constant_output,
    exceptional_row,
    packed_cells,
    symmetric_outputs,
)
from esolangs.generation.machine import Machine, machine, machines
from esolangs.generation.projection import (
    SignedSum,
    essential_inputs,
    input_weights,
    read_at,
    signed_sums,
    split_chains,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.wrap import balance_score
from esolangs.languages.collatz_multiverse._constants import _cm_chain, _cm_constants
from esolangs.runtime._program import Program

__all__ = ["balance_collatz_multiverse", "collatz_multiverse"]


#: Table rows a Collatz Multiverse cell carries, and so its decoder's stride.
#: A cell costs one line whatever its width and the decoder ``c`` lines per
#: distinct cell: at most 64 for four, but up to 2048 for eight.
_CM_CHUNK = 4
_CM_FLIP = str.maketrans("01", "10")

#: The shortest line that does nothing -- ``z`` is the zero register.
_CM_PAD = "z=z x+z,NOT PRINT."

#: The fold line ``{dst}=k1 x+{src}``: ``d = A x + B`` is ``d := B + d*A``
#: for a destination holding zero and ``d := d // 2`` for an even one, so
#: folding ``src`` into ``dst`` accumulates without a separate add line.
_CM_FOLD = "{dst}=k1 x+{src},NOT PRINT."


#: Renamable registers in a laid-out program.
_CM_REGISTER = r"k\d+|w\d+|b\d+|\bout\b|\bzero\b"


def _cm_cells(
    lines: list[str], array: str, values: list[str | None], capture: str
) -> None:
    """Append a block placing ``values`` at consecutive cells of ``array``.

    An array subscript may name ``lineNumber``, so ``A[lineNumber] = z x + v``
    drops ``v`` into the cell the writing line's own number addresses: one
    line a cell, no pointer to advance.  ``capture`` takes the address one
    below the first cell -- a line rather than a built constant, padded odd so
    the reader can sum even weights into it.  A ``None`` value gets a pad
    line, trailing runs included: dropping a block's trailing pads saved a
    fixed ~74 chars a program, a share that tends to zero
    ([ablations.trailing_pad_drop]).
    """
    if len(lines) % 2:
        lines.append(_CM_PAD)
    lines.append(f"{capture}=z x+lineNumber,NOT PRINT.")
    lines += [
        f"{array}[lineNumber]=z x+{value},NOT PRINT." if value else _CM_PAD
        for value in values
    ]


def _cm_codes(counts: Counter[int]) -> dict[int, int]:
    """Return codes ``0, 1, ...`` for the distinct cells: the decoder spans them.

    A cell's code, not its bits, is what the table stores and the decoder is
    indexed by, so a table with ``m`` distinct cells needs ``4 m`` decoder
    lines whatever their values -- ``1000`` is value 1 but ``0001`` is 8,
    and a decoder spanning the values paid 32 lines to reach it.  The top
    code goes to the non-empty cell whose highest set bit is lowest; the
    remaining codes follow the frequency ranking, code 0 first.
    Preferring the empty cell for code 0 lost on every corpus measured
    ([ablations.coded_cells]).  Putting the empty cell on top instead loses 2.6% at
    n=8 (13 random tables).
    """
    ranked = sorted(counts, key=lambda v: (-counts[v], v))
    pool = [value for value in ranked if value != 0] or ranked
    top = min(pool, key=lambda v: (v.bit_length(), -counts[v]))
    ranked.remove(top)
    return {value: code for code, value in enumerate([*ranked, top])}


def _cm_narrow_constants(needed: set[int]) -> list[str]:
    """Capture constants at their numbered lines; intervening pads are inert."""
    needed = needed | {1, 2, 3, 4}  # k1..k4: the cursor and address code reads them
    return [
        f"k{value}=z x+lineNumber,NOT PRINT." if value in needed else _CM_PAD
        for value in range(1, max(needed) + 1)
    ]


def _cm_narrow_cells(
    lines: list[str], array: str, values: list[str | None], capture: str
) -> None:
    """Write at odd indices 3+2i; an odd cursor advances without halving."""
    lines += [f"{capture}=z x+k1,NOT PRINT.", "r=z x+k3,NOT PRINT."]
    end = max((i for i, value in enumerate(values) if value), default=-1) + 1
    for value in values[:end]:
        if value:
            lines.append(f"{array}[r]=z x+{value},NOT PRINT.")
        lines.append("r=k1 x+k2,NOT PRINT.")


class _CmTable:
    """One table's cells, their codes and the constants a program needs."""

    def __init__(
        self,
        truth_table: str,
        n: int,
        order: list[int],
        *,
        invert: bool,
        chunk: int,
        numbered: bool = True,
        address_scale: int = 1,
        projected: str | None = None,
    ) -> None:
        table = read_at(truth_table, order, n) if projected is None else projected
        if invert:
            table = table.translate(_CM_FLIP)
        self.chunk = chunk
        self.chunks = (
            list(map(ord, packed_cells(table, chunk)))
            if chunk <= 8
            else [
                int(table[i : i + chunk][::-1], 2) for i in range(0, len(table), chunk)
            ]
        )
        uses = Counter(self.chunks)
        self.codes = (
            _cm_codes(uses) if numbered else {value: value for value in self.chunks}
        )
        self.high = max(len(order) - (chunk.bit_length() - 1), 0)
        weights = {address_scale * 2 ** (self.high - 1 - k) for k in range(self.high)}
        self.stored = sorted(
            (code, value) for value, code in self.codes.items() if code
        )
        self.needed = {
            _ASCII_ZERO + invert,
            *weights,
            *(address_scale * chunk * code for code, _ in self.stored),
        }
        self.needed.update(
            address_scale * (1 << j) for j in range(len(order) - self.high)
        )
        self.names = {
            value: f"k{address_scale * chunk * code}" for code, value in self.stored
        }


def _cm_build(
    truth_table: str,
    n: int,
    order: list[int],
    *,
    numbered: bool = True,
    narrow: bool = False,
    invert: bool = False,
    chunk: int = _CM_CHUNK,
    projected: str | None = None,
) -> str:
    """Emit the cell-and-decoder program over ``order``'s inputs.

    ``order`` names the inputs the address is built from, most significant
    first; its last log2(chunk) select a row within a cell and the rest index the
    cells.  An input it leaves out is still read, and never added.
    A cell's code ``c`` has constant ``chunk * c`` (:func:`_cm_codes`); the decoder
    holds its bit ``j`` at ``chunk * c + j``.  ``numbered`` False stores each cell's
    own value as its code, the build before :func:`_cm_codes` numbered cells.
    ``narrow`` uses odd indices ``3 + 2 i`` and doubles address offsets.
    ``invert`` stores the complemented table -- an empty cell is a cheap pad
    line, so the sparser polarity costs less -- and prints ``49 - bit``.
    """
    address_scale = 2 if narrow else 1
    built = _CmTable(
        truth_table,
        n,
        order,
        invert=invert,
        chunk=chunk,
        numbered=numbered,
        address_scale=address_scale,
        projected=projected,
    )
    chunks, codes, names = built.chunks, built.codes, built.names
    high, needed, stored = built.high, built.needed, built.stored
    # Decoder/cell pads can capture constants before their first use. Keep the
    # odd-index narrow reader for its column floor ([ablations.pad_constants]).
    pending = set(_cm_chain(needed)) if not narrow else set()
    lines = _cm_narrow_constants(needed) if narrow else _cm_constants(())
    start = len(lines)
    _cm_emit_decoder(lines, codes, narrow=narrow, chunk=chunk)
    if not narrow:
        _cm_host_constants(lines, start, pending)
        lines += _cm_constants({chunk * code for code, _ in stored}, pending=pending)
    start = len(lines)
    _cm_emit_cells(lines, chunks, names, narrow=narrow)
    if not narrow:
        _cm_host_constants(lines, start, pending)
        lines += _cm_constants(needed, pending=pending)
    _cm_emit_address(lines, n, order, high, address_scale, invert=invert)
    if not narrow:
        _cm_prune_captures(lines)
    return "\n".join(lines)


def _cm_host_constants(lines: list[str], start: int, pending: set[int]) -> None:
    """Replace pads by useful numbered constants, recording their availability."""
    for index in range(start, len(lines)):
        value = index + 1
        if lines[index] == _CM_PAD and value in pending:
            lines[index] = f"k{value}=z x+lineNumber,NOT PRINT."
            pending.remove(value)


def _cm_prune_captures(lines: list[str]) -> None:
    """Restore a pad where capturing a child made its captured ancestor dead."""
    reads = {
        name
        for line in lines
        for name in re.findall(r"\bk\d+\b", line.partition("=")[2])
    }
    for index, line in enumerate(lines):
        name, _, rhs = line.partition("=")
        if name.startswith("k") and "x+lineNumber," in rhs and name not in reads:
            lines[index] = _CM_PAD


def _cm_emit_decoder(
    lines: list[str], codes: dict[int, int], *, narrow: bool, chunk: int
) -> None:
    """Decoder phase: write the decoder cells ``D`` the lookup reads back."""
    decoder: list[str | None] = [None] * (chunk * (max(codes.values()) + 1))
    for value, code in codes.items():
        for j in range(chunk):
            if (value >> j) & 1:
                decoder[chunk * code + j] = "k1"
    cells_builder = _cm_narrow_cells if narrow else _cm_cells
    cells_builder(lines, "D", decoder, "t")


def _cm_emit_cells(
    lines: list[str], chunks: list[int], names: dict[int, str], *, narrow: bool
) -> None:
    """Cells phase: write each chunk's code name into array ``A``."""
    cells_builder = _cm_narrow_cells if narrow else _cm_cells
    cells_builder(lines, "A", [names.get(value) for value in chunks], "s")


def _cm_emit_address(
    lines: list[str],
    n: int,
    order: list[int],
    high: int,
    address_scale: int,
    *,
    invert: bool = False,
) -> None:
    """Address phase: read the inputs, sum the address, print the bit.

    Every input is read into its ``w`` register; the ones ``order`` names
    before ``high`` are weighted into ``s``, the rest select within the
    decoded cell.  The output lines follow the cells phase's arrays.
    """
    lines.extend(f"w{i}=z x+input,NOT PRINT." for i in range(n))
    # ``s`` sits one below the first cell, so the address wants the missing
    # one -- folded into the only odd weight, which has to be added last:
    # ``d = A x + B`` is ``d := B + d*A`` for a destination holding zero and
    # ``d := d // 2`` for an even one, so nothing may halve the address.
    cells, select = order[:high], order[high:]
    for k, i in enumerate(cells[:-1]):
        lines.append(f"w{i}=k{address_scale * 2 ** (high - 1 - k)} x+z,NOT PRINT.")
        lines.append(_CM_FOLD.format(dst="s", src=f"w{i}"))
    if cells:
        lines.append(f"w{cells[-1]}=k{address_scale} x+k{address_scale},NOT PRINT.")
        lines.append(_CM_FOLD.format(dst="s", src=f"w{cells[-1]}"))
    else:
        lines.append(f"s=k1 x+k{address_scale},NOT PRINT.")
    lines.append("t=k1 x+A[s],NOT PRINT.")
    for k, i in enumerate(select[:-1]):
        weight = address_scale * 2 ** (len(select) - 1 - k)
        lines.append(f"w{i}=k{weight} x+z,NOT PRINT.")
        lines.append(_CM_FOLD.format(dst="t", src=f"w{i}"))
    one = f"k{address_scale} x+k{address_scale}"
    lines.append(f"w{select[-1]}={one},NOT PRINT.")
    lines.append(_CM_FOLD.format(dst="t", src=f"w{select[-1]}"))
    lines.append("o=z x+D[t],NOT PRINT.")
    # ``o`` holds the bit: ``0 * a + b`` for a zero, ``1 * a + b`` for a one.
    if invert:
        lines.append(f"o=negativeOne x+k{_ASCII_ZERO + 1},DO PRINT.")
    else:
        lines.append(f"o=k1 x+k{_ASCII_ZERO},DO PRINT.")


#: Every register and array a cell table spells but its constants and ``z``.
_CM_OWN = re.compile(r"\b(A|D|s|t|o|r|w\d+)\b")


def _cm_stage(lines: list[str], table: str, n: int, *, invert: bool) -> list[str]:
    """Return ``lines`` and a lookup of ``table`` after them, its print line last.

    Only the constants ``lines`` did not make are built, and by arithmetic:
    the new line numbers are no longer the values they name.
    """
    order = essential_inputs(table, n)
    built = _CmTable(table, n, order, invert=invert, chunk=_cm_chunk(table))
    made = {line.partition("=")[0] for line in lines}
    pending = {v for v in _cm_chain(built.needed) if f"k{v}" not in made}
    lines = lines + _cm_constants(built.needed, pending=pending)
    _cm_emit_decoder(lines, built.codes, narrow=False, chunk=built.chunk)
    _cm_emit_cells(lines, built.chunks, built.names, narrow=False)
    _cm_emit_address(lines, n, order, built.high, 1, invert=invert)
    return lines


def _cm_split(chain: tuple[str, ...]) -> str:
    """Return the program looking each table up with the bit before it read first.

    A table but the last stops at ``o``, its bit.  The next goes on below it
    under its own register names, as an assignment cannot clear a register.
    """
    bit, *middle, rest = chain
    m = len(bit).bit_length() - 1
    first = _cm_build(bit, m, essential_inputs(bit, m), chunk=_cm_chunk(bit))
    head = first.split("\n")[:-1]

    def onward(
        head: list[str], table: str, tag: str, held: str, *, invert: bool
    ) -> list[str]:
        """Return ``head`` and ``table``'s lookup, ``held`` its first input."""
        k = len(table).bit_length() - 1
        lines = _cm_stage(head, table, k, invert=invert)
        own = [_CM_OWN.sub(rf"\1{tag}", line) for line in lines[len(head) :]]
        read = f"w0{tag}=z x+input,NOT PRINT."
        own[own.index(read)] = f"w0{tag}=z x+{held},NOT PRINT."
        return head + own

    held = "o"
    for at, table in enumerate(middle):
        head = onward(head, table, f"q{at}", held, invert=False)[:-1]
        held = f"oq{at}"
    return min(
        (
            "\n".join(onward(head, rest, "q", held, invert=invert))
            for invert in (False, True)
        ),
        key=len,
    )


def _cm_walk(found: Machine, order: Sequence[int]) -> str:
    """Walk a state machine's moves in ``A``, an input of ``order`` at a time.

    State ``s`` is the number ``2 s``, and ``A[2 s + bit]`` its move; adding a
    state to an input read, 0 or 1, takes one line.  State 0 is what an unset
    cell or register reads, so the start and moves to it take no line.
    """
    from esolangs.languages.collatz_multiverse.horner import named

    cells = {
        2 * state + bit: 2 * to
        for bit, row in enumerate(found.moves)
        for state, to in enumerate(row)
        if to
    }
    ones = [2 * state for state, answer in enumerate(found.answers) if answer]
    values = {*cells, *cells.values(), *ones, 1, _ASCII_ZERO} - {0}
    lines = [line.removesuffix(",NOT PRINT.") for line in _cm_constants(values)]
    # ``z`` is never set: address 0.
    lines += [f"A[{f'k{at}' if at else 'z'}]=z x+k{to}" for at, to in cells.items()]
    lines += [f"B[{f'k{code}' if code else 'z'}]=z x+k1" for code in ones]
    state = "z"
    read = 0
    for i in order:
        # Each input keeps its register, so those before it are read ahead.
        lines += [f"w{at}=z x+input" for at in range(read, i + 1)]
        read = max(read, i + 1)
        if i != order[0]:
            lines.append(f"w{i}=k1 x+{state}")
        state = f"u{i}"
        lines.append(f"{state}=z x+A[w{i}]")
    lines.append(f"o=z x+B[{state}]")
    text = "".join(f"{line},NOT PRINT.\n" for line in lines)
    return named(f"{text}o=k1 x+k{_ASCII_ZERO},DO PRINT.", _WALK_TAKEN)


def _cm_walks(table: str, n: int) -> Iterator[str]:
    """Yield the walks, one of them pairing the first input with the last."""
    for order, found in machines(table, n):
        yield _cm_walk(found, order)
    if n % 2 == 0:
        ends = zip(range(n // 2), reversed(range(n)), strict=False)
        order = [i for pair in ends for i in pair]
        if (paired := machine(read_at(table, order, n))) is not None:
            yield _cm_walk(paired, order)


def _cm_loops(table: str, n: int) -> Iterator[str]:
    """Yield the programs reading in a loop."""
    from esolangs.languages.collatz_multiverse.loops import looped_count, looped_walk

    if (found := machine(table)) is not None:
        yield from looped_walk(found, n)
    if (counts := symmetric_outputs(table, n)) is not None:
        yield from looped_count(counts)


#: Names the walk spells itself.
_WALK_TAKEN = frozenset("ABoz")


def _cm_split_quotients(chain: tuple[str, ...]) -> str | None:
    """Return :func:`_cm_split` with its last table in quotient cells, if it fits.

    The quotient program encloses the earlier lookups: their registers take
    names the renaming gives free letters (``b9..``).
    """
    from esolangs.languages.collatz_multiverse.quotients import quotient_cells

    *earlier, rest = chain
    k = len(rest).bit_length() - 1
    inputs = essential_inputs(rest, k)
    # Under five inputs the lookup wins every table.
    if len(inputs) < 5 or inputs[0]:
        return None
    registers: dict[tuple[int, str], str] = {}

    def first(lines: list[str]) -> str:
        held = ""
        for at, table in enumerate(earlier):

            def renamed(match: re.Match[str], at: int = at) -> str:
                name = f"b{900 + len(registers)}"
                return registers.setdefault((at, match.group()), name)

            # The second stage's own constants are bare assignments, without flags.
            head = len(lines)
            m = len(table).bit_length() - 1
            for line in _cm_stage(lines, table, m, invert=False)[head:-1]:
                own = _CM_OWN.sub(renamed, line.removesuffix(",NOT PRINT."))
                if held and own == f"{registers.get((at, 'w0'))}=z x+input":
                    own = f"{registers[at, 'w0']}=z x+{held}"
                lines.append(re.sub(r"\bzero\b", "z", own))
            held = registers[at, "o"]
        return held

    return quotient_cells(read_at(rest, inputs, k), k, inputs, first)


def _cm_layout(program: str, width: int) -> str:
    """Narrow complete assignments; an even prefix preserves address parity."""
    if grid_width(program) <= width:
        return program
    compact = program.replace(" ", "").replace("x+", " x+")
    compact = compact.replace("NOTPRINT", "NOT PRINT")
    compact = compact.replace("DOPRINT", "DO PRINT")
    if grid_width(compact) <= width:
        return compact
    # Generated names exclude '_'.  Captured lineNumber addresses shift
    # together; two prefix lines keep the odd capture used by weighted sums.
    # Numbered constants cannot shift, including after a bijective rename.
    if "negativeOne" in compact and "x+lineNumber," not in compact:
        aliased = "_=z x+negativeOne,NOT PRINT.\n" + "z=z x+z,NOT PRINT.\n"
        aliased += compact.replace("negativeOne", "_")
        if grid_width(aliased) < grid_width(compact):
            compact = aliased
    if grid_width(compact) <= width:
        return compact
    # A bijective rename changes no lines, so captured addresses and parity stay.
    # Uppercase names other than A/D are absent from the generated cell decoder.
    registers = list(dict.fromkeys(re.findall(_CM_REGISTER, compact)))
    alphabet = "BCEFGHIJKLMNOPQRSTUVWXYZ"
    aliases = {
        name: alphabet[i] if i < len(alphabet) else f"B{i - len(alphabet)}"
        for i, name in enumerate(registers)
    }
    return re.sub(_CM_REGISTER, lambda match: aliases[match.group()], compact)


def _cm_orders(essential: list[int], *, expanded: bool) -> list[list[int]]:
    """Return the selector orders; width requests (``expanded``) add a rotation.

    A middle-rotated order for the default call saves 0.46% at n=8, under
    the 10% bar.
    """
    orders = [essential]
    if expanded and len(essential) >= 3:
        orders.append(essential[2:] + essential[:2])
    return orders


def _cm_constant_program(n: int, value: int, *, narrow: bool = False) -> str:
    """Read every input and print one constant."""
    if narrow:
        # Line-number constants retain the 27-column floor without negativeOne.
        lines = _cm_narrow_constants({value})
        lines += ["r=z x+input,NOT PRINT."] * n
        lines.append(f"out=z x+k{value},DO PRINT.")
        return "\n".join(lines)
    # All reads leave r in {0, 1}, so its next assignment takes the affine arm.
    lines = ["r=z x+input,NOT PRINT."] * n
    lines += [
        "a=negativeOne x+negativeOne,NOT PRINT.",
        "a=negativeOne x+z,NOT PRINT.",
        "b=z x+a,NOT PRINT.",
        "c=z x+a,NOT PRINT.",
        "b=a x+a,NOT PRINT.",
    ]
    # Signed halving keeps each precursor odd: m = 2b + d, -1 <= d <= 2.
    # The same accumulator can therefore double at every step, without copies.
    addends = []
    while value > 1:
        delta = -1 if value % 4 == 1 else 1 if value % 4 == 3 else 2 - value % 4
        addends.append({-1: "negativeOne", 0: "z", 1: "c", 2: "b"}[delta])
        value = (value - delta) // 2
    if not addends:
        lines.append(f"o=z x+{'a' if value else 'z'},DO PRINT.")
    for index, addend in enumerate(reversed(addends)):
        flag = "DO" if index == len(addends) - 1 else "NOT"
        lines.append(f"a=b x+{addend},{flag} PRINT.")
    return "\n".join(lines)


def _cm_narrow_choice(fitted: str, layouts: list[str]) -> str:
    """Choose the narrowest fallback, retaining the existing length tie-break."""
    return min(
        [fitted, *layouts],
        key=lambda code: (grid_width(code), len(code)),
    )


def _cm_chunk(table: str) -> int:
    """Choose a block size that bounds the number of stored addresses."""
    essential = len(table).bit_length() - 1
    if essential >= 16:
        return 1 << ((essential // 2).bit_length() - 1)
    if len(table) < 128:
        return _CM_CHUNK
    entry = exceptional_row(table)
    if entry is not None and entry[0] in (0, len(table) - 1):
        return 8
    return _CM_CHUNK


def _cm_affine_program(table: str, n: int) -> str | None:
    """Stream XOR through two registers, using only positive coefficients."""
    form = affine_form(table, n)
    if form is None or not any(form.coefficients):
        return None
    bias, coefficients = form.bias, form.coefficients
    lines = _cm_constants({_ASCII_ZERO})
    if bias:
        lines.append("a=z x+k1,NOT PRINT.")
    for selected in coefficients:
        lines.append("r=z x+input,NOT PRINT.")
        if selected:
            # (2a+1)(2r+1)+1 is 2/4/10. Halving then zeroing odd values
            # yields XOR's 0/1/0. r stays odd until its next input overwrite.
            lines += [
                "a=k2 x+k1,NOT PRINT.",
                "r=k2 x+k1,NOT PRINT.",
                "a=r x+k1,NOT PRINT.",
                "a=z x+z,NOT PRINT.",
                "a=z x+z,NOT PRINT.",
            ]
    lines.append("a=k1 x+k48,DO PRINT.")
    return "\n".join(lines)


def _cm_counted(lookup: SignedSum, n: int, essential: list[int]) -> str:
    """Return the program indexing ``A`` by the essential inputs' sum, if symmetric.

    Each essential input has its own register, 0 or 1, so ``w = k1 x + v``
    always multiplies and the last register is ``L + count`` for the line
    ``L`` captured in ``b``.  Line ``L + c`` writes ``A[L + c]`` where count
    ``c`` answers unlike count 0, and holds a read otherwise; the printing
    line turns the cell into its character (middle band at n=12:
    7,366 -> 1,050 chars).  Inputs that interchange only within classes
    share a weight ``k``, so ``w = k x + v`` adds it and ``count`` is one
    digit a class (:func:`signed_sums`).  A negative sum's line is above
    ``L``, and its weight ``k x + z`` of -1.
    """
    weight, least, counts = lookup
    low = counts[-least]
    names = {w: f"k{w}" if w > 0 else f"n{-w}" for w in weight}
    names[-1] = "negativeOne"
    lines = _cm_constants({_ASCII_ZERO + int(low), *(abs(w) for w in weight if w)})
    for w in sorted({w for w in weight if w < -1}):
        lines.append(f"n{-w}=z x+negativeOne,NOT PRINT.")
        lines.append(f"n{-w}=k{-w} x+z,NOT PRINT.")
    reads = [
        f"w{k}=z x+input,NOT PRINT." if k in essential else "r=z x+input,NOT PRINT."
        for k in range(n)
    ]
    for total, answer in enumerate(counts, least):
        if not total:
            lines.append("b=z x+lineNumber,NOT PRINT.")
        elif answer != low:
            lines.append("A[lineNumber]=z x+k1,NOT PRINT.")
        else:
            lines.append(reads.pop(0) if reads else "z=z x+z,NOT PRINT.")
    lines += reads
    lines.append(f"w{essential[0]}={names[weight[essential[0]]]} x+b,NOT PRINT.")
    lines += [
        f"w{later}={names[weight[later]]} x+w{earlier},NOT PRINT."
        for earlier, later in pairwise(essential)
    ]
    tail = f"negativeOne x+k{_ASCII_ZERO + 1}" if low == "1" else f"k1 x+k{_ASCII_ZERO}"
    lines.append(f"A[w{essential[-1]}]={tail},DO PRINT.")
    return "\n".join(lines)


class _CandidatePlan:
    """Share analysis and selector builds across layouts of one table."""

    def __init__(self, table: str, n: int) -> None:
        self.table = table
        self.n = n
        self.projections: dict[tuple[int, ...], str] = {}
        self.builds: dict[tuple[tuple[int, ...], bool, bool], str] = {}

    @cached_property
    def constant(self) -> str | None:
        return constant_output(self.table)

    @cached_property
    def affine(self) -> str | None:
        return _cm_affine_program(self.table, self.n)

    @cached_property
    def essential(self) -> list[int]:
        return essential_inputs(self.table, self.n)

    @cached_property
    def counted(self) -> list[str]:
        lookup = input_weights(self.table, self.n, essential=self.essential)
        symmetric = symmetric_outputs(lookup.table, len(self.essential))
        lookups = (
            signed_sums(lookup)
            if symmetric is None
            else [SignedSum(tuple(min(w, 1) for w in lookup.weights), 0, symmetric)]
        )
        return [_cm_counted(lookup, self.n, self.essential) for lookup in lookups]

    @cached_property
    def chunk(self) -> int:
        return _cm_chunk(self.project(self.essential))

    def project(self, order: list[int]) -> str:
        key = tuple(order)
        projected = self.projections.get(key)
        if projected is None:
            projected = read_at(self.table, order, self.n)
            self.projections[key] = projected
        return projected

    def build(self, order: list[int], *, narrow: bool, invert: bool) -> str:
        key = tuple(order), narrow, invert
        program = self.builds.get(key)
        if program is None:
            program = _cm_build(
                self.table,
                self.n,
                order,
                narrow=narrow,
                invert=invert,
                chunk=self.chunk,
                projected=self.project(order),
            )
            self.builds[key] = program
        return program


def _cm_candidates(
    truth_table: str,
    n: int,
    *,
    narrow: bool,
    expanded: bool,
    plan: _CandidatePlan | None = None,
) -> list[str]:
    """Return one constant/affine stream, otherwise the selector orders."""
    if plan is None:
        plan = _CandidatePlan(truth_table, n)
    if (constant := plan.constant) is not None:
        # Constant programs still need every read, even without evaluation.
        return [_cm_constant_program(n, _ASCII_ZERO + int(constant), narrow=narrow)]
    if (affine := plan.affine) is not None:
        return [affine, *plan.counted]
    builds = [
        plan.build(order, narrow=narrow, invert=invert)
        for order in _cm_orders(plan.essential, expanded=expanded)
        for invert in (False, True)
    ]
    return plan.counted + builds


def collatz_multiverse(truth_table: str, width: int | None = None) -> str:
    """Return a Collatz Multiverse program for ``truth_table`` (MSB first).

    ``width`` selects complete statements with fixed odd-index cells when needed.
    """
    return _program(
        _CandidatePlan(truth_table, _validate_truth_table(truth_table)), width
    )


def _program(plan: _CandidatePlan, width: int | None = None) -> str:
    table, n = plan.table, plan.n
    program = min(
        _cm_candidates(table, n, narrow=False, expanded=width is not None, plan=plan),
        key=len,
    )
    if plan.constant is None:
        program = min([program, *_cm_walks(table, n)], key=len)
        looped = min(_cm_loops(table, n), key=len, default=program)
        if width is None or grid_width(looped) <= width:
            program = min(program, looped, key=len)
    if width is None:
        # At eight inputs the lookup wins all ten families tried.
        if len(plan.essential) >= 9 and plan.constant is None and plan.affine is None:
            from esolangs.languages.collatz_multiverse.horner import horner_cells

            cells = horner_cells(plan.project(plan.essential), n, plan.essential)
            program = min(program, cells, key=len)
        # At four inputs the lookup wins every table.
        if len(plan.essential) >= 5 and plan.constant is None and plan.affine is None:
            from esolangs.languages.collatz_multiverse.quotients import quotient_cells

            cells = quotient_cells(plan.project(plan.essential), n, plan.essential)
            program = min(program, cells, key=len)
        splits = []
        for chain in split_chains(table, n):
            splits.append(_cm_split(chain))
            quotients = _cm_split_quotients(chain)
            if quotients is not None:
                splits.append(quotients)
        return min([program, *splits], key=len)
    fitted = _cm_layout(program, width)
    if grid_width(fitted) <= width:
        return fitted
    layouts = [
        _cm_layout(c, width)
        for c in _cm_candidates(table, n, narrow=True, expanded=True, plan=plan)
    ]
    return _cm_narrow_choice(fitted, layouts)


def _cm_layout_versions(program: str) -> tuple[str, ...]:
    """Return reachable original, compact, aliased and renamed spellings."""
    compact = _cm_layout(program, max(1, grid_width(program) - 1))
    aliased = _cm_layout(program, max(1, grid_width(compact) - 1))
    return program, compact, aliased, _cm_layout(program, 1)


def balance_collatz_multiverse(truth_table: str, default: str | None = None) -> str:
    """Return the best-balanced spelling of the wide and narrow builds."""
    n = _validate_truth_table(truth_table)
    plan = _CandidatePlan(truth_table, n)
    if default is None:
        default = _program(plan)
    wide = _program(plan, len(default))
    narrow = _cm_candidates(truth_table, n, narrow=True, expanded=True, plan=plan)
    # Each build's four spellings are the finite regimes the old sweep over
    # fit thresholds selected among; scoring them directly needs no width.
    candidates = [default]
    for program in [wide, *narrow]:
        candidates.extend(_cm_layout_versions(program))
    return min(candidates, key=balance_score)


def collatz_multiverse_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    if request.balance:
        return balance_collatz_multiverse(request.table)
    return collatz_multiverse(request.table, request.width)
