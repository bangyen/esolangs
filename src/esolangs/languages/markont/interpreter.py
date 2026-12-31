"""Interpreter for Markont.

Syntax:
    A program is a sequence of ``when ( S > k ) { ... }`` or ``when ( S < k )
    { ... }`` blocks of orders ``BUY|SELL count S MARKET`` or ``... LIMIT p``.
    The state is the order book, a multiset of resting orders, and each
    symbol's last trade price, initially 0.  A block is active while its
    symbol's last trade price compares with its number as stated.  A step
    either chooses an active block or places one copy of the current
    instruction's order; the run ends when no block is active.

Execution:
    Placing an order A that crosses resting orders (opposite side, same
    symbol, and a MARKET order or a BUY price at least the SELL price) deletes
    A and B, the crossed order with the highest price (A a SELL) or lowest (A
    a BUY), and sets the symbol's last trade price to B's price.  If any
    crossed order is a MARKET order, the program halts.  An order that
    crosses nothing rests in the book.

Input/output:
    No input.  At exit the whole state prints: the order book on one line,
    ``Book: BUY count SYMBOL LIMIT price, ...`` (or ``... MARKET``), one
    order a resting price level, then each symbol's last trade price as a
    ``Price SYMBOL: price`` line, symbols in order of first appearance.

Errors:
    ProgramError: a program outside the page's grammar.

Decisions:
    * The page has no I/O, so the whole final state is this package's
      output: the page's state is "the order book" and "the last trade
      price" of each symbol.  The book, a structure, comes first, as
      ``Book:`` (the head noun of "order book"), in the page's own order
      syntax and its own list, as its example writes it ("BUY 1 A LIMIT 3,
      SELL 3 A LIMIT 4, ..."): symbols in order of first appearance, BUYs
      before SELLs, LIMIT levels by ascending price with their count, then
      that side's resting MARKET orders.  Then a ``Price A:`` line a symbol:
      the head noun of "last trade price" and the page's index, its symbol,
      which no other label starts with.  Which block runs and where in it is
      control, not the page's state, and is not printed.
    * The page leaves the active block to choose arbitrary; this package
      takes the first in program order.
    * The grammar is over tokens and never mentions whitespace; the page's
      one example spaces every token.  Two words or numbers in a row need
      whitespace between them (``BUY 1 A``, not ``BUY1A``); punctuation
      needs none (``when(A<3){``).
    * Numbers are runs of ASCII digits; the page's are all ASCII.
"""

from __future__ import annotations

import re
from bisect import bisect_left
from collections.abc import Mapping
from itertools import pairwise
from typing import Any

from esolangs.exceptions import ProgramError
from esolangs.runtime import persistent
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import HALTED_REPORT, CompletionReport
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.io import IO, _BufferedOutput, dump_text

#: An order: BUY?, symbol index and price, None for MARKET.
type _Order = tuple[bool, int, int | None]
#: An instruction: the order and its copy count.
type _Instr = tuple[_Order, int]
#: A block: symbol index, ``<``?, number and instructions.
type _Block = tuple[int, bool, int, tuple[_Instr, ...]]
#: Resting LIMIT orders on one side as ascending ``(price, count)`` pairs.
type _Side = tuple[tuple[int, int], ...]
#: One symbol's book: BUY and SELL LIMIT sides, MARKET BUY and SELL counts.
type _Book = tuple[_Side, _Side, int, int]
#: The current instruction ``(block, instruction, copies left)``, or None.
type _Pc = tuple[int, int, int] | None
#: Last trade prices, books, active block indices, pc and whether halted.
type _State = tuple[
    persistent.Chunked[int], persistent.Chunked[_Book], frozenset[int], _Pc, bool
]


class _Image:
    """The parsed program: symbols, blocks and the blocks testing each symbol."""

    def __init__(self, source: str) -> None:
        self.symbols: list[str] = []
        index: dict[str, int] = {}
        found = list(re.finditer(r"[a-z]+|[A-Z]+|[0-9]+|\S", source))
        for left, right in pairwise(found):
            if left.end() == right.start() and (
                left.group()[-1].isalnum() and right.group()[0].isalnum()
            ):
                raise ProgramError(
                    f"{left.group()!r} and {right.group()!r} need whitespace "
                    "between them"
                )
        tokens = [match.group() for match in found]
        at = 0

        def take(pattern: str) -> str:
            nonlocal at
            if at >= len(tokens) or not re.fullmatch(pattern, tokens[at]):
                found = tokens[at] if at < len(tokens) else "end of program"
                raise ProgramError(f"expected {pattern}, found {found!r}")
            at += 1
            return tokens[at - 1]

        def symbol() -> int:
            name = take("[A-Z]+")
            if name not in index:
                index[name] = len(self.symbols)
                self.symbols.append(name)
            return index[name]

        blocks: list[_Block] = []
        while at < len(tokens):
            take("when")
            take(r"\(")
            sym, less, num = symbol(), take("[<>]") == "<", int(take(r"[0-9]+"))
            take(r"\)")
            take(r"\{")
            instrs: list[_Instr] = []
            while at < len(tokens) and tokens[at] != "}":
                buy = take("BUY|SELL") == "BUY"
                count = int(take(r"[0-9]+"))
                s = symbol()
                limit = take("MARKET|LIMIT") == "LIMIT"
                instrs.append(
                    ((buy, s, int(take(r"[0-9]+")) if limit else None), count)
                )
            take("}")
            blocks.append((sym, less, num, tuple(instrs)))
        self.blocks = tuple(blocks)
        by_symbol: list[list[int]] = [[] for _ in self.symbols]
        for b, block in enumerate(self.blocks):
            by_symbol[block[0]].append(b)
        self.by_symbol = tuple(map(tuple, by_symbol))


