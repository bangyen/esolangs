"""The orders and input slots the program's layouts are made of."""

from __future__ import annotations

from collections.abc import Iterator

from esolangs.generation.template import InputSlot
from esolangs.languages.markont.descriptor import PAIR

INPUT = InputSlot(1, PAIR)


def order(side: str, symbol: str, price: int, count: int = 1) -> str:
    """Return ``count`` copies of one LIMIT order, unspaced."""
    return f"{side}{count}{symbol} LIMIT{price}"


def unread(inputs: range) -> Iterator[str | InputSlot]:
    """Spend ignored inputs as counts of bids no block crosses."""
    for _ in inputs:
        yield from ("BUY", INPUT, "C LIMIT0")
