"""Markont template: a bid on O where the answer changes, and a sale at the row.

``when(O<2)`` bids on O once at each row where the answer changes, at that
row's digits and a 0, then sells as many at the inputs' digits and a 1, which
takes every bid above the row.  The bids left are the changes up to the row,
and the answers alternate between them.  ``when(O>1)`` sells two a pass down to
bids at 1 and 0, so O ends at the parity of the bids left (:func:`_changes`).
The sale's copies that took no bid rest as asks, one a bid left; asks above
every row's price make them as many, and the loop buys two at market as it
sells two, so the book ends empty at 0, or at 1 on a bid at 0 and an ask.

Then ``when(O<2)`` runs again.  Its head, a buy at the top, sales at 1 and 0
and a market buy, empties either book and leaves O at its answer; on the
empty book at the start it is a no-op at 0.  Then ``BUY 1 A LIMIT 0`` halts
on the market ask the first run's tail rests on A, so every row ends on one
book and one A, and only O's price differs (two final dumps, 2026-12-30).

The page runs "an arbitrary active 'when' block": the two blocks are never
active together, since one tests O below 2 and the other above 1.  The first
run trades O at 2 and ends above 1.  A constant table bids at no change and
sells nothing at the row, so it ends on the same book, and O is named first
on every table: one final dump an answer across tables (2026-12-30).  The
earlier routes chose among nested guards, ``when(B>t)``, and 18 of 140
rows at n<=3 ended at both answers by the block chosen (2026-12-27).

Raced with it a reading, the shorter kept: pair runs (:func:`_pairs`), a
count a run of two rows, read mod 4 with the last input adding one, bid
only where it moves; 0.764 of this alone over the 12 tables, 0.72 at n=12
random (2026-12-31).  A bid a run of four or eight rows, read by a loop
selling a modulus the last inputs pick, was 0.54 of the changes route at
n=12 random; it left the bids past the modulus in a count the row set, not
the answer, so two rows with one answer ended on two books, and it went
(2026-12-29).

Size:
    Worst ``T`` bids of ``n + 15`` chars or so: ``T log T``.  n=4 parity:
    393 chars; n=10 random 1847: 9,764 chars, n=12 random 1847: 40,363 chars.
"""

import re
from itertools import pairwise
from math import isqrt

from esolangs.generation.projection import readings
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.generation.wrap import balance_score
from esolangs.languages.markont.orders import INPUT, order, unread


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
    found: list[list[str | InputSlot]] = []
    for used in readings(truth_table, n):
        # An ignored input among the others is one more digit.
        first, last = used[0], used[-1] + 1
        table = truth_table[: 1 << n - first : 1 << n - last]
        found += [_changes(table, first, n - last), _pairs(table, first, n - last)]
    return found


def _changes(table: str, before: int, after: int) -> list[str | InputSlot]:
    """Bid at each change of answer, sell at the row, pop the rest by twos, clean up.

    A change at row s bids at s's digits and a 0, under the sale at the row's
    digits and a 1 exactly when s is at most the row.  The bids at 2, 1 and 0
    come after the sale, which every row's price is over then.

    The sale's copies that take no bid rest, one for each bid left, at the row's
    price: asks at ``top = 2 * 10**digits``, above every row's, make the asks as
    many as the bids, and each pass buys two at market, the lowest asks, as it
    sells two, so O ends at 0 with no order, or at 1 with the bid at 0 and one
    ask at ``top``, whatever the row.  The block's head then takes the ask at
    ``top``, rests an ask at 1, takes the bid at 0 and buys the ask at 1: both
    books empty, O at 1; from the empty book its sale at 0 rests and the buy
    takes it, O at 0.  No head of three or fewer orders does both (all from
    BUY or SELL, 1 or 2, at 0, 1, ``top`` or MARKET, 2026-12-30).
    """
    digits = len(table).bit_length() - 1
    starts = [at for at in range(1, len(table)) if table[at] != table[at - 1]]
    # Above every row's price, and above the bid at 2 when no row is read.
    top = max(2 * 10**digits, 3)
    # O at 2 turns when(O>1) on; the sale may move it, but never to 1 or 0.
    # The head (see above), then A's bid: it rests on the first run, and
    # SELL 2 A MARKET at the block's end takes it and rests a market ask,
    # on which the second run's bid halts.
    parts: list[str | InputSlot] = ["when(O<2){", order("BUY", "O", top)]
    parts += [order("SELL", "O", 1), order("SELL", "O", 0), "BUY1O MARKET "]
    parts += [order("BUY", "A", 0), order("BUY", "O", 2), order("SELL", "O", 0)]
    parts += [order("BUY", "O", int(f"{at:0{digits}b}0")) for at in starts]
    parts += unread(before)
    if starts:
        parts += [f"SELL{len(starts)}O LIMIT", *[INPUT] * digits, "1"]
    else:
        parts += unread(digits)
    parts += unread(after)
    # A first answer of 1 is one change more, and one ask more.
    first = table[0] == "1"
    parts += [order("BUY", "O", 2)] * first
    parts += [order("BUY", "O", 1), order("BUY", "O", 0)]
    parts += [order("SELL", "O", top, 2 + first), "SELL2A MARKET}"]
    parts.append(f"when(O>1){{BUY2O MARKET {order('SELL', 'O', 0, 2)}}}")
    return _spell(parts)


