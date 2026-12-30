"""The orders and input slots the program's layouts are made of."""

from __future__ import annotations

from esolangs.generation.template import InputSlot
from esolangs.languages.markont.descriptor import PAIR

INPUT = InputSlot(1, PAIR)


def order(side: str, symbol: str, price: int, count: int = 1) -> str:
    """Return ``count`` copies of one LIMIT order, unspaced."""
    return f"{side}{count}{symbol} LIMIT{price}"


def unread(count: int) -> list[str | InputSlot]:
    """Spend ignored inputs as the price of no copies of an order: nothing rests."""
    return ["BUY0O LIMIT", *[INPUT] * count] if count else []
