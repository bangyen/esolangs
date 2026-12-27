"""Markont template: the inputs are a price's digits, and a block a run answers.

``when(B<1)`` trades B once, at a 1 and the inputs' digits, so B's last price
picks the row.  The blocks ``B > t`` stand from the last run of equal answers
to the first; the first active one trades O at 1 or not, and halts by crossing
two MARKET orders (:func:`_priced`).

A larger table packs its rows (:func:`_packed`): ``BUY 213 A LIMIT 2`` rests
213 bids, so a decimal count holds the answers of ``2^q`` rows, bit r for row
r.  B picks the run and a sale's price one of its eight counts, which one block
halves r times.  :func:`_row_inputs` sets q; a run takes up to about 10^6 steps.
With four inputs or fewer left, all are slots and no block outlasts the run
(:func:`_halted`).

Inputs a weighted sum answers bid and sell their weights on one symbol
(:func:`_netted`).  A table few states answer races a walk, a block a state and
a block an input (:mod:`.walk`): n=12 two adjacent ones 3,036 -> 878 chars
(2026-12-26).

Size:
    n=4 parity: 350 chars; n=10 random 1847: 1,906 chars,
    n=12 random 1847: 6,435 chars.
"""

import re
from itertools import pairwise
from math import isqrt

from esolangs.generation.projection import (
    WeightedLookup,
    input_weights,
    readings,
    signed_lookups,
)
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.generation.wrap import balance_score
from esolangs.languages.markont.orders import INPUT, order, unread
from esolangs.languages.markont.walk import walk

#: Inputs picking one of a run's counts.  Each doubles the bids placed.
_SLOT_INPUTS = 3

#: Inputs :func:`_halted` reads as slots at most: a fifth makes prices of 6 digits.
_HALTED_SLOTS = 4

#: Rest one MARKET order and cross it.
_HALT = "BUY1O MARKET SELL1O MARKET"

#: Trade O at 1, then halt: the second BUY rests, and the block, still active,
#: starts over with a SELL that crosses it.
_ONE = order("SELL", "O", 1) + "BUY2O MARKET"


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
    """Return each construction's program."""
    n = len(truth_table).bit_length() - 1
    if len({*truth_table}) == 1:
        return [_priced(truth_table, 0, 0)]
    found = []
    for used in readings(truth_table, n):
        # An ignored input among the others is one more digit.
        first, last = used[0], used[-1] + 1
        table = truth_table[: 1 << n - first : 1 << n - last]
        found.append(_priced(table, first, n - last))
        found += [_packed(table, first, n - last, q) for q in _row_inputs(last - first)]
        found += [
            _halted(table, first, n - last, q)
            for q in _row_inputs(last - first)
            if 0 < last - first - q <= _HALTED_SLOTS
        ]
        found += [
            _netted(*sides)
            for signed in signed_lookups(input_weights(truth_table, n, essential=used))
            if (sides := _sided(signed)) is not None
        ]
        if (walked := walk(truth_table, n, used)) is not None:
            found.append(_spell(walked))
    return found


def _runs(table: str, size: int) -> list[tuple[int, str]]:
    """Return the chunks of ``size`` rows by place, one a run of equal ones."""
    chunks = [table[at : at + size] for at in range(0, len(table), size)]
    return [
        (at, chunk)
        for at, chunk in enumerate(chunks)
        if not at or chunk != chunks[at - 1]
    ]


def _selected(place: int, digits: int) -> str:
    """The header of a block for B at ``place`` or past it, a 1 before the digits."""
    return f"when(B>{int(f'{(1 << digits) + place:b}') - 1})"


def _priced(table: str, before: int, after: int) -> list[str | InputSlot]:
    """A block a run of equal answers, picked by B's price.

    The lowest run needs none if it answers 0, O's starting price, and another
    block names O.
    """
    digits = len(table).bit_length() - 1
    parts = ["when(B<1){", *unread(before), "BUY1B LIMIT1", *[INPUT] * digits]
    parts += [order("SELL", "B", 0), *unread(after), "}"]
    runs = _runs(table, 1)
    parts += [
        f"{_selected(at, digits)}{{{_ONE if answer == '1' else _HALT}}}"
        for at, answer in reversed(runs)
        if at or answer == "1" or len(runs) == 1
    ]
    return _spell(parts)


