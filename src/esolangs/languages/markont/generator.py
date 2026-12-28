"""Markont template: a bid on O where the answer changes, and a sale at the row.

``when(A<1)`` bids on O once at each row where the answer changes, at that
row's digits and a 0, then sells as many at the inputs' digits and a 1, which
takes every bid above the row.  The bids left are the changes up to the row,
and the answers alternate between them.  ``when(O>1)`` sells two a pass down to
bids at 1 and 0, so O ends at the parity of the bids left (:func:`_changes`).

From two inputs, a bid holds a run of rows (:func:`_residues`): the loop sells
``M`` a pass, a base and each of the last inputs' digit times its power of ten,
so those inputs pick a modulus, and O ends at 1 exactly when the bids left are
past a multiple of ``M`` by ``M`` less the one-bids or more.  A run is a number
with the residue its answers need under each modulus, and the bids rise from run
to run by the least step that reaches the next one.  Runs of four rise about 42.
Runs of eight have one more input, read in ``when(A<1)``, that adds 100 bids:
a modulus answers two rows, at the count and 100 past it, and the window holds
all four pairs.  They rise about 760 a run, where a third modulus input rose
about 7,300, since moduli a power of ten apart repeat their residues over about
``M^2 / 10^z``.  Every bid is a step, sold or popped, so they stop at
:data:`_MOST`.  Sixteen rows a bid, moduli near 20,001, rose about 10^8 a run
(2026-12-27).

The page runs "an arbitrary active 'when' block": the two blocks are never
active together.  ``when(A<1)`` trades O at 2 first and A at 1 last, so it turns
the other on and itself off; then O ends at 0 or 1, with no block active.  The
earlier routes chose among nested guards, ``when(B>t)``, and 18 of 140 rows at
n<=3 ended at both answers by the block chosen (2026-12-27).

Size:
    Worst ``T/4`` bids of ``n + 15`` chars or so: ``T log T``.  n=4 parity:
    244 chars; n=10 random 1847: 3,253 chars, n=12 random 1847: 13,504 chars.
"""

import re
from itertools import accumulate
from math import isqrt
from operator import sub

from esolangs.generation.projection import readings
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.generation.wrap import balance_score
from esolangs.languages.markont.orders import INPUT, order, unread

#: Each loop: its sale a pass before the inputs', the last inputs' powers of
#: ten, the one-bids under it, and the power of ten an input before them adds to
#: the count, if any.  Every pattern of answers has a number under each
#: (``test_every_run_has_a_number``), though moduli share factors.
_Loop = tuple[int, tuple[int, ...], int, int | None]
_EIGHT: _Loop | None = (26, (1, 0), 16, 2)
_FOUR: _Loop | None = (7, (1, 0), 5, None)
#: Bids the runs sell and pop, at most: a bid takes about 3.0 steps (1,267,552
#: for 418,900 at n=12), and tests/proofs/deep/execution.py stops a row at 10^7.
_MOST = 2_500_000


def _rows(
    base: int, powers: tuple[int, ...], shift: int | None
) -> list[tuple[int, int]]:
    """Each row's modulus and the bids its inputs add, inputs read MSB first."""
    q = len(powers)
    moduli = [
        base + sum(row >> q - 1 - i & 1 and 10**z for i, z in enumerate(powers))
        for row in range(1 << q)
    ]
    adds = [0] if shift is None else [0, 10**shift]
    return [(modulus, add) for add in adds for modulus in moduli]


def markont(truth_table: str) -> str:
    """Return a template whose final price of O answers ``truth_table``."""
    return _layout(truth_table).source


def _layout(truth_table: str, width: int = 0) -> TemplateLayout:
    """Lay the program out on lines of at most ``width`` chars (0: one line)."""
    return _wrap(_shortest(truth_table), width)


def _spell(parts: list[str | InputSlot]) -> list[str | InputSlot]:
    """Put a space between a word and a number that touch.

    The interpreter requires one; an input slot is a digit.
    """
    out: list[str | InputSlot] = []
    last = ""
    for part in parts:
        text = "0" if isinstance(part, InputSlot) else part
        if not text:
            continue
        if last.isalpha() != text[0].isalpha() and last.isalnum() and text[0].isalnum():
            out.append(" ")
        out.append(
            part
            if isinstance(part, InputSlot)
            else re.sub(r"(?<=[A-Za-z])(?=\d)|(?<=\d)(?=[A-Za-z])", " ", part)
        )
        last = text[-1]
    return out


