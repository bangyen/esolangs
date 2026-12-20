"""Circlefuck Boolean program generator: the table is deleted down to the answer.

Horner's rule folds the essential bits into base-128 index cells that delete
the entries before the named one; ``.`` prints the rest, or a constant's tail.
When the leading essential input's half is constant, that input instead
clears the digits on the constant side, landing on one leading entry, or
adds one past it: the half costs one entry.  A constant quarter under the
two leading inputs costs one entry too: they bank whether they match its
sides, add their places above the rest's index, and clear it when both do.
One character an entry, holding four answers from eight inputs
([ablations.packed_entries]); a symmetric table counts its bits into one digit
over m + 1 entries for m essential inputs ([ablations.symmetric_count]).

Size:
    O(T) chars; n=10 random 1847: 770 chars, n=10 parity: 423 chars,
    n=16 and: 753 chars, n=16 constant first quarter: 13,312 chars.

Decisions:
    No entry can drop without clamping the index, and a literal deleted into
    by index has no subtrees to share.
"""

from itertools import pairwise

from esolangs.generation.helpers import _validate_truth_table, constant_span_test
from esolangs.generation.lookup import constant_output, symmetric_outputs
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

#: Bits an index digit carries at most: seven is the widest power of two a
#: byte can also count out (:func:`_deleter` plants that many in the digit
#: below).
_DIGIT_BITS = 7

#: One input: read, subtract ``"0"``, clamp to 0 or 1, bank.  The clamp is
#: load-bearing: an underfed ``,`` is a no-op, so the cell keeps the source
#: character and the index would delete past the table.
#:
#: The 48 is not spelled out: a 6-count loop subtracts 8 from the read cell
#: per pass (the scratch cell is cleared first -- the tape holds program
#: text, not zeros).  This ends exactly where the straight version did
#: (bit banked, scratch zero, pointer one right), at 40 source characters a read
#: instead of 69.
_READ = ",>[-]++++++[<-------->-]<[[-]>+<]>[-<+>]"

#: Inputs a packed entry answers for: ``"0"`` plus four answers is printable,
#: no bracket or backslash, and keeps its low bit through three halvings.
_PACKED_BITS = 2


def _unpack(cells: int) -> str:
    """Return code from cell -1, a number k, printing bit k of the entry.

    The entry is ``cells`` cells left of it, then come a parity, a flag and a
    half.  k + 1 passes each count the entry out, toggling the parity and
    carrying into the half, which becomes the next entry.
    """
    toggle = "[->>+<[->->+<<]>[-<+>]<<]"
    halve = f">[-]<{toggle}>>>[-<<<+>>>]"
    loop = "+[-" + "<" * cells + halve + ">" * (cells - 3) + "]"
    return loop + "<" * (cells - 2) + "++++++[-<++++++++>]<"


def _reads(n: int, flips: frozenset[int] = frozenset()) -> str:
    """Normalize together, then slide clamped bits left into their bank cells.

    An input in ``flips`` banks its complement: the bank cell starts at 1.
    """
    # Batch setup loses 25..30 commands at n=1 and 5..15 at n=2.
    if n < 3:
        flipped = _READ.replace("[[-]>+<]", ">+<[[-]>-<]")
        return "".join(flipped if i in flips else _READ for i in range(n))
    # Raw inputs occupy 1..n; one six-pass counter subtracts 48 from each.
    # Each clamp banks into the cleared preceding cell, freeing its own
    # cell for the next clamp. Only already executed source is overwritten.
    return (
        ">"
        + ",>" * n
        + "[-]++++++["
        + "<--------" * n
        + ">" * n
        + "-]"
        + "<" * (n + 1)
        + "[-]"
        + "".join("+>[[-]<->]" if i in flips else ">[[-]<+>]" for i in range(n))
    )


