"""Inputs past eight placed by three jumps and one shared pool.

The inputs before the last eight are read first, into array 0's sum.  A jump
on that sum lands in a run of SEEDs, so each row passes a number of them that
its high inputs set.  Array 3's sum records the count, and a second jump into
units of two SEEDs and six SPRINTs evens it out, so every head is alike again.
Array 0 is emptied and the last eight inputs doubled into its sum.  One pool,
an array whose sum ``S`` is past 127, is built once; a third jump on array 3's
sum enters a chain whose links each add the pool's sum to array 0, twice for
each unit of the high inputs.  The row's slot is then ``2S`` a high unit on,
plus its low byte, and the slots and tail are those of :func:`._sums.counted`.

Every number that places a part was found once, by the bounded searches in
``notes/size-round-12/slow_acv_mammalian/derive.py``, and is kept in
:data:`FROZEN`.  The build replays them on two rows for each high pattern, low
byte 0 and 255, and checks each step.  Only the default dialect is served:
cell modulus 256, I/O modulus 255, LEAPFROG resuming after its target.
"""

from collections.abc import Callable, Sequence
from typing import Any

from esolangs.languages.slow_acv_mammalian._sums import DOUBLE
from esolangs.languages.slow_acv_mammalian.dialect import (
    ARRAYS,
    DEFAULT_MODULI,
    MammalianModuli,
)

__all__ = ["FROZEN", "dispatched"]