def _wrap(parts: list[str | InputSlot], width: int) -> TemplateLayout:
    """Break lines only before ``when``, ``BUY``, ``SELL`` and ``}``.

    Each of those starts a token after one ends, so a newline there splits
    no token.  Headers are spaced, ``} when (A > 1) {``.  Once the breaks are
    chosen, a ``}`` ending a line moves to the ``when`` below it and the last
    one to its own line.  A line inside a block is indented one space and its
    leading ``BUY`` is padded to ``SELL``'s width: counted, the pad moves a
    ``}`` down.  All this costs 6.2% in side at the median (Balanced layouts,
    docs/limitations.md).
    """
    if not width:
        return layout_fragments(tuple(parts))
    atoms = [
        atom
        for part in parts
        for atom in (
            re.split(r"(?=when|BUY|SELL|\})", part) if isinstance(part, str) else [part]
        )
        if atom
    ]
    out: list[str | InputSlot] = []
    line = 0
    for at, token in enumerate(atoms):
        atom = token
        if isinstance(token, str) and token.startswith("when"):
            header = re.sub(r"when\((\w+)([<>])(\d+)\)", r"when (\1 \2 \3) ", token)
            atom = f" {header}" if at else header  # After the ``}`` before it.
        size = len(atom) if isinstance(atom, str) else 1
        # A literal's digits after an input stay with it.
        if (
            isinstance(atom, str)
            and atom.startswith((" when", "BUY", "SELL", "}"))
            and line > 1  # Not after a ``}`` that already opens its line.
            and line + size > width
        ):
            if isinstance(out[-1], str) and out[-1].endswith(" "):
                out[-1] = out[-1][:-1]
            if atom.startswith(" when"):
                # A block's ``}`` is the atom before the next ``when``.
                out[-1:] = ["\n", "}", atom]
            elif atom == "}":
                out += ["\n", atom]
            else:
                out += ["\n ", "BUY " + atom[3:] if atom.startswith("BUY") else atom]
            line = 0
        else:
            out.append(atom)
        line += size
    if line > 1:  # Unless the last ``}`` broke onto its own line already.
        out[-1:] = ["\n", "}"]
    return layout_fragments(tuple(out))


def _shortest(truth_table: str) -> list[str | InputSlot]:
    return min(_candidates(truth_table), key=_length)


def _candidates(truth_table: str) -> list[list[str | InputSlot]]:
    """Return the program for each reading of the inputs."""
    n = len(truth_table).bit_length() - 1
    if len({*truth_table}) == 1:
        return [_changes(truth_table[:1], 0, n)]
    found: list[list[str | InputSlot] | None] = []
    for used in readings(truth_table, n):
        # An ignored input among the others is one more digit.
        first, last = used[0], used[-1] + 1
        table = truth_table[: 1 << n - first : 1 << n - last]
        found.append(_changes(table, first, n - last))
        found += [
            _residues(table, first, n - last, *loop) for loop in (_EIGHT, _FOUR) if loop
        ]
    return [each for each in found if each]


def _changes(table: str, before: int, after: int) -> list[str | InputSlot]:
    """Bid at each change of answer, sell at the row, and pop the rest by twos.

    A change at row s bids at s's digits and a 0, under the sale at the row's
    digits and a 1 exactly when s is at most the row.  The bids at 2, 1 and 0
    come after the sale, which every row's price is over then.
    """
    digits = len(table).bit_length() - 1
    starts = [at for at in range(1, len(table)) if table[at] != table[at - 1]]
    # O at 2 turns when(O>1) on; the sale may move it, but never to 1 or 0.
    parts: list[str | InputSlot] = ["when(A<1){", order("BUY", "O", 2)]
    parts.append(order("SELL", "O", 0))
    parts += [order("BUY", "O", int(f"{at:0{digits}b}0")) for at in starts]
    parts += unread(before)
    if starts:
        parts += [f"SELL{len(starts)}O LIMIT", *[INPUT] * digits, "1"]
    else:
        parts += unread(digits)
    parts += unread(after)
    # A first answer of 1 is one change more.
    parts += [order("BUY", "O", 2)] * (table[0] == "1")
    parts += [order("BUY", "O", 1), order("BUY", "O", 0)]
    parts += [order("BUY", "A", 1), order("SELL", "A", 0), "}"]
    parts.append(f"when(O>1){{{order('SELL', 'O', 0, 2)}}}")
    return _spell(parts)


