"""Combientièm stored table: one symbol a block, counted past by the inputs.

A symbol names one block of ``2^k`` answers.  In Comp mode it fires its Comp
entry, the counter's lowest digit; in Interp mode it binds the last ``k``
inputs to its halves, as a diagram node does.  The program runs the table in
Comp mode, so each symbol only ticks, until the count runs out and leaves the
next one to be read in Interp mode.

Digit ``j`` of the counter is a character whose entry names its state: ``O``
(one) rewrites the entry to ``Z`` and stops, ``Z`` (zero) rewrites it to ``O``
and fires digit ``j + 1``.  The digit past the last gives ``R`` the Interp
entry ``0``: the ``R`` queued after the tick then does not resume Comp, and the
next symbol is interpreted.  Its opener empties that entry again, and the
counter, wrapped to all ones, cannot run out a second time.

An input ahead of the table sets its digit by ``<input>cO``: ``b`` has the
Interp entry ``N``, which points at ``c`` and appends ``O``; ``a`` does
nothing, so ``c`` is still undefined and ``O`` runs, writing ``Z``.

Size:
    T/2^k chars for the table, 11 a distinct block, 7 a node below one, 19 a
    counting input: at most T/2^k + 19n + 75, 203 or 2,923 at k = 1, 2, 3.
"""

from __future__ import annotations

from collections.abc import Iterator

from esolangs.generation.projection import essential_inputs
from esolangs.generation.template import InputSlot

#: One block takes this many inputs: more needs past 256 symbols.  The widest
#: comes first, as it takes the fewest steps where sizes tie (n = 9).
BLOCK_INPUTS = (3, 2, 1)

type Unit = list[str | InputSlot]


def lookup(table: str, k: int, slot: InputSlot, names: Iterator[str]) -> list[Unit]:
    """Return the program as units that stay on one line, the table's last.

    The last ``k`` inputs index a block; an idle input before them is absorbed.
    """
    n = len(table).bit_length() - 1
    high = [i for i in essential_inputs(table, n) if i < n - k]
    starts = [0]
    for i in high:
        starts = [s + half for s in starts for half in (0, 1 << (n - 1 - i))]
    blocks = [table[s : s + (1 << k)] for s in starts]

    v, opener, o = next(names), next(names), next(names)
    entry: dict[str, str] = {}
    symbol: dict[str, str] = {}
    defs = [f"N{v}MbD", f"N{opener}NRLDMbD"]
    for bit in "01":
        entry[bit] = next(names)
        defs.append(f"N{entry[bit]}{v}{bit}{o}{bit}D")

    def halves(block: str) -> str:
        """Spell the two halves of a block, the one input's first."""
        half = len(block) // 2
        return node(block[half:]) + o + node(block[:half])

    def node(block: str) -> str:
        if len(set(block)) == 1:
            return entry[block[0]]
        if block not in entry:
            spelled = halves(block)
            entry[block] = next(names)
            defs.append(f"N{entry[block]}{v}{spelled}D")
        return entry[block]

    for block in blocks:
        if block not in symbol:
            spelled = halves(block)
            symbol[block] = next(names)
            defs.append(f"N{symbol[block]}{opener}{spelled}D")

    # A digit's entry runs last in its tick, so it may leave Comp mode on.
    digit = next(names)
    lowest = digit
    place: dict[int, str] = {}
    for i in reversed(high):
        one, zero, above = next(names), next(names), next(names)
        defs.append(f"N{one}N{digit}{zero}D")
        defs.append(f"N{zero}N{digit}{one}LD{above}D")
        place[i] = digit + one + "D"
        digit = above
    defs.append(f"N{digit}NR0D")
    defs += ["NbND", f"M{o}MaD", *(f"M{s}{lowest}D" for s in symbol.values()), "MR0D"]
    units: list[Unit] = [[d] for d in defs]
    units += [[slot, place.get(i, o + "D")] for i in range(n - k)]
    # One tick comes first, so a count of r selects block r.
    units.append(["R" + symbol[blocks[0]]])
    units += [[symbol[block]] for block in blocks]
    units.append([slot] * k)
    return units