#: The array that records the SEED count; its head moves 4 a SEED.
_RECORD = 3
#: The low inputs, doubled into array 0's sum.
_LOW = 8
#: Cell values M whose half sends array 3's head on to array 0.
_HALVES = frozenset(m for m in range(1, 255) if (_RECORD + m // 2) % ARRAYS == 0)
#: The print after the slots: array 2 holds its head, 3, 6, 12, 24 and 48.
_PRINT = (
    "SEED",
    "SEED",
    "SPRINT",
    "EXCRETE",
    *["CONSUME"] * 5,
    "DIGEST",
    "FISSION",
    "DIGEST",
    "PRONOUNCE",
)

#: By input count: lead doublings, zeros, SEEDs before array 3's three cells,
#: zeros before the pool, the low cycle (SEEDs before the reset, the head after
#: it, the arrays it hops, which one holds 48, its halvings), the pool (array,
#: SEEDs before it, before its route cell, before the third jump, its sum, the
#: route cell), and the links past the high units.
FROZEN: dict[int, tuple[Any, ...]] = {
    10: (
        5,
        4,
        0,
        0,
        0,
        17,
        (26, 1, (0, 1, 19, 20, 7, 4), 2, 1),
        (17, 0, 11, 221, 132, 98),
        5,
    ),
    11: (
        4,
        4,
        0,
        1,
        1,
        17,
        (26, 1, (0, 1, 19, 20, 7, 4), 2, 1),
        (18, 18, 50, 153, 132, 120),
        5,
    ),
    12: (
        3,
        4,
        0,
        14,
        8,
        18,
        (8, 1, (0, 1, 19, 20, 7, 4), 2, 1),
        (13, 0, 27, 10, 130, 102),
        5,
    ),
}


class _Row:
    """One row's machine, run as far as the tokens so far go."""

    __slots__ = ("acc", "arrays", "bits", "pc", "ptr", "read", "seeds")

    def __init__(self, bits: str) -> None:
        self.arrays = [[0] for _ in range(ARRAYS)]
        self.ptr = self.acc = self.pc = self.read = self.seeds = 0
        self.bits = bits

    def head(self, array: int, seeds: int = 0) -> int:
        """Return an array's head after ``seeds`` more SEEDs."""
        return (self.arrays[array][0] + (array + 1) * seeds) % 256

    def step(self, token: str) -> None:
        """Run one token."""
        cur = self.arrays[self.ptr]
        self.pc += 1
        if token == "SEED":
            self.seeds += 1
            for at, array in enumerate(self.arrays):
                if array:
                    array[0] = (array[0] + at + 1) % 256
        elif token == "EXCRETE":
            cur.append(self.acc % 255)
            self.acc = 0
        elif token == "CONSUME" and cur:
            self.acc = cur.pop((len(cur) - 1) // 2)
        elif token == "FISSION" and cur:
            assert len(cur) % 2 or cur[len(cur) // 2 - 1] == cur[len(cur) // 2]
            half = cur.pop((len(cur) - 1) // 2) // 2
            cur.insert(0, half)
            cur.append(half)
        elif token == "DIGEST":
            self.acc ^= sum(cur)
        elif token == "SPRINT" and self.acc < len(cur):
            self.ptr = (self.ptr + cur[self.acc]) % ARRAYS
        elif token == "LEAPFROG" and cur and cur[-1]:
            self.pc = self.acc - cur[0]
            assert self.pc > 0
        elif token == "ACCEPT":
            self.arrays[0].append((ord(self.bits[self.read]) ^ self.acc) % 256)
            self.read += 1


def _middle(array: Sequence[int]) -> int:
    return array[(len(array) - 1) // 2]


class _Plan:
    """The tokens, None where a later part goes, and rows run up to them."""

    def __init__(self, rows: list[str]) -> None:
        self.out: list[str | None] = []
        self.rows = [_Row(bits) for bits in rows]

    def _advance(self) -> None:
        for row in self.rows:
            # Each token runs a few times at most: a cap, so no row loops.
            for _ in range(8 * len(self.out)):
                if row.pc >= len(self.out):
                    break
                token = self.out[row.pc]
                assert token is not None, row.pc
                row.step(token)
            else:
                raise AssertionError(row.pc)

    def emit(self, *tokens: str) -> None:
        self.out += tokens
        self._advance()

    def put(self, at: int, tokens: Sequence[str]) -> None:
        """Write ``tokens`` over the gap from ``at``."""
        self.out += [None] * (at + len(tokens) - len(self.out))
        assert not any(self.out[at : at + len(tokens)])
        self.out[at : at + len(tokens)] = tokens
        self._advance()

    def hold(self, count: int) -> None:
        self.out += [None] * count

    def same(self, value: Callable[[_Row], Any]) -> Any:
        """Return what every row agrees on."""
        (agreed,) = {value(row) for row in self.rows}
        return agreed

    def go(self, array: int) -> None:
        """Seed until the pointer's head points at ``array``, and hop there."""
        at = self.same(lambda row: row.ptr)
        first = self.rows[0]
        seeds = next(
            k for k in range(256) if (at + first.head(at, k)) % ARRAYS == array
        )
        self.emit(*["SEED"] * seeds, "SPRINT")
        assert self.same(lambda row: row.ptr) == array


def _sums(plan: _Plan, array: int) -> list[int]:
    """Return the sums past the head, one per row, without repeats, in order."""
    return sorted({sum(row.arrays[array][1:]) for row in plan.rows})


def _high(plan: _Plan, high: int, lead: int, zeros: int) -> None:
    """Read the high inputs into array 0's sum, doubling it after each."""
    plan.emit("SEED", *DOUBLE * lead, *["EXCRETE"] * zeros)
    for at in range(high):
        # Eight hops reach array 2; its head, 3, doubled four times is 48.
        plan.emit(*["SPRINT"] * 8, *DOUBLE * 4 * (at == 0))
        last = at == high - 1
        plan.emit("DIGEST", "ACCEPT", "EXCRETE" if last else "DIGEST", *["SPRINT"] * 3)
        plan.emit(*DOUBLE)


def _record(plan: _Plan, units: int, frozen: Sequence[Any]) -> tuple[int, int]:
    """Lay array 3's cells, jump into the SEED run, and record its count."""
    _, _, extra, first, second = frozen[:5]
    plan.go(_RECORD)
    plan.emit(*["SEED"] * second, *DOUBLE, "EXCRETE", *["SEED"] * first, *DOUBLE)
    row = plan.rows[0]
    rest = sum(row.arrays[_RECORD][1:])
    seeds = next(
        k
        for k in range(extra, extra + 81)
        if (row.head(_RECORD, k) + rest) % 255 in _HALVES
    )
    plan.emit(*["SEED"] * seeds, *DOUBLE, "EXCRETE")
    plan.go(0)
    run = min(sum(row.arrays[0][1:]) for row in plan.rows)
    assert run >= len(plan.out) + 2
    plan.emit("DIGEST", "LEAPFROG")
    gap = len(plan.out)
    plan.hold(run - gap)
    plan.emit(*["SEED"] * (2 * units - 1))
    # CONSUME takes a 0 and FISSION halves a 0 or 1 onto array 0's head.
    assert all(_middle(row.arrays[0]) == 0 for row in plan.rows)
    plan.emit("CONSUME")
    assert all(_middle(row.arrays[0]) <= 1 for row in plan.rows)
    plan.emit("FISSION", *["SEED"] * _RECORD, "SPRINT")
    assert plan.same(lambda row: row.ptr) == _RECORD
    plan.emit(*DOUBLE)
    return gap, run


def _even_out(plan: _Plan, units: int) -> tuple[int, list[int]]:
    """Jump by array 3's sum into units of two SEEDs, so all rows seed alike."""
    landings = _sums(plan, _RECORD)
    assert landings == list(range(landings[0], landings[0] + 8 * units, 8))
    plan.emit("DIGEST", "LEAPFROG")
    gap = len(plan.out)
    plan.hold(landings[0] - len(plan.out))
    for unit in range(units - 1, 0, -1):
        plan.put(landings[-1] - 8 * unit, ["SEED", "SEED", *["SPRINT"] * 6])
    assert len({row.seeds for row in plan.rows}) == 1
    plan.emit("CONSUME", "CONSUME")
    assert plan.same(lambda row: row.acc) == 0
    return gap, landings


def _low(plan: _Plan, cycle: Sequence[Any]) -> int:
    """Empty array 0 and double the low inputs into its sum along a cycle of hops."""
    before, start, path, holder, halvings = cycle
    plan.go(0)
    plan.emit(
        *["SEED"] * before, *["CONSUME"] * plan.same(lambda row: len(row.arrays[0]))
    )
    plan.emit("EXCRETE", *["SEED"] * start)
    there, back = holder, len(path) - holder
    for at in range(_LOW):
        plan.emit(*["SPRINT"] * there, *DOUBLE * halvings * (at == 0))
        assert plan.same(lambda row: sum(row.arrays[path[holder]])) == ord("0")
        plan.emit("DIGEST", "ACCEPT", "DIGEST", *["SPRINT"] * back)
        plan.emit(*DOUBLE * (at < _LOW - 1))
    return int(path[holder])


def _pool(plan: _Plan, pool: Sequence[int]) -> None:
    """Build the pool and point array 0's head at it, array 3's at array 0."""
    array, before, route, third, total, cell = pool
    plan.emit(*["SEED"] * before)
    plan.go(array)
    plan.emit(*["EXCRETE"] * (total - 1), *["SEED"] * route, *DOUBLE)
    assert plan.same(lambda row: row.arrays[array][total]) == cell
    plan.go(0)
    plan.emit("FISSION", *["SEED"] * _RECORD, "SPRINT", *["SEED"] * third, "FISSION")
    assert plan.same(lambda row: sum(row.arrays[array])) == total
    assert plan.same(lambda row: (_RECORD + row.arrays[_RECORD][0]) % ARRAYS) == 0
    assert plan.same(lambda row: row.arrays[0][0] % ARRAYS) == array


def _chain(entries: Sequence[int], links: int) -> list[str]:
    """Return the add chain: a link adds the pool's sum to array 0 and hops back."""
    pattern = ("DIGEST", "SPRINT", "EXCRETE", "SPRINT")
    out = [pattern[at % 4] for at in range(entries[-1] - entries[0] + 3)]
    return [
        *out,
        *("SPRINT", "DIGEST", "SPRINT", "EXCRETE") * links,
        "DIGEST",
        "LEAPFROG",
    ]


def _setup(n: int) -> tuple[list[str], dict[int, int], int, list[str]]:
    """Return the code before the slots, each pattern's first slot, SEEDs, the tail."""
    frozen = FROZEN[n]
    lead, zeros, zeros_before_pool, cycle, pool, links = (
        frozen[i] for i in (0, 1, 5, 6, 7, 8)
    )
    high = n - _LOW
    units = 1 << high
    rows = [
        format(unit, f"0{high}b") + low * _LOW for unit in range(units) for low in "01"
    ]
    plan = _Plan(rows)
    _high(plan, high, lead, zeros)
    gap, run = _record(plan, units, frozen)
    after, landings = _even_out(plan, units)
    gaps = [(gap, run), (after, landings[0])]
    holder = _low(plan, cycle)
    assert holder not in (0, 2, _RECORD, pool[0])
    plan.emit(*["EXCRETE"] * zeros_before_pool)
    _pool(plan, pool)
    entries = _sums(plan, _RECORD)
    plan.out += ["DIGEST", "LEAPFROG"]
    chain = _chain(entries, links)
    start, end = next(
        g for g in gaps if g[0] <= entries[0] and entries[0] + len(chain) <= g[1]
    )
    plan.put(entries[0], chain)
    code = [token or "SEED" for token in plan.out]
    first: dict[int, int] = {}
    for at, row in enumerate(plan.rows):
        if at % 2:
            # Low byte 255 lands 255 slots on: the low inputs add, not wrap.
            assert row.pc == first[at // 2] + (1 << _LOW) - 1
        else:
            first[at // 2] = row.pc
        assert row.ptr == 0
        assert row.acc >= len(row.arrays[0])
        assert row.read == n
        assert row.arrays[2][1:] == [3, 6, 12, 24, 48]
    assert min(first.values()) >= len(code)
    assert start < end
    pads = next(p for p in range(8) if all(_centred(row, p) for row in plan.rows))
    tail = ["EXCRETE"] * pads + ["FISSION"] + ["EXCRETE"] * (not pads) + [*_PRINT]
    return code, first, plan.same(lambda row: row.seeds), tail


def _centred(row: _Row, pads: int) -> bool:
    """Say whether, after ``pads`` EXCRETEs, array 0's central cells are all 0 or 1.

    A low input's cell is 0 or 1 in every row; any other is as in these rows.
    The tail's FISSION then halves a 0 or 1, whichever central cell it takes.
    """
    cells = [*row.arrays[0], *[row.acc % 255, *[0] * (pads - 1)][:pads]]
    return max(cells[(len(cells) - 1) // 2 : len(cells) // 2 + 1]) <= 1


def dispatched(truth_table: str, n: int, moduli: MammalianModuli) -> str | None:
    """Return the dispatched program, or None where no constants are kept."""
    if moduli != DEFAULT_MODULI or n not in FROZEN:
        return None
    code, first, seeds, tail = _setup(n)
    # A slot's answer is the parity of the SEEDs from it on, the tail's two included.
    flip = (seeds + 2) % 2
    wanted = {
        first[row >> _LOW] + (row & (1 << _LOW) - 1): int(answer) ^ flip
        for row, answer in enumerate(truth_table)
    }
    low, high = min(wanted), max(wanted)
    parities, following = [], 0
    for slot in range(high, low - 1, -1):
        following = wanted.get(slot, following)
        parities.append(following)
    parities.reverse()
    slots = [
        "SEED" if one != other else "SPRINT"
        for one, other in zip(parities, [*parities[1:], 0], strict=True)
    ]
    return " ".join([*code, *["SEED"] * (low - len(code)), *slots, *tail])