def _residues(
    table: str,
    before: int,
    after: int,
    base: int,
    powers: tuple[int, ...],
    ones: int,
    shift: int | None,
) -> list[str | InputSlot] | None:
    """A bid a run of rows, and a loop selling a modulus the inputs pick.

    Run k's bid rests at its digits and a 0 and is the step from run k - 1's
    number to k's; the sale at the inputs' digits and a 1 leaves the selected
    run's number, the sum of the steps up to it.  None under the run's inputs,
    or past :data:`_MOST`.
    """
    rows = _rows(base, powers, shift)
    digits = len(table).bit_length() - 1
    high, run = digits - (len(rows).bit_length() - 1), len(rows)
    if high < 0:
        return None
    numbers = list(
        accumulate(
            range(1, 1 << high),
            lambda count, k: _number(table[k * run : (k + 1) * run], count, rows, ones),
            initial=_number(table[:run], 0, rows, ones),
        )
    )
    if numbers[-1] > _MOST:
        return None
    parts: list[str | InputSlot] = ["when(A<1){", order("BUY", "O", 2)]
    parts.append(order("SELL", "O", 0))
    parts += [
        order("BUY", "O", int(f"{k:0{high}b}0"), step)
        for k, step in enumerate(map(sub, numbers[1:], numbers), 1)
        if step
    ]
    parts += unread(before)
    if sold := numbers[-1] - numbers[0]:
        parts += [f"SELL{sold}O LIMIT", *[INPUT] * high, "1"]
    else:
        parts += unread(high)
    if numbers[0]:
        parts.append(order("BUY", "O", 2, numbers[0]))
    if shift is not None:
        parts += ["BUY", INPUT, "0" * shift + "O LIMIT2"]
    # The loop's last pass sells at most M - 1 of these.
    parts += [order("BUY", "O", 1, ones), order("BUY", "O", 0, max(rows)[0])]
    parts += [order("BUY", "A", 1), order("SELL", "A", 0), "}"]
    parts.append(f"when(O>1){{SELL{base}O LIMIT0")
    for power in powers:
        parts += ["SELL", INPUT, "0" * power + "O LIMIT0"]
    return _spell([*parts, *unread(after), "}"])


def _number(answers: str, start: int, rows: list[tuple[int, int]], ones: int) -> int:
    """The least count from ``start`` the loop answers ``answers`` with.

    A row adds its bids to the count; O ends at 1 when ``r`` bids are left past
    a multiple of M and ``M - r`` is at most the one-bids, else at 0.  Each step
    moves to the next count one row allows, so no count in between is passed
    over.
    """
    count = start
    while True:
        moved = False
        for (modulus, add), answer in zip(rows, answers, strict=True):
            low, high = (
                (modulus - ones, modulus - 1)
                if answer == "1"
                else (0, modulus - ones - 1)
            )
            if (left := (count + add) % modulus) < low:
                count, moved = count + low - left, True
            elif left > high:
                count, moved = count + modulus - left + low, True
        if not moved:
            return count


def _length(parts: list[str | InputSlot]) -> int:
    return sum(map(len, parts))


def markont_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)


def markont_balance_request(request: BalanceRequest) -> TemplateLayout:
    """The squarest layout over the candidates and line widths."""
    best = request.template_source()
    score = balance_score(best.source)
    for parts in sorted(_candidates(request.table), key=_length):
        # A square of side s holds s rows of s / 2 characters.
        if 2 * _length(parts) > score[0] ** 2:
            break
        for width in range(
            16, max(16, min(score[0], isqrt(4 * _length(parts)) + 1)) + 1
        ):
            layout = _wrap(parts, width)
            if (found := balance_score(layout.source)) < score:
                best, score = layout, found
    return best