# The pair route's loop sells this many a pass over a floor of two bids at 1
# and two at 0, so O ends at 1 iff the bids above the floor are 2 or 3 mod 4.
_LOOP = 4
# A run's two answers, at its last input 0 and 1, by the count mod 4 it reads
# (C at 0, C + 1 at 1): 00, 01, 11 and 10, each pair once.
_RUN = {f"{int(c % _LOOP > 1)}{int((c + 1) % _LOOP > 1)}": c for c in range(_LOOP)}


def _pairs(table: str, before: int, after: int) -> list[str | InputSlot]:
    """Bid where a run of two rows moves its count mod 4; the last input adds one.

    Run k is rows 2k and 2k + 1, split by the last input x, and holds a count
    C_k, the least past C_(k-1) with C_k mod 4 picking its two answers
    (``_RUN``): a step of 1 to 3 bids at k's digits and a 0, only where it
    moves.  The sale at the run's digits and a 2 takes every step above the
    run, so C_k - C_0 are left, and C_0 + 1 bid at 2.  Then x's sale, at x and
    zeros: at 0 it takes the top bid, so C_k are left; at 1 it rests at
    ``10**(digits + 1)``, above every bid, so C_k + 1.  Either way bids less
    asks is the same on every row, and the C_0 + 4 asks at ``top`` make it 0.

    ``when(O>1)`` buys four at market and sells four at 0 a pass, so with
    m = C mod 4 the book ends on bids at 1, 0, 0 for m = 3 (two at 0 for 2,
    one for 1, none for 0) and m asks at ``top``, O at 1 for m > 1.  The head
    of the block's second run, four orders that a bounded enumeration found
    once (docs/roadmap.md):

    - ``BUY 4 O LIMIT top`` takes the m asks and rests 4 - m bids at ``top``;
    - ``SELL 3 O LIMIT 1`` takes those and a bid at 1, and rests one ask at 1
      exactly when m > 1 (O's answer 1);
    - ``SELL 2 O LIMIT 0`` takes the bids left, at ``top`` or 0, and rests one
      ask at 0 exactly when m < 2;
    - ``BUY 1 O LIMIT 1`` takes that ask, so O trades at its answer on an
      empty book.  The start's empty book is m = 0's: O at 0.
    """
    digits = len(table).bit_length() - 1
    high = digits - 1
    counts = [_RUN[table[:2]]]
    for at in range(2, len(table), 2):
        counts.append(counts[-1] + (_RUN[table[at : at + 2]] - counts[-1]) % _LOOP)
    # Above x=1's sale, which is above every bid.
    top = 2 * 10 ** (digits + 1)
    parts: list[str | InputSlot] = ["when(O<2){", order("BUY", "O", top, _LOOP)]
    parts += [order("SELL", "O", 1, 3), order("SELL", "O", 0, 2), order("BUY", "O", 1)]
    parts += [order("BUY", "A", 0), order("BUY", "O", 2), order("SELL", "O", 0)]
    steps = [(at, b - a) for at, (a, b) in enumerate(pairwise(counts), 1) if b > a]
    parts += [order("BUY", "O", int(f"{at:0{high}b}0"), s) for at, s in steps]
    parts += unread(before)
    if steps:
        parts += [f"SELL{sum(s for _, s in steps)}O LIMIT", *[INPUT] * high, "2"]
    else:
        parts += unread(high)
    # One more, so x=0's sale always finds a bid.
    parts += [order("BUY", "O", 2, counts[0] + 1), "SELL1O LIMIT", INPUT]
    parts += ["0" * (digits + 1), *unread(after)]
    parts += [order("BUY", "O", 1, 2), order("BUY", "O", 0, 2)]
    parts += [order("SELL", "O", top, counts[0] + 4), "SELL2A MARKET}"]
    parts.append(f"when(O>1){{BUY{_LOOP}O MARKET {order('SELL', 'O', 0, _LOOP)}}}")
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