def _active(block: _Block, price: int) -> bool:
    _, less, num, _ = block
    return price < num if less else price > num


def _initial(image: _Image) -> _State:
    count = len(image.symbols)
    active = frozenset(b for b, block in enumerate(image.blocks) if _active(block, 0))
    empty: _Book = ((), (), 0, 0)
    return (
        persistent.chunked([0] * count),
        persistent.chunked([empty] * count),
        active,
        None,
        False,
    )


def _add(side: _Side, price: int, delta: int) -> _Side:
    """Return ``side`` with ``delta`` more orders at ``price``.

    One level changes, so the levels either side are sliced in, not rebuilt:
    a step pays a copy, not a Python pass and a sort over every level.
    """
    at = bisect_left(side, (price,))
    if at < len(side) and side[at][0] == price:
        count = side[at][1] + delta
        rest = side[at + 1 :]
    else:
        count = delta
        rest = side[at:]
    return (*side[:at], (price, count), *rest) if count else side[:at] + rest


def _place(
    state: _State, image: _Image, order: _Order, copies: int
) -> tuple[_State, int]:
    """Place up to ``copies`` of an order, and return how many were placed.

    One halts; else all trade at the best crossed price, or all rest.
    """
    prices, books, active, pc, halted = state
    buy, s, price = order
    bids, asks, market_bids, market_asks = persistent.get(books, s)
    if market_asks if buy else market_bids:
        return (prices, books, active, pc, True), 1
    # A BUY crosses the lowest SELL, a SELL the highest BUY.
    level = (asks[0] if asks else None) if buy else (bids[-1] if bids else None)
    if level is not None and not (
        price is None or (level[0] <= price if buy else level[0] >= price)
    ):
        level = None
    if level is None:
        if price is None:
            market_bids += copies * buy
            market_asks += copies * (not buy)
            book = (bids, asks, market_bids, market_asks)
        elif buy:
            book = (_add(bids, price, copies), asks, market_bids, market_asks)
        else:
            book = (bids, _add(asks, price, copies), market_bids, market_asks)
        return (prices, persistent.put(books, s, book), active, pc, halted), copies
    best, placed = level[0], min(copies, level[1])
    if buy:
        book = (bids, _add(asks, best, -placed), market_bids, market_asks)
    else:
        book = (_add(bids, best, -placed), asks, market_bids, market_asks)
    on = frozenset(b for b in image.by_symbol[s] if _active(image.blocks[b], best))
    active = (active - frozenset(image.by_symbol[s])) | on
    traded = persistent.put(prices, s, best), persistent.put(books, s, book)
    return (*traded, active, pc, halted), placed


def _next(image: _Image, block: int, instr: int) -> _Pc:
    """Return the first instruction from ``instr`` on with copies to place."""
    instrs = image.blocks[block][3]
    while instr < len(instrs):
        if instrs[instr][1]:
            return (block, instr, instrs[instr][1])
        instr += 1
    return None


def _advance(state: _State, image: _Image, *, bulk: bool = False) -> _State:
    """Choose a block, or place one copy of the current instruction's order.

    ``bulk`` places every copy that meets the same fate.
    """
    prices, books, active, pc, halted = state
    if pc is None:
        if not active:
            return (prices, books, active, pc, True)
        return (prices, books, active, _next(image, min(active), 0), halted)
    block, instr, left = pc
    order = image.blocks[block][3][instr][0]
    after, placed = _place(state, image, order, left if bulk else 1)
    prices, books, active, _, halted = after
    left -= placed
    pc = (block, instr, left) if left else _next(image, block, instr + 1)
    return (prices, books, active, pc, halted)


def _levels(book: _Book) -> dict[tuple[bool, int], int]:
    """Return the count of LIMIT orders at each side and price."""
    bids, asks, _, _ = book
    return {(buy, p): c for buy, side in ((True, bids), (False, asks)) for p, c in side}