def _row_inputs(digits: int) -> set[int]:
    """The row inputs q a packed count races: the most with ``2^q <= n + 8``.

    That keeps a count below ``2^(n+8)`` and the steps linear.  Below that,
    also the most with ``2^q <= n + 7``, which differs only at eight digits:
    sixteen rows at n=8 are a quarter shorter on random tables, longer on some
    sparse ones.
    """
    return {min(digits, (digits + slack).bit_length() - 1) for slack in (7, 8)}


def _packed(table: str, before: int, after: int, q: int) -> list[str | InputSlot]:
    """Counts of ``2^q`` rows, picked by B's and a sale's price, halved to a bit.

    The chosen run's block bids its slots' counts on O, each slot at a higher
    price.  Init's SELL at the slot's digits absorbs every slot above the
    selected one, and a SELL at 2 the run's first bid, so O passes 1 whatever the
    table.  Each count is the difference from the slot below mod ``2^2^q``: the
    bids left add up to the selected slot's rows plus a multiple of that, which
    no bit read sees.

    O's block pops two bids a pass down to its bids at 1 and 0, so O ends at the
    count's parity, and leaves half as many on X.  X's first block copies them
    back and then pops one of X's bids at 11, which sets O off again.  Init
    rests as many of those as the row's number, ``2^i`` at a price ending in
    input i, so O halts at that bit when X comes to its bids at 10.
    """
    digits = len(table).bit_length() - 1
    slot = min(_SLOT_INPUTS, digits - q)
    parts: list[str | InputSlot] = ["when(B<1){", *unread(before), "BUY1B LIMIT1"]
    parts += [*[INPUT] * (digits - q - slot), order("SELL", "B", 0)]
    if slot:
        most = ((1 << slot) - 1) * ((1 << (1 << q)) - 1)
        parts += [f"SELL{most}O LIMIT", *[INPUT] * slot, "3"]
    parts += [order("SELL", "O", 2), order("BUY", "O", 1)]
    # A halving takes at most one bid at 0.
    parts.append(order("BUY", "O", 0, 1 << q))
    # O's and X's SELL at the price of the bids to come absorbs the first.
    parts += [order("SELL", "X", 12), order("BUY", "X", 10)]
    for i in reversed(range(q)):
        parts += [f"BUY{1 << i}X LIMIT1", INPUT]
    again = order("SELL", "X", 12) + order("BUY", "O", 1) + order("SELL", "O", 2)
    parts += [
        *unread(after),
        f"}}when(O>1){{{order('SELL', 'O', 0, 2)}{order('BUY', 'X', 12)}}}",
        f"when(X>11){{{order('SELL', 'X', 0)}{order('BUY', 'O', 2)}}}",
        f"when(X>10){{{again}}}",
        # O may have orders left to trade with.
        "when(X>9){BUY1X MARKET SELL1X MARKET}",
    ]
    for at, chunk in reversed(_runs(table, 1 << q + slot)):
        header = _selected(at, digits - q - slot)
        parts.append(f"{header}{{{_bids(chunk, slot)}}}")
    return _spell(parts)


def _halted(table: str, before: int, after: int, q: int) -> list[str | InputSlot]:
    """:func:`_packed` with every other input a slot, and no block left at the end.

    The bids go in the init block, ``when(X<1)``, last: the first halving
    trades X at 12, which turns it off.  Input bids rest at 11 or 1, the last
    one at 1, so X ends there with no block active, and the run ends without
    B, a header or a MARKET halt: random n=8 0.8985 (2026-12-27).
    """
    digits = len(table).bit_length() - 1
    slot = digits - q
    most = ((1 << slot) - 1) * ((1 << (1 << q)) - 1)
    again = order("SELL", "X", 12) + order("BUY", "O", 1) + order("SELL", "O", 2)
    parts: list[str | InputSlot] = [
        f"when(O>1){{{order('SELL', 'O', 0, 2)}{order('BUY', 'X', 12)}}}",
        f"when(X>11){{{order('SELL', 'X', 0)}{order('BUY', 'O', 2)}}}",
        f"when(X>10){{{again}}}",
        "when(X<1){",
        *unread(before),
        f"SELL{most}O LIMIT",
        *[INPUT] * slot,
        "3",
        order("SELL", "O", 2),
        order("BUY", "O", 1),
        order("BUY", "O", 0, 1 << q),
        order("SELL", "X", 12),
        order("BUY", "X", 1),
    ]
    for i in reversed(range(q)):
        parts += [f"BUY{1 << i}X LIMIT", INPUT, "1"]
    parts += [*unread(after), _bids(table, slot), "}"]
    return _spell(parts)


