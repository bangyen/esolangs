"""Circlefuck Boolean program generator: the table is deleted down to the answer.

Horner's rule folds the essential bits into base-128 index cells that delete
the entries before the named one; ``.`` prints the rest, or a constant's tail.
When the leading essential input's half is constant, that input instead
clears the digits on the constant side, landing on one leading entry, or
adds one past it: the half costs one entry.
One character an entry; a symmetric table counts its bits into one digit
over m + 1 entries for m essential inputs ([ablations.symmetric_count]).

Size:
    O(T) chars; n=10 random 1847: 1,541 chars, n=10 parity: 423 chars,
    n=16 and: 753 chars.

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

#: Bits an index digit carries: seven is the widest power of two a byte can
#: also count out (:func:`_deleter` plants that many in the digit below).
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


def _reads(n: int) -> str:
    """Normalize together, then slide clamped bits left into their bank cells."""
    # Batch setup loses 25..30 commands at n=1 and 5..15 at n=2.
    if n < 3:
        return _READ * n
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
        + ">[[-]<+>]" * n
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
    plain = _indexed(n, essential, table)
    half = len(table) // 2
    constant = constant_span_test(table)
    for side in range(2 if width >= 2 else 0):
        if constant(side * half, (side + 1) * half):
            rest = table[(1 - side) * half : (2 - side) * half]
            lead = (essential[0], side, table[side * half])
            plain = min(plain, _indexed(n, essential[1:], rest, lead=lead), key=len)
    if (
        2 <= width < 1 << _DIGIT_BITS
        and (symmetric := symmetric_outputs(table, width)) is not None
    ):
        return min(plain, _counted(n, set(essential), symmetric), key=len)
    return plain


def _indexed(
    n: int, essential: list[int], table: str, lead: tuple[int, int, str] | None = None
) -> str:
    """Delete up to the entry the essential bits index, then print it.

    With ``lead = (place, side, bit)``, the bit at ``place`` is not indexed:
    on ``side`` it clears the digits, landing on a leading ``bit`` entry, and
    otherwise it adds one, skipping that entry.  A constant half costs one
    entry, not 2**(width - 1).
    """
    width = len(essential)
    cells = max(1, -(-width // _DIGIT_BITS))
    prog = ["<[-]" * cells + ">" * cells]  # the index cells are the last cells
    prog.append(_reads(n))
    at = n
    for digit in range(cells):
        top = max(0, width - _DIGIT_BITS * (digit + 1))
        places = essential[top : width - _DIGIT_BITS * digit]
        prog.append("<" * (at - places[0]))
        for below, here in pairwise(places):
            gap = here - below
            prog.append(f"[-{'>' * gap}++{'<' * gap}]{'>' * gap}")
        at = places[-1]
        reach = at + cells - digit
        prog.append(f"[-{'<' * reach}+{'>' * reach}]")
    if lead is not None:
        prog.append(_lead(at, cells, *lead[:2], flag=essential[0]))
    prog.append("<" * (at + cells))
    prog.append(">".join(_deleter(digit) for digit in range(cells)))
    prog.append("<" * cells + ".@")
    # The tape is the program: the table is its tail, backwards past the
    # ``@``, so entry 0 abuts the index cells, which ``<`` reaches from cell 0
    # (the tape is a ring).  Only the table grows.
    if lead is not None:
        table = lead[2] + table
    prog.append(table[::-1])
    prog.append("0" * cells)
    return "".join(prog)


def _lead(at: int, cells: int, place: int, side: int, *, flag: int) -> str:
    """Return code from ``at`` back to ``at``: clear the digits or add one.

    ``flag`` is an indexed input's cell, empty once its bit is banked; the
    lead bit's own cell is consumed.
    """

    def go(src: int, dst: int) -> str:
        return ">" * (dst - src) if dst > src else "<" * (src - dst)

    digits = [-cells + d for d in range(cells)]  # digit 0 is the lowest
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
    return "".join([*prog, "<", _deleter(0), "<.@", table[::-1], "0"])


def _deleter(digit: int) -> str:
    """Spend digit ``digit``, deleting ``128**digit`` entries per unit.

    ``<}`` deletes the entry ahead of the digits and puts the digit back
    under the pointer, so one loop counts down and walks.  A higher digit
    plants a full low digit underneath and spends that.
    """
    if digit == 0:
        return "[-<}]"
    return f"[-<{'+' * (1 << _DIGIT_BITS)}{_deleter(digit - 1)}>]"


def circlefuck_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return circlefuck(request.table)
