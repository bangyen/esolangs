"""Markont template: rows packed in an order's count, unpacked by popping bids.

``BUY 213 A LIMIT 2`` rests 213 bids, so a decimal count holds the answers of
``2^q`` rows, bit r for row r.  The inputs are the digits of three literals:
the price of B (the run), the price of a SELL resting on A (the slot) and the
price of C (the row).

A's first block is init, active while A is below 1.  It sets A to ``high``,
above every later price, and O to 2.  One block ``B > t`` a run of equal
chunks then bids its slots' counts on A, each slot at a higher price.  Init's
SELL absorbs every slot above the selected one, and a SELL at 2 the run's
first copy, so A falls below ``high`` whatever the table.  Each count is the
difference from the slot below mod ``2^2^q``: the bids left add up to the
selected slot's rows plus a multiple of that, which no bit read sees.

That fall activates C.  Row r's block pops ``2^r`` bids and leaves one on O
until A's last bid, at 1, sells: ``floor(v / 2^r) + 1`` passes.  O holds one
bid more, so popping two at a time down to its bids at 1 and 0 ends at the
passes' parity, bit r.  O below 2 crosses two MARKET orders, which halts.

The first active block runs, so blocks stand in reverse order of use.

Where the table is two halves xored, two such runs go in turn on their own
symbols, the first one's answer picking the second's slot (:func:`_chained`).

A table symmetric in its essential inputs races a counted book
(:func:`_counted`), as does one with inputs it cannot tell apart, a decimal
place a class ([ablations.class_weights]): each input is a bid's count, and
the bids buy up through
one SELL a run of equal outputs by one-count.  Where some count down, bids and
sales cancel first (:func:`_netted`).

A table few states answer races a walk, a block a state and a block an input
(:mod:`.walk`): n=12 two adjacent ones 878 chars against 2,990.  It may read
two numbers' bits in step: a & b nonzero on six bits each, 4,104 -> 939.

Size:
    n=4 parity: 341 chars; n=10 random 1847: 2,575 chars,
    n=12 random 1847: 7,054 chars.  A counted book is at most 17 chars an
    essential input and 64 a run of equal outputs.
"""

import re
from collections.abc import Iterator
from itertools import groupby, islice, pairwise
from math import isqrt

from esolangs.generation.projection import (
    WeightedLookup,
    counted_lookup,
    essential_inputs,
    input_weights,
    named_orders,
    read_at,
    signed_lookups,
    split_tables,
)
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.generation.wrap import balance_score
from esolangs.languages.markont.orders import INPUT, order, unread
from esolangs.languages.markont.walk import walk

#: Most inputs picking a slot.  Each doubles the bids placed; a fourth saves
#: 2% at n=7 and 0.6% at n=16.
_SLOT_INPUTS = 3


_HALT = "BUY1O MARKET SELL1O MARKET"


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
    """Return each construction's shortest, over rows a count and slots a run."""
    n = len(truth_table).bit_length() - 1
    used = essential_inputs(truth_table, n)
    if not used:
        answer = order("BUY", "O", 1) + order("SELL", "O", 1)
        body = answer if truth_table[0] == "1" else _HALT
        return [_spell(["when(O<1){", *unread(range(n)), body + "}"])]
    rows = (
        _parts(truth_table, n, *spans)
        for row in range(1, _most_rows(n) + 1)
        for slot in range(_SLOT_INPUTS + 1)
        if (spans := _spans(used, row, slot))
    )
    found = [min(rows, key=_length)]
    projected = input_weights(truth_table, n)
    # A lone essential input is its own count.
    classed = projected if len(used) == 1 else counted_lookup(projected)
    if classed is not None and (book := _placed(classed)) is not None:
        found.append(_counted(*book))
    found += [
        _netted(*sides)
        for signed in signed_lookups(projected)
        # One with nothing sold is a counted book.
        if min(signed.weights) < 0 and (sides := _sided(signed)) is not None
    ]
    # As given and, for two numbers, with the halves in step.
    found += [
        _spell(walked)
        for steps in islice(named_orders(range(len(used))), 2 - len(used) % 2)
        if (walked := walk(truth_table, n, used, list(steps))) is not None
    ]
    if split := min(_splits(truth_table, n), key=_length, default=None):
        found.append(split)
    return found


