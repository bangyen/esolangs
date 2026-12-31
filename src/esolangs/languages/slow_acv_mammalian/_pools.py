"""Inputs past the eighth, each adding a pool's sum to array 0 so often on a 1.

A pool is an array whose cell at the index of its own sum moves the pointer to
array 0, so ``DIGEST SPRINT EXCRETE`` there appends that sum, whatever array 0
holds.  Reading a 0 moves the pointer to ``_IDLE`` instead, whose head is then a
multiple of 23: the same tokens stay on it, as its sum is past its length.
"""

from typing import NamedTuple

from esolangs.languages.slow_acv_mammalian._sums import DOUBLE, PRINTS, Sum
from esolangs.languages.slow_acv_mammalian.constants import ARRAYS

#: The fifth doubling of array 0 at one SEED.
_IDLE = 16
#: From array 0 to the pool and back, with its sum.
_ADD = ("SPRINT", "DIGEST", "SPRINT", "EXCRETE")


class _Pool(NamedTuple):
    """A pool, the SEEDs in all at the hop to it, at its new cells and at its use."""

    array: int
    hop: int
    cells: tuple[int, ...]
    seeds: int
    #: The zeros before its last cell, its sum as a cell, and how often that is added.
    zeros: int
    total: int
    times: int


def open_pools(st: Sum) -> None:
    """Give array 0 a hop to ``_IDLE`` at cell 48 and none at cell 49.

    At one SEED eight doublings make its sum 256.
    """
    st.double(4)
    st.out += ["EXCRETE"] * (ord("0") - st.size)
    st.size = ord("0")
    st.double()
    st.out.append("EXCRETE")
    st.size += 1
    st.double(3)
    # The low reads double array 11's sum twice.
    if not st.counts:
        st.pools[11] = [12, 24]


def add_pooled(st: Sum, ignored: int, least: int, later: int, more: int) -> int:
    """Read an input that adds ``least`` or a little over, and return how much.

    ``later`` inputs follow, and the pool adds ``more`` times on either bit.
    The input's character is added on a 1 too, and as many zeros are popped as
    cells are appended, on array 0 or ``_IDLE``.
    """
    if _IDLE not in st.pools:
        # The zeros its last CONSUMEs take.
        st.go(_IDLE)
        st.out += ["EXCRETE"] * 2
        st.pools[_IDLE] = []
    pool = _cheapest(st, least, later)
    _fill(st, pool)
    st.out += [*_ADD[1:], *_ADD * more]
    st.rest += pool.total * (1 + more)
    st.size += 1 + more
    st.discard(ignored)
    # Zeros follow the character, and the middle cell goes last until it is the
    # character: cells 48 and 49 stay before it.
    after = max(pool.times + 3, 2 * ord("2") - st.size)
    st.out += ["ACCEPT", *["EXCRETE"] * after]
    st.out += ["CONSUME", "EXCRETE"] * (st.size - (st.size + after) // 2)
    st.out += ["CONSUME", "SPRINT", "EXCRETE", *_ADD * pool.times]
    st.out += [*["CONSUME"] * (pool.times + 2), "EXCRETE"]
    st.size += after
    # The character was the middle cell and only zeros came after it; as many cells
    # went from there as came since, so on either bit the middle one is a zero.
    st.bits = {st.size // 2}
    while st.onto(0) != st.onto(_IDLE):
        st.seed()
    st.at = st.onto(0)
    st.out.append("SPRINT")
    return ord("1") + pool.times * pool.total


def _cheapest(st: Sum, least: int, later: int, *, idles: bool = True) -> _Pool:
    """Return the pool of the fewest characters, of one or two more cells.

    A slot no row uses is one, and each later input doubles them.  ``idles``
    keeps ``_IDLE`` where it is at the pool's use, for a read of a 0.
    """
    best, price = None, 0
    for seeds in range(st.seeds, st.seeds + st.cell):
        if best and 5 * (seeds - st.seeds) >= price:
            break
        array = st.onto(0, seeds)
        if (idles and st.onto(_IDLE, seeds) != _IDLE) or array in {0, _IDLE, *PRINTS}:
            continue
        hop = st.seeds
        while hop <= seeds and st.onto(st.at, hop) != array:
            hop += 1
        held = st.pools.get(array, [])
        rest, turns = sum(held), range(hop, seeds + 1)
        heads = {at: st.head(array, at) for at in turns}
        for cells in [
            *((last,) for last in turns),
            *((first, last) for last in turns for first in range(hop, last + 1)),
        ]:
            total, cell = rest, 0
            for at in cells:
                cell = (heads[at] + total) % st.io
                total += cell
            total += heads[seeds]
            zeros = total - len(held) - len(cells)
            added = total % st.io
            if (array + cell) % ARRAYS or zeros < 0 or not added:
                continue
            times = -((ord("1") - least) // added)
            idle = ord("1") + times * added - least
            cost = 5 * (seeds - st.seeds) + 8 * zeros + 45 * times + (7 * idle << later)
            if best is None or cost < price:
                best = _Pool(array, hop, cells, seeds, zeros, added, times)
                price = cost
    if best is None:
        raise AssertionError("no array makes a pool within a lap of the heads")
    return best


def _fill(st: Sum, pool: _Pool) -> None:
    """Move to the pool and append its cells, the last at the index of its sum."""
    st.seed(pool.hop - st.seeds)
    st.out.append("SPRINT")
    held = st.pools.setdefault(pool.array, [])
    for place, at in enumerate(pool.cells, 1):
        if place == len(pool.cells):
            st.out += ["EXCRETE"] * pool.zeros
            held += [0] * pool.zeros
        st.seed(at - st.seeds)
        held.append((st.head(pool.array) + sum(held)) % st.io)
        st.out += DOUBLE
    st.seed(pool.seeds - st.seeds)


def close_pools(st: Sum) -> None:
    """Add one pool's sum to array 0 on every row, so its last cell is no zero.

    A 1 on the last pooled input leaves a zero there, and LEAPFROG needs a
    nonzero last cell to jump.
    """
    pool = _cheapest(st, ord("1"), 0, idles=False)
    _fill(st, pool)
    st.out += _ADD[1:]
    st.rest += pool.total
    st.size += 1
    st.at = 0
