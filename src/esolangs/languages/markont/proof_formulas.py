"""Resource bounds for the Markont generator."""

from esolangs._bindings import TEMPLATE_CHAR
from esolangs.languages.markont.generator import (
    _SLOT_INPUTS,
    _length,
    _level,
    _most_rows,
    _order,
    _parts,
)
from esolangs.languages.markont.interpreter import _Image


def execution_terms(_: int, program: str) -> dict[str, int]:
    """E: the steps of the dearest run, slot and row, every ignored input a 1.

    A block costs a choice and its orders' counts.  With v bids left for the
    slot, row r's block runs ``v // 2^r + 1`` times, the block popping O once
    for every two of those and the one before them, and once more.
    """
    image = _Image(program.replace(TEMPLATE_CHAR, "1"))
    blocks = image.blocks
    cost = [1 + sum(count for _, count in orders) for _, _, _, orders in blocks]
    if len(blocks) == 1:
        # A last step finds no block active, unless a MARKET order was crossed.
        market = blocks[0][3][-1][0][2] is None
        return {"E": cost[0] + (not market) + 1}
    at = {name: i for i, name in enumerate(image.symbols)}
    runs = [i for i, block in enumerate(blocks) if i and block[0] == at["B"]]
    reads = [i for i, block in enumerate(blocks) if block[0] == at["C"]]
    (gate,) = (i for i, (s, low, t, _) in enumerate(blocks) if s == at["A"] and t > 2)
    worst = 0
    for run in runs:
        left = -1  # The SELL at 2 takes one copy.
        for count in (count for _, count in blocks[run][3]):
            left += count
            for read in reads:
                pops = blocks[read][3][0][1]
                passes = left // pops + 1
                parity = (passes + 1) // 2 + 1
                worst = max(worst, cost[run] + passes * cost[read] + parity * cost[2])
    # The halting block's two orders, and the print.
    return {"E": cost[0] + cost[gate] + worst + cost[1] + 1}


def workspace_terms(_: int, program: str) -> dict[str, int]:
    """W: every part of the state at its widest, all at once.

    A resting price costs its own and its count's widths, and a book two
    MARKET counts.  Every bid and SELL that ever rests is charged to the end.
    """
    image = _Image(program.replace(TEMPLATE_CHAR, "1"))
    blocks, at = image.blocks, {name: i for i, name in enumerate(image.symbols)}
    books = 2 * len(at)
    prices = [0] * len(at)
    resting: dict[tuple[bool, int, int | None], int] = {}
    for (buy, symbol, price), count in blocks[0][3]:
        prices[symbol] = max(prices[symbol], price or 0)
        key = (buy, symbol, price)
        resting[key] = resting.get(key, 0) + count
    books += sum(_width(p or 0) + _width(c) for (_, _, p), c in resting.items())
    if len(blocks) > 1:
        runs = [orders for s, _, _, orders in blocks[1:] if s == at["B"]]
        bids = max(sum(count for _, count in orders) for orders in runs)
        books += max(
            sum(_width(price or 0) + _width(count) for (_, _, price), count in orders)
            for orders in runs
        )
        # O's bids at 2, a pass each, and the last pass's unmatched SELLs.
        books += 2 + _width(bids + 3) + 1 + _width(bids)
    cursor = max(
        _width(i) + _width(len(orders) - 1) + _width(max(count for _, count in orders))
        for i, (_, _, _, orders) in enumerate(blocks)
    )
    active = sum(_width(i) for i in range(len(blocks)))
    # Halted, printed and the unread input are a bit each.
    return {"W": books + sum(map(_width, prices)) + active + cursor + 3}


def _width(value: int) -> int:
    return max(1, value.bit_length())


def size_terms(n: int, _: str) -> dict[str, int]:
    """S: :func:`size`, for the ledger."""
    return {"S": size(n)}


def size(n: int) -> int:
    """Characters no template of ``n`` inputs exceeds.

    An ignored input at an end or between two spans costs 12 and halves the
    runs, or leaves the table of one input fewer; either saves more.
    """
    return min(
        _split_size(n, row, slot)
        for row in range(1, _most_rows(n) + 1)
        for slot in range(_SLOT_INPUTS + 1)
        if row + slot <= n
    )


def _split_size(n: int, row: int, slot: int) -> int:
    """Every run distinct, and every count as wide as the widest."""
    tail = row + slot
    run = n - tail
    # The blocks before the runs, from a table of one run.
    fixed = _parts("0" * (1 << tail), tail, range(0), range(slot), range(slot, tail))
    size = _length(fixed[:-1])
    if run:
        size += len("BUY1B LIMIT") + run + len(_order("SELL", "B", 0))
    widest = (1 << (1 << row)) - 1
    body = sum(
        len(_order("BUY", "A", _level(i, slot), widest)) for i in range(1 << slot)
    )
    runs = 1 << run
    # ``when(B>t){}`` with t the run before in binary: w digits for 2^(w-1) of them.
    digits = 2 + sum(w << (w - 1) for w in range(1, run + 1)) - run if run else 1
    return size + runs * (len("when(B>){}") + body) + digits