def _repeated(before: _State, after: _State, seen: list[tuple[int, _Book]]) -> _State:
    """Return ``after`` moved on by every pass that goes as the last one did.

    ``seen`` holds the symbol and its book after each of the pass's orders.  With
    the prices, active blocks and levels of ``before`` again, the next pass meets
    the same orders, until a level that shrinks runs out.
    """
    prices, books, active, pc, halted = after
    if halted or before[0] != prices or before[2] != active:
        return after
    changes: dict[int, dict[tuple[bool, int], int]] = {}
    for s in {s for s, _ in seen}:
        old, new = persistent.get(before[1], s), persistent.get(books, s)
        was, now = _levels(old), _levels(new)
        if old[2:] != new[2:] or was.keys() != now.keys():
            return after
        changes[s] = {at: now[at] - was[at] for at in now if now[at] != was[at]}
    passes: list[int] = []
    for s, book in seen:
        level = _levels(book)
        for at, change in changes[s].items():
            if at not in level:  # Emptied and refilled: the next pass may differ.
                return after
            if change < 0:
                passes.append((level[at] - 1) // -change)
    if not passes:  # No level shrinks: the run never ends.
        return after
    more = min(passes)
    for s, change_at in changes.items():
        bids, asks, market_bids, market_asks = persistent.get(books, s)
        bids = tuple((p, c + more * change_at.get((True, p), 0)) for p, c in bids)
        asks = tuple((p, c + more * change_at.get((False, p), 0)) for p, c in asks)
        books = persistent.put(books, s, (bids, asks, market_bids, market_asks))
    return (prices, books, active, pc, halted)


def _advance_block(state: _State, image: _Image) -> _State:
    """Finish the running block, or choose one and run it while it goes the same."""
    before = state if state[3] is None else None
    if before is not None:
        state = _advance(state, image)
    seen: list[tuple[int, _Book]] = []
    while (pc := state[3]) is not None and not state[4]:
        s = image.blocks[pc[0]][3][pc[1]][0][1]
        state = _advance(state, image, bulk=True)
        seen.append((s, persistent.get(state[1], s)))
    return state if before is None else _repeated(before, state, seen)


def _dump(state: _State, image: _Image) -> str:
    """Return the whole state: the order book, then each last trade price."""
    prices = persistent.flatten(state[0])
    orders: list[str] = []
    for s, book in zip(image.symbols, persistent.flatten(state[1]), strict=True):
        bids, asks, market_bids, market_asks = book
        for side, levels, market in (
            ("BUY", bids, market_bids),
            ("SELL", asks, market_asks),
        ):
            orders += [f"{side} {c} {s} LIMIT {p}" for p, c in levels]
            orders += [f"{side} {market} {s} MARKET"] * bool(market)
    return dump_text(
        f"Book:{' ' * bool(orders)}{', '.join(orders)}",
        *(f"Price {s}: {p}" for s, p in zip(image.symbols, prices, strict=True)),
    )


_WORKSPACE_MODEL = WorkspaceModel(
    "markont-v1",
    ("prices", "book", "active", "pc", "halted", "printed", "input_cursor"),
)


class _Machine:
    """The order book, last trade prices and the running block."""

    def __init__(self, code: str | _Image, io: IO) -> None:
        self.image = _Image(code) if isinstance(code, str) else code
        self.state: _State = _initial(self.image)
        self.io = io
        self._writer = _BufferedOutput()
        self.printed = False

    @property
    def halted(self) -> bool:
        """Whether the run has ended and the state is printed."""
        return self.printed

    def _view(self) -> tuple[object, ...]:
        prices, books, active, pc, halted = self.state
        return (
            persistent.flatten(prices),
            persistent.flatten(books),
            tuple(sorted(active)),
            pc,
            halted,
        )

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture logical workspace independently of cycle keys and backing storage."""
        prices, books, active, pc, halted = self._view()
        accepted = self._writer.accepted
        return _WORKSPACE_MODEL.capture(
            prices=prices,
            book=books,
            active=active,
            pc=pc,
            halted=halted,
            printed=(
                WorkspaceVariant("pending_output", (self.printed, accepted))
                if accepted
                else self.printed
            ),
            input_cursor=self.io.progress(),
        )

    def snapshot(self) -> tuple[object, ...]:
        """Return all mutable state, rendered flat so hashing never recurses."""
        boundary = (*self._view(), self.printed, self.io.progress())
        accepted = self._writer.accepted
        return (*boundary, accepted) if accepted else boundary

    def bulk(self) -> bool:
        """Run a block, and again while it goes the same; False once halted."""
        if self.state[4]:
            return False
        self.state = _advance_block(self.state, self.image)
        return True

    def step(self) -> None:
        """Choose a block or place one order; at exit print the state."""
        if self.halted:
            return
        if self.state[4]:
            self._writer.write(self.io, _dump(self.state, self.image))
            self.printed = True
        else:
            self.state = _advance(self.state, self.image)


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Parse once; allocate state per invocation."""
    image = _Image(require_text_source(source, options, "markont"))
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(code: str | _Image, io: IO) -> CompletionReport:
    """Run the program, a block at a time, and print the whole state."""
    machine = _Machine(code, io)
    while not machine.halted:
        if not machine.bulk():
            machine.step()
    return HALTED_REPORT


def run(code: str, io: IO) -> None:
    """Run the program and print its last trade prices and order book."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