def _placed(classed: WeightedLookup) -> tuple[list[tuple[str, int]], list[int]] | None:
    """Return the runs of answers by count and each input's zeros, or None.

    An input is a digit, so a class weighs a power of ten: the least past the
    sums below it.  A count no row reaches joins the run below it.  None once
    a count would pass :func:`_most_rows`' ``2^(n+7)``.
    """
    spans = sorted({*classed.weights} - {0})
    ends = [*spans[1:], len(classed.table)]
    sums, zeros = [0], {0: -1}
    for span, end in zip(spans, ends, strict=True):
        zeros[span] = len(str(sums[-1])) if span > 1 else 0
        weight = 10 ** zeros[span]
        sums = [k * weight + low for k in range(end // span) for low in sums]
    if sums[-1] >> (len(classed.weights) + 7):
        return None
    starts = [
        k
        for k, bit in enumerate(classed.table)
        if k == 0 or bit != classed.table[k - 1]
    ]
    edges = [*(sums[k] for k in starts), sums[-1] + 1]
    runs = [
        (classed.table[k], b - a)
        for k, (a, b) in zip(starts, pairwise(edges), strict=True)
    ]
    return runs, [zeros[weight] for weight in classed.weights]


#: Trade O at 1, then halt: the second BUY rests, and the block, still active,
#: starts over with a SELL that crosses it.
_ONE = order("SELL", "O", 1) + "BUY2O MARKET"


def _sided(
    signed: WeightedLookup,
) -> tuple[list[tuple[str, int]], list[int], list[bool], int] | None:
    """:func:`_placed` with ``k`` zeros for the ``k``-th least size of weight.

    Also each input's side, a negative weight selling, and what the sales take
    off the count.  None where two rows of unlike answers share a count.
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


def _counted(
    runs: list[tuple[str, int]],
    zeros: list[int],
) -> list[str | InputSlot]:
    """Sell A up through the ``runs`` of equal answers, a bid an input.

    Init rests one SELL a run, run j at price ``j + 1`` with the run's
    length as its count.  A constant BUY and one per essential input, the
    digit and its class's zeros its count, each cross the lowest SELL left,
    so A's last trade price is one more than the index of the run holding the
    count.
    ``when(A>j)``, highest first, answers run j and halts; the lowest run
    needs no block when it answers 0, O's starting price.
    """
    top = 10 ** len(str(len(runs))) - 1
    parts: list[str | InputSlot] = ["when(A<1){"]
    parts += [order("SELL", "A", j + 1, size) for j, (_, size) in enumerate(runs)]
    parts.append(order("BUY", "A", top))
    for places in zeros:
        if places >= 0:
            parts += ["BUY", INPUT, f"{'0' * places}A LIMIT{top}"]
        else:
            parts += unread(range(1))
    parts.append("}")
    return _spell(parts + _answers(runs))


def _netted(
    runs: list[tuple[str, int]], zeros: list[int], sold: list[bool], taken: int
) -> list[str | InputSlot]:
    """:func:`_counted` where the inputs ``sold`` count down.

    All at the top price, the inputs' bids and sales cancel in any order over
    ``taken`` bids, the most sold.  Then the runs rest as bids below, run j at
    ``j + 1``, and a SELL one longer than the most the inputs leave ends in
    the count's run: the more bids left on top, the higher.
    """
    top = 10 ** len(str(len(runs))) - 1
    parts: list[str | InputSlot] = ["when(A<1){"]
    parts.append(order("BUY", "A", top, taken))
    for places, sells in zip(zeros, sold, strict=True):
        if places >= 0:
            side = "SELL" if sells else "BUY"
            parts += [side, INPUT, f"{'0' * places}A LIMIT{top}"]
        else:
            parts += unread(range(1))
    parts += [order("BUY", "A", j + 1, size) for j, (_, size) in enumerate(runs)]
    parts.append(order("SELL", "A", 1, sum(size for _, size in runs)) + "}")
    return _spell(parts + _answers(runs))


def _answers(runs: list[tuple[str, int]]) -> list[str | InputSlot]:
    """The blocks answering A's last price, one past its run's index."""
    parts: list[str | InputSlot] = []
    for j in reversed(range(len(runs))):
        if j or runs[j][0] == "1":
            body = _ONE if runs[j][0] == "1" else _HALT
            parts.append(f"when(A>{j}){{{body}}}")
    return parts


def _most_rows(n: int) -> int:
    """The most row inputs q: ``2^q <= n + 7``.

    A count stays below ``2^(n+7)``, so the steps stay linear: sixteen rows
    (q=4) win on every random table from n=9 (7% there, 37% at n=12) and on
    none below, for up to about 10^6 steps a run.
    """
    return (n + 7).bit_length() - 1


def _length(parts: list[str | InputSlot]) -> int:
    return sum(map(len, parts))


def _spans(used: list[int], row: int, slot: int) -> tuple[range, range, range] | None:
    """Split the inputs into the run's, the slot's and the row's.

    A literal's digits are neighbouring inputs, so an ignored one is dropped
    between two spans and read as an essential one within.
    """
    end = used[-1] + 1
    spans = []
    for size in (row, slot):
        if end - size < used[0]:
            return None
        spans.append(range(end - size, end))
        end -= size
        while end > used[0] and end - 1 not in used:
            end -= 1
    return range(used[0], end), spans[1], spans[0]


def _level(slot: int, width: int) -> int:
    """The least price above 1 that slots below ``slot`` absorb.

    Slot j's SELL rests at the digits of j and a 3.
    """
    return int(f"{slot - 1:0{width}b}3") if slot else 2


def _bids(chunk: str, slots: int) -> list[tuple[int, int]]:
    """A run's bids as ``(slot, count)``: the rows, each less the slot below."""
    size = len(chunk) // slots
    modulus = 1 << size
    bids = []
    below = 0
    for slot in range(slots):
        rows = int(chunk[slot * size : (slot + 1) * size][::-1], 2)
        if rows != below:
            bids.append((slot, (rows - below) % modulus))
        below = rows
    # The SELL at 2 takes the first copy.
    (slot, count), *rest = bids or [(0, 0)]
    return [(slot, count + 1), *rest]


def _high(slots: range) -> int:
    """A price above every slot's, of as many digits as the top one."""
    return int(10 ** len(str(_level((1 << len(slots)) - 1, len(slots)))) - 1)


def _opening(a: str, o: str, high: int) -> str:
    """Init's fixed orders: ``a`` goes to ``high`` and ``o`` to 2."""
    return (
        f"{order('BUY', a, 1)}{order('BUY', a, high)}"
        f"{order('SELL', a, 0)}{order('SELL', a, 2)}"
        f"{order('BUY', o, 0)}{order('BUY', o, 1)}"
        f"{order('BUY', o, 2, 2)}{order('SELL', o, 0)}"
    )


def _passes(a: str, c: str, o: str, row: range, high: int) -> str:
    """The blocks popping ``a``'s bids by the row on ``c`` and ``o``'s by twos."""
    parts = [f"when({a}<2){{{order('SELL', o, 0, 2)}}}"]
    for r in reversed(range(1 << len(row))):
        above = int(f"1{r - 1:0{len(row)}b}") if r else 0
        body = order("SELL", a, 0, 1 << r) + order("BUY", o, 2)
        parts.append(f"when({c}>{above}){{{body}}}")
    parts.append(f"when({a}<{high}){{{order('SELL', c, 1)}}}")
    return "".join(parts)


def _runs(table: str, slot: range, row: range) -> list[tuple[int, int, str]]:
    """Each run of equal chunks as its first, its end and its bids' body on A."""
    chunk = 1 << len(slot) + len(row)
    chunks = (table[at : at + chunk] for at in range(0, len(table), chunk))
    out = []
    start = 0
    for answers, equal in groupby(chunks):
        bids = [
            (_level(i, len(slot)), count) for i, count in _bids(answers, 1 << len(slot))
        ]
        end = start + len(list(equal))
        out.append((start, end, bids))
        start = end
    return [
        (start, end, "".join(order("BUY", "{a}", at, count) for at, count in bids))
        for start, end, bids in out
    ]


def _parts(
    truth_table: str, n: int, run: range, slot: range, row: range
) -> list[str | InputSlot]:
    table = read_at(truth_table, [*run, *slot, *row], n)
    high = _high(slot)
    parts: list[str | InputSlot] = [
        f"when(A<1){{{_opening('A', 'O', high)}",
        *unread(range(run.start)),
    ]
    if run:
        parts += ["BUY1B LIMIT", *[INPUT] * len(run), order("SELL", "B", 0)]
    parts += unread(range(run.stop, slot.start))
    if slot:
        most = ((1 << len(slot)) - 1) * ((1 << (1 << len(row))) - 1)
        parts += [f"SELL{most}A LIMIT", *[INPUT] * len(slot), "3"]
    parts += unread(range(slot.stop, row.start))
    parts += ["BUY1C LIMIT1", *[INPUT] * len(row)]
    parts += unread(range(row.stop, n))
    parts.append(f"}}when(O<2){{{_HALT}}}")
    parts.append(_passes("A", "C", "O", row, high))
    blocks = []
    for start, end, body in _runs(table, slot, row):
        # B's price is the run's digits read in base ten.
        test = f"B>{start - 1:b}" if start else f"B<{int(f'{end - 1:b}') + 1}"
        blocks.append(f"when({test}){{{body.format(a='A')}}}")
    return _spell([*parts, *reversed(blocks)])


def _chained(
    first: str, m: int, second: str, k2: int, q1: int, s1: int, q2: int
) -> list[str | InputSlot] | None:
    """Return two counted rows run in turn, or None where a span does not fit.

    The first table's run takes ``q1`` row and ``s1`` slot inputs and leaves
    its answer on P.  The second's input 0, the bit, is its one slot: init
    rests the other inputs' literals on E and F, unsold, and holds D and O at
    9, above every block there.  P at 0 or 1 then runs the second's init with
    the slot's price written for that bit, in place of the halt, and leaves P
    at 9.
    """
    used1, used2 = essential_inputs(first, m), essential_inputs(second, k2)
    if not used1 or used2[0] != 0 or (spans := _spans(used1, q1, s1)) is None:
        return None
    end = used2[-1] + 1
    if end - q2 < 1:
        return None
    run, slot, row = spans
    bit, rows = range(1), range(end - q2, end)
    later = range(1, rows.start)
    high1, high2 = _high(slot), _high(bit)
    table1 = read_at(first, [*run, *slot, *row], m)
    table2 = read_at(second, [*later, *bit, *rows], k2)

    parts: list[str | InputSlot] = [
        f"when(A<1){{{_opening('A', 'P', high1)}",
        *unread(range(run.start)),
    ]
    if run:
        parts += ["BUY1B LIMIT", *[INPUT] * len(run), order("SELL", "B", 0)]
    parts += unread(range(run.stop, slot.start))
    if slot:
        most = ((1 << len(slot)) - 1) * ((1 << (1 << len(row))) - 1)
        parts += [f"SELL{most}A LIMIT", *[INPUT] * len(slot), "3"]
    parts += unread(range(slot.stop, row.start))
    parts += ["BUY1C LIMIT1", *[INPUT] * len(row)]
    parts += unread(range(row.stop, m))
    for symbol in "DO":
        parts.append(order("BUY", symbol, 9) + order("SELL", symbol, 0))
    # A leading 1 puts E's price over 0, which only the join's sale sets.
    parts += ["BUY1E LIMIT1", *[INPUT] * len(later)]
    parts += ["BUY1F LIMIT1", *[INPUT] * len(rows)]
    parts += unread(range(rows.stop - 1, k2 - 1))
    parts.append("}")

    most = (1 << (1 << len(rows))) - 1
    for price in (1, 2):
        join = _opening("D", "O", high2) + order("SELL", "E", 0)
        join += order("SELL", "D", int(f"{price - 1}3"), most)
        join += order("BUY", "P", 9) + order("SELL", "P", 0)
        parts.append(f"when(P<{price}){{{join}}}")

    def blocks(table: str, a: str, b: str, slot: range, row: range, base: int) -> str:
        out = []
        for start, end, body in _runs(table, slot, row):
            if base:
                test = f"{b}>{base + int(f'{start - 1:b}') if start else 0}"
            else:
                test = (
                    f"{b}>{start - 1:b}" if start else f"{b}<{int(f'{end - 1:b}') + 1}"
                )
            out.append(f"when({test}){{{body.format(a=a)}}}")
        return "".join(reversed(out))

    parts.append(f"when(O<2){{{_HALT}}}")
    parts.append(_passes("D", "F", "O", rows, high2))
    parts.append(blocks(table2, "D", "E", bit, rows, 10 ** len(later)))
    parts.append(_passes("A", "C", "P", row, high1))
    parts.append(blocks(table1, "A", "B", slot, row, 0))
    return _spell(parts)


def _splits(truth_table: str, n: int) -> Iterator[list[str | InputSlot]]:
    """Yield :func:`_chained` over the splits and their spans."""
    for m, first, second in split_tables(truth_table, n):
        k2 = n - m + 1
        for q1 in range(1, _most_rows(m) + 1):
            for s1 in range(_SLOT_INPUTS + 1):
                for q2 in range(1, _most_rows(k2) + 1):
                    parts = _chained(first, m, second, k2, q1, s1, q2)
                    if parts is not None:
                        yield parts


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