def circlefuck(truth_table: str) -> str:
    """Return a Circlefuck program computing ``truth_table`` (MSB first)."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        # Reads rewrite cell zero; the final < wraps to the literal after @.
        return "," * n + "<.@" + bit
    essential = essential_inputs(truth_table, n)
    width = len(essential)
    table = read_at(truth_table, essential, n)
    if (
        2 <= width < 1 << _DIGIT_BITS
        and (symmetric := symmetric_outputs(table, width)) is not None
    ):
        # Every symmetric table n=2..11 (8,184) counts shorter than the
        # indexed lookup, by 4 chars at n=2 growing to 1,135 at n=11.
        return _counted(n, set(essential), symmetric)
    plain = _indexed(n, essential, table)
    if width > _PACKED_BITS:
        plain = min(plain, _indexed(n, essential, table, packed=True), key=len)
    half = len(table) // 2
    constant = constant_span_test(table)
    for side in range(2 if width >= 2 else 0):
        if constant(side * half, (side + 1) * half):
            rest = table[(1 - side) * half : (2 - side) * half]
            lead = (essential[0], side, table[side * half])
            for packed in range(1 + (width > _PACKED_BITS + 1)):
                code = _indexed(n, essential[1:], rest, lead=lead, packed=packed > 0)
                plain = min(plain, code, key=len)
    if width >= 3 and not any(
        constant(side * half, (side + 1) * half) for side in range(2)
    ):
        for rows, quarter in _quarters(essential, table):
            for packed in range(1 + (width > _PACKED_BITS + 2)):
                code = _indexed(
                    n, essential[2:], rows, quarter=quarter, packed=packed > 0
                )
                plain = min(plain, code, key=len)
    return plain


def _quarters(
    essential: list[int], table: str
) -> list[tuple[str, tuple[int, int, int, int, str]]]:
    """Each constant quarter under the two leading essential inputs.

    Returns the other quarters' rows, ordered by whether each input matches
    the constant quarter's side, and ``(a, b, s, t, bit)`` for
    :func:`_quarter_lead`: the matching quarter would index last.
    """
    size = len(table) // 4
    constant = constant_span_test(table)
    found: list[tuple[str, tuple[int, int, int, int, str]]] = []
    for q in range(4):
        if constant(q * size, (q + 1) * size):
            s, t = divmod(q, 2)
            order = sorted(range(4), key=lambda k: (k >> 1 == s, k & 1 == t))
            rows = "".join(table[k * size : (k + 1) * size] for k in order[:3])
            found.append((rows, (essential[0], essential[1], s, t, table[q * size])))
    return found


def _indexed(
    n: int,
    essential: list[int],
    table: str,
    lead: tuple[int, int, str] | None = None,
    quarter: tuple[int, int, int, int, str] | None = None,
    *,
    packed: bool = False,
) -> str:
    """Delete up to the entry the essential bits index, then print it.

    ``packed`` stores four rows an entry and leaves the last two bits, as a
    number, in cell -1 for :func:`_unpack`.

    With ``lead = (place, side, bit)``, the bit at ``place`` is not indexed:
    on ``side`` it clears the digits, landing on a leading ``bit`` entry, and
    otherwise it adds one, skipping that entry.  A constant half costs one
    entry, not 2**(width - 1).
    """
    suffix = essential[-_PACKED_BITS:] if packed else []
    essential = essential[: len(essential) - len(suffix)]
    width = len(essential)
    full = width + 2 * (quarter is not None)
    cells = max(1, -(-full // _DIGIT_BITS))
    # Unpacking needs three cells between the entry and the suffix's.
    spare = max(cells, 3) + 1 - cells if packed else 0
    # Even digits: a carry plants 2**bits, so the narrowest digits that keep
    # the cell count win (n=8 random 701 chars to 595).
    bits = -(-full // cells)
    # The index cells are the last cells, before the spare ones.
    prog = ["<[-]" * (cells + spare) + ">" * (cells + spare)]
    flips: frozenset[int] = frozenset()
    if quarter is not None:
        a, b, s, t, _ = quarter
        flips = frozenset(place for place, side in ((a, s), (b, t)) if side == 0)
    prog.append(_reads(n, flips))
    at = n
    groups = [(suffix, 1)]
    for digit in range(cells):
        top = max(0, width - bits * (digit + 1))
        # The quarter's own bits may fill the top digit alone.
        places = essential[top : width - bits * digit]
        groups.append((places, cells + spare - digit))
    for places, cell in groups:
        if not places:
            continue
        prog.append("<" * (at - places[0]))
        for below, here in pairwise(places):
            gap = here - below
            prog.append(f"[-{'>' * gap}++{'<' * gap}]{'>' * gap}")
        at = places[-1]
        reach = at + cell
        prog.append(f"[-{'<' * reach}+{'>' * reach}]")
    if lead is not None:
        prog.append(_lead(at, cells, spare, *lead[:2], flag=essential[0]))
    if quarter is not None:
        prog.append(
            _quarter_lead(
                at, cells, spare, *quarter[:2], width, bits, flag=essential[0]
            )
        )
    prog.append("<" * (at + cells + spare))
    prog.append(">".join(_deleter(digit, bits) for digit in range(cells)))
    if packed:
        prog.append(">" * spare + _unpack(cells + spare) + ".@")
    else:
        prog.append("<" * cells + ".@")
    # The tape is the program: the table is its tail, backwards past the
    # ``@``, so entry 0 abuts the index cells, which ``<`` reaches from cell 0
    # (the tape is a ring).  Only the table grows.
    fold = lead[2] if lead else quarter[4] if quarter else ""
    if packed:
        # Row r of an entry is bit r, so reading backwards spells it in binary.
        size = 1 << _PACKED_BITS
        rows = [table[at : at + size][::-1] for at in range(0, len(table), size)]
        table = "".join(
            chr(48 + int(row, 2)) for row in [fold * size] * bool(fold) + rows
        )
        fold = ""
    prog.append((fold + table)[::-1])
    prog.append("0" * (cells + spare))
    return "".join(prog)


def _lead(at: int, cells: int, spare: int, place: int, side: int, *, flag: int) -> str:
    """Return code from ``at`` back to ``at``: clear the digits or add one.

    ``flag`` is an indexed input's cell, empty once its bit is banked; the
    lead bit's own cell is consumed.
    """

    def go(src: int, dst: int) -> str:
        return ">" * (dst - src) if dst > src else "<" * (src - dst)

    digits = [d - cells - spare for d in range(cells)]  # digit 0 is the lowest
    clear = "".join(go(flag, d) + "[-]" + go(d, flag) for d in digits)
    bump = go(flag, digits[0]) + "+" + go(digits[0], flag)
    # The lead bit selects ``1 - side`` when set.
    on_set, on_clear = (bump, clear) if side == 0 else (clear, bump)
    return (
        go(at, flag)
        + "+"
        + go(flag, place)
        + "[-"
        + go(place, flag)
        + "-"
        + on_set
        + go(flag, place)
        + "]"
        + go(place, flag)
        + "[-"
        + on_clear
        + "]"
        + go(flag, at)
    )


def _quarter_lead(
    at: int, cells: int, spare: int, a: int, b: int, rest: int, bits: int, *, flag: int
) -> str:
    """Return code from ``at`` back to ``at`` placing banked bits ``a``, ``b``.

    They sit above the ``rest`` indexed bits, so ``a`` adds ``2**(rest+1)``
    and ``b`` adds ``2**rest``; both set clears the digits instead, landing
    on the leading constant entry, and otherwise ``flag`` adds one past it.
    """

    def go(src: int, dst: int) -> str:
        return ">" * (dst - src) if dst > src else "<" * (src - dst)

    digits = [d - cells - spare for d in range(cells)]  # digit 0 is the lowest

    def add(bit: int) -> str:
        digit, power = divmod(bit, bits)
        return go(flag, digits[digit]) + "+" * (1 << power) + go(digits[digit], flag)

    clear = "".join(go(flag, d) + "[-]" + go(d, flag) for d in digits)
    both = go(flag, b) + "[-" + go(b, flag) + "-" + clear + go(flag, b) + "]"
    return (
        go(at, flag)
        + "+"
        + go(flag, a)
        + "[-"
        + go(a, flag)
        + add(rest + 1)
        + both
        + go(b, a)
        + "]"
        + go(a, b)
        + "[-"
        + go(b, flag)
        + add(rest)
        + go(flag, b)
        + "]"
        + go(b, flag)
        + "[-"
        + go(flag, digits[0])
        + "+"
        + go(digits[0], flag)
        + "]"
        + go(flag, at)
    )


def _counted(n: int, essential: set[int], table: str) -> str:
    """Count the essential bits into one digit and delete that many entries.

    A symmetric table has m + 1 count entries for m essential inputs
    ([ablations.symmetric_count]); each bit walks to the trailing cell -1.
    """
    prog = ["<[-]>", _reads(n)]
    prog.extend(
        "<" + (f"[-{'<' * (i + 1)}+{'>' * (i + 1)}]" if i in essential else "")
        for i in reversed(range(n))
    )
    return "".join([*prog, "<", _deleter(0, _DIGIT_BITS), "<.@", table[::-1], "0"])


def _deleter(digit: int, bits: int) -> str:
    """Spend digit ``digit``, deleting ``2**(bits*digit)`` entries per unit.

    ``<}`` deletes the entry ahead of the digits and puts the digit back
    under the pointer, so one loop counts down and walks.  A higher digit
    plants a full low digit underneath and spends that.
    """
    if digit == 0:
        return "[-<}]"
    return f"[-<{'+' * (1 << bits)}{_deleter(digit - 1, bits)}>]"


def circlefuck_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return circlefuck(request.table)
