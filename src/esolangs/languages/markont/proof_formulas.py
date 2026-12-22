"""Resource bounds for the Markont generator."""

from esolangs.languages.markont.generator import (
    _SLOT_INPUTS,
    _length,
    _level,
    _most_rows,
    _order,
    _parts,
)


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