def _level(slot: int, width: int) -> int:
    """The least price above 1 that slots below ``slot`` absorb.

    Slot j's SELL rests at the digits of j and a 3.
    """
    return int(f"{slot - 1:0{width}b}3") if slot else 2


def _bids(chunk: str, width: int) -> str:
    """A run's bids: each slot's rows less those of the slot below."""
    size = len(chunk) >> width
    counts = [int(chunk[at : at + size][::-1], 2) for at in range(0, len(chunk), size)]
    bids = [
        ((rows - below) % (1 << size), _level(slot, width))
        for slot, (below, rows) in enumerate(pairwise([0, *counts]))
        if rows != below
    ] or [(0, 2)]
    # The SELL at 2 takes the first copy.
    bids[0] = bids[0][0] + 1, bids[0][1]
    return "".join(order("BUY", "O", price, count) for count, price in bids)


def _sided(
    signed: WeightedLookup,
) -> tuple[list[tuple[str, int]], list[int], list[bool], int] | None:
    """Return the runs of answers by count, and how each input counts.

    An input is a digit, so the ``k``-th least size of weight counts ``10^k``,
    ``k`` zeros after the digit (-1: ignored), and a negative weight sells.
    Last, what the sales take off the count.  None where two rows of unlike
    answers share a count, or once one would pass ``2^(n+7)``.
    """
    sizes = sorted({abs(weight) for weight in signed.weights if weight})
    places = {size: at for at, size in enumerate(sizes)}
    zeros = [places.get(abs(weight), -1) for weight in signed.weights]
    sold = [weight < 0 for weight in signed.weights]
    span = sum(10**k for k in zeros if k >= 0)
    if span >> (len(zeros) + 7):
        return None
    # A row's place among the answers, where a clear input may count.
    rows = {(0, 0)}
    for weight, k in zip(signed.weights, zeros, strict=True):
        if weight:
            zero = (0, abs(weight) * (weight < 0))
            one = (10**k * (-1 if weight < 0 else 1), weight * (weight > 0))
            rows = {
                (count + move, at + step)
                for count, at in rows
                for move, step in (zero, one)
            }
    answers: dict[int, str] = {}
    for count, at in sorted(rows):
        if answers.setdefault(count, signed.table[at]) != signed.table[at]:
            return None
    taken = -min(answers)
    starts: list[int] = []
    for count, bit in answers.items():
        if not starts or bit != answers[starts[-1]]:
            starts.append(count)
    edges = [*starts, max(answers) + 1]
    runs = [(answers[a], b - a) for a, b in pairwise(edges)]
    return runs, zeros, sold, taken


def _netted(
    runs: list[tuple[str, int]], zeros: list[int], sold: list[bool], taken: int
) -> list[str | InputSlot]:
    """Bid and sell the inputs' weights and answer by the bids left.

    All at the top price, the inputs' bids and sales cancel in any order over
    ``taken`` bids, the most sold.  Then the runs rest as bids below, run j at
    ``j + 1``, and a SELL one longer than the most the inputs leave ends in
    the count's run: the more bids left on top, the higher.  ``when(A>j)``,
    highest first, answers run j.
    """
    top = 10 ** len(str(len(runs))) - 1
    parts: list[str | InputSlot] = ["when(A<1){"]
    parts.append(order("BUY", "A", top, taken))
    for places, sells in zip(zeros, sold, strict=True):
        if places >= 0:
            side = "SELL" if sells else "BUY"
            parts += [side, INPUT, f"{'0' * places}A LIMIT{top}"]
        else:
            parts += unread(1)
    parts += [order("BUY", "A", j + 1, size) for j, (_, size) in enumerate(runs)]
    parts.append(order("SELL", "A", 1, sum(size for _, size in runs)) + "}")
    for j, (answer, _) in reversed([*enumerate(runs)]):
        if j or answer == "1":
            parts.append(f"when(A>{j}){{{_ONE if answer == '1' else _HALT}}}")
    return _spell(parts)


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
