r"""Vines Boolean program generator: a bank of 16 cells rewritten every row.

One memory of 98 cells serves every table, so the halt's dump is the same on
every row of every table but for the answer, the last cell.  Cells 0 to 15 are
a bank; 21 to 36 stay 0 (Z), 60 to 75 are a one-hot (O) of the band, 82 (J0)
takes the reads that are not the answer, 95 (G) the comparators' marks, 94
(J_c) theirs that are not, 96 (D) the inputs' low hex digit and 97 the answer.

Writers: two columns a bank cell, a ``0`` and a ``1`` vine, climb to their cell
by ``b`` and then write it a row, ``@`` where the table's entry is theirs, so
the bank holds 16 entries on every row and changes on every row.  Readers: eight
phases, one a row of a cycle of nine, stand right of the bank.  Before the
table, each ORs whether the inputs' phase bits (bits 4 to 6 of the row) differ
from its own, a cell of broadcast bits at a time, and nudges its pointer into
O for its own phase or Z for the others; then on its row of each cycle it reads
its cell (the band's O cell, F, or 0) and the bank cell D names, and writes that
entry to 97 for F or to 82 for 0.  So only the reader of the row's phase, in the
cycle of its bits 7 to 10, in the band of the rest, writes the answer.

Bands: a cycle is a step of the readers' pointers, 16 a band, up in one band and
down in the next.  At each band's start a comparator column a high bit marks G
where the band's bit differs from the row's, and sigma, whose pointer the inputs'
cycle bits set, writes NOR(0, G) to its O cell: F in the row's band only.

Every ``^`` takes its right side from a vine that branches into it and goes on,
so nothing grows on a ``^`` past its right side.  At the end the writers write
0 over the bank, a vine clears J0, and R_G the comparators' cells and D: only
the answer is left.

Each input is a seed, ``0`` or ``1``, left to right in input order; an ignored
one stands alone in a free ground column, where its vine stops at once.

Size:
    lookup: about 66 columns, two more a band bit, of nine rows for each 128
    entries, over 30 rows of set-up: 5.4T chars for a random table from
    n=13; n=4 parity: 2,113 chars.

Decisions:
    The dump is one memory for every table (2026-12-31): the memory was the
    table's size, so the dump's length varied.  A one-hot of 64-entry chunks
    over a fixed memory took T log T chars, as each chunk compared its index
    bit by bit (2.9 to 3.7 times main's size).  The bank rewritten every row
    and read by eight phase readers grows linearly: against main, 4.16 /
    2.91 / 2.90 times the chars on random tables at n=8 / 10 / 12 and 4.83 /
    3.43 / 3.54 over the 12 tables.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.languages.vines.descriptor import PAIR

_INPUT = InputSlot(1, PAIR)
#: Rows a cycle: one a phase reader, and one the readers' blocks need.
_CYCLE = 9
#: The memory size's digits: 49 bytes, 98 cells.
_SIZE = "31"
_HEX = "0123456789ABCDEF"

#: A ground seed: an input by its position, or a constant digit.
_Seed = tuple[str, int] | str
#: A vine's state: the row it enters next, its point, and its way.
_State = tuple[int, int, str]


class _Garden:
    """Characters by (row above the ground, column), and the ground's seeds."""

    def __init__(self) -> None:
        self.grid: dict[tuple[int, int], str] = {}
        self.ground: dict[int, _Seed] = {}

    def put(self, row: int, col: int, ch: str) -> None:
        assert col >= 0, (row, col, ch)
        old = self.grid.get((row, col))
        assert old is None or old == ch, (row, col, old, ch)
        self.grid[row, col] = ch

    def seed(self, col: int, seed: _Seed) -> None:
        assert col not in self.ground, col
        self.ground[col] = seed

    def vine(self, row: int, x: int, way: str, cmds: Sequence[str]) -> _State:
        """Lay ``cmds`` for a vine at point ``x`` before ``row``; return its state.

        A command is a character, ``<`` or ``>`` before it for a leaf beside it.
        """
        for cmd in cmds:
            leaf = cmd[0] if len(cmd) == 2 else ""
            ch = cmd[-1]
            if ch == "/":
                assert way != "\\", (row, x)
                col, nx, nway = x, x + 1, "/"
            elif ch == "\\" or (ch in "oO*@" and way == "\\"):
                assert way != "/", (row, x)
                col, nx, nway = x - 1, x - 1, "\\"
            elif ch in "oO*@":
                col, nx, nway = x, x + (way == "/"), way
            else:
                assert ch in "|^" or (ch in "bdq" and way == "|"), (row, x, ch)
                col, nx, nway = x, x, "|"
            self.put(row, col, ch)
            if leaf:
                self.put(row, col - 1 if leaf == "<" else col + 1, leaf)
            row, x, way = row + 1, nx, nway
        return row, x, way

    def wait(self, state: _State, until: int) -> _State:
        row, x, way = state
        if until > row:
            self.vine(row, x, way, ["|"] * (until - row))
            return until, x, "|"
        return state

    def horner(self, at: int, bits: Sequence[_Seed]) -> tuple[int, int]:
        """Seed ``bits``, the high first, leftward from ``at``; fold them by leaves.

        Return the row and point of the hex digit's vine, way ``|``.
        """
        self.seed(at, bits[0])
        row, x, _ = self.vine(0, at, "|", ["<|"])
        for j, bit in enumerate(bits[1:], 1):
            col = at - 1 - j
            self.seed(col, bit)
            self.vine(0, col, "|", ["|"] * row)
            self.vine(row, col, "|", ["/"])
            row, x, _ = self.vine(row, x, "|", ["\\"])
            row, x, _ = self.vine(row, x, "|", ["o" if j == len(bits) - 1 else "<o"])
        return row, x


@dataclass(frozen=True)
class _Plan:
    """The rows and columns of a table's program, the same for every table."""

    n: int
    #: Bank cells, phase readers and their bits, cycles a band, band bits.
    cells: int
    phase_bits: int
    cycles: int
    high: int
    #: The Acc vines' forks, one a phase bit; R's read of D; Acc's feed of R.
    forks: tuple[int, ...]
    read_d: int
    end_acc: int
    #: The first table row, and the row the clears write at.
    start: int
    end: int

    @property
    def phases(self) -> int:
        return 1 << self.phase_bits

    @property
    def bands(self) -> int:
        return 1 << self.high

    @property
    def steps(self) -> int:
        return self.cycles * self.bands

    @property
    def high0(self) -> int:
        return 8 + self.phase_bits

    @property
    def reader0(self) -> int:
        return 2 * self.cells + 3

    @property
    def comps0(self) -> int:
        return self.reader0 + 3 * self.phases + 2

    @property
    def x_sig(self) -> int:
        return self.comps0 + 2 * self.high + 2

    def bit(self, j: int) -> _Seed:
        """Bit ``j`` of the row, the low first, or 0 past the inputs."""
        return ("in", self.n - 1 - j) if j < self.n else "0"

    def up(self, band: int) -> bool:
        """Whether the readers climb in ``band``: the last always does."""
        return (self.bands - 1 - band) % 2 == 0

    def entry_cycle(self, step: int) -> tuple[int, int]:
        band, at = divmod(step, self.cycles)
        return band, at if self.up(band) else self.cycles - 1 - at


def _plan(n: int) -> _Plan:
    phase_bits = max(0, min(3, n - 4))
    cycles = 1 << max(0, min(4, n - 4 - phase_bits))
    high = max(0, n - 8 - phase_bits)
    forks = tuple(2 + 5 * j for j in range(phase_bits))
    # R reads D past the row a fork's slant would enter its ``*`` from.
    read_d = 12
    assert read_d - 1 not in forks
    end_acc = max(forks[-1] + 6 if forks else 3, read_d + 3)
    # R is ready two rows past Acc's feed, and its climb into the first cycle.
    up0 = (1 << high) % 2 == 1
    ready = end_acc + 3 + (0 if up0 else cycles - 1)
    start = max(ready + 6, 27 if high else 0, 23)
    end = start + _CYCLE * cycles * (1 << high) + 3
    return _Plan(
        n, min(16, 1 << n), phase_bits, cycles, high, forks, read_d, end_acc, start, end
    )


def _program(table: str) -> _Garden:
    """Return the garden of a table of all its inputs, one or more."""
    plan = _plan(len(table).bit_length() - 1)
    garden = _Garden()
    _writers(garden, plan, table)
    for phase in range(plan.phases):
        _reader(garden, plan, phase)
    sig, rg = _sigma(garden, plan)
    _broadcast(garden, plan)
    _bands(garden, plan, sig, rg)
    return garden


def _writers(garden: _Garden, plan: _Plan, table: str) -> None:
    """Rows of 16 entries, a phase a row, then 0 over the bank; J0's clear."""
    for cell in range(plan.cells):
        for one in (0, 1):
            col = 2 * cell + one
            garden.seed(col, str(one))
            ops = ["|"] + ["b"] * cell
            ops += ["|"] * (plan.start - len(ops))
            for step in range(plan.steps):
                band, cycle = plan.entry_cycle(step)
                head = band << plan.high0 | cycle << 4 + plan.phase_bits
                for phase in range(_CYCLE):
                    row = head | phase << 4 | cell
                    mine = phase < plan.phases and row < len(table)
                    ops.append("@" if mine and int(table[row]) == one else "|")
            ops.append("|" if one else "@")
            garden.vine(0, col, "|", ops)
    # J0's clear in the gap left of the readers: value 0, pointer 82.
    col = 2 * plan.cells
    garden.seed(col, "0")
    garden.vine(0, col, "|", ["|", *["d"] * 16, *["|"] * (plan.end - 17), "@"])


def _reader(garden: _Garden, plan: _Plan, phase: int) -> None:
    """A phase's Acc and R: R writes its cycle's entry to 97 or to J0."""
    x = plan.reader0 + 3 * phase
    # Acc, at pointer 1 (X): 0, or F once a broadcast bit differs from own.
    garden.seed(x + 2, "0")
    acc = garden.vine(0, x + 2, "|", ["|", "b"])
    for j, fork in enumerate(plan.forks):
        own = "o" if (phase >> j) & 1 else "|"
        acc = garden.wait(acc, fork)
        garden.vine(fork, x + 2, "|", ["\\", "|", "*", own, "/"])
        acc = garden.vine(fork, x + 2, "|", ["o" if j else "|", *["|"] * 4])
    if plan.forks:
        acc = garden.vine(*acc, ["o"])
    acc = garden.wait(acc, plan.end_acc)
    garden.vine(plan.end_acc, x + 2, "|", ["\\", "|", "|"])
    # R: value d (D, 96), pointer 1 nudged twice by Acc: 60, O's first cycle
    # cell, where no phase bit differs, else 21 in Z; then a cycle's step at
    # each block.
    garden.seed(x, "0")
    ops = ["|", "d", "d"] + ["|"] * (plan.read_d - 3) + ["*", "q", "b"]
    ops += ["|"] * (plan.end_acc + 1 - len(ops)) + ["^", "^"]
    ops += ["b"] * (0 if plan.up(0) else plan.cycles - 1)
    row = garden.vine(0, x, "|", ops)[0]
    read = ["\\", "\\", "|", "q", "^", "*", "q", "d", "^", "@"]
    for step in range(plan.steps):
        block = plan.start + _CYCLE * step + phase - 5
        assert block > row, (block, row)
        garden.vine(row, x, "|", ["|"] * (block - row))
        garden.vine(block, x, "|", read)
        garden.vine(block + 1, x, "|", ["\\", "|", "|", "|", "*", "|", "|", "|"])
        # After the last block R climbs no further; a band's last turns.
        last = step == plan.steps - 1 or step % plan.cycles == plan.cycles - 1
        move = [] if last else ["b" if plan.up(step // plan.cycles) else "d"]
        garden.vine(block, x, "|", ["|", "|", *move])
        row = block + 2 + len(move)


def _sigma(garden: _Garden, plan: _Plan) -> tuple[_State, _State]:
    """Sigma, value 0 at pointer 1, nudged to 16 and then 60 plus the cycle.

    Return it and R_G, which reads G at each band's start.
    """
    x_sig = plan.x_sig
    garden.seed(x_sig, "0")
    garden.seed(x_sig + 1, "0")
    garden.vine(0, x_sig + 1, "|", ["|", "|"])
    cycle0 = 4 + plan.phase_bits
    row, at = garden.horner(x_sig + 7, [plan.bit(cycle0 + j) for j in (3, 2, 1, 0)])
    nudge = max(row + at - x_sig - 2, 6)
    state = garden.vine(row, at, "|", ["\\"] * (at - x_sig - 2))
    state = garden.vine(*garden.wait(state, nudge), ["\\"])
    rg = garden.vine(*state, ["|", "/", "|", "d", "d", "d", "*"])
    assert rg[1] == x_sig + 2, rg
    sig = garden.vine(0, x_sig, "|", ["|", "b", "^", *["|"] * (nudge - 2), "^"])
    return sig, rg


def _broadcast(garden: _Garden, plan: _Plan) -> None:
    """Right of sigma's digit: the phase bits to X in turn, D, the size."""
    xb = plan.x_sig + 9
    for j, fork in enumerate(plan.forks):
        garden.seed(xb, "F")
        garden.seed(xb + 1, plan.bit(4 + j))
        garden.vine(0, xb, "|", ["|"] * fork + ["^", "@"])
        garden.vine(0, xb + 1, "|", ["|"] * (fork + 1))
        xb += 2
    if len(plan.forks) > 1:
        # X's clear, before each later bit.
        garden.seed(xb, "0")
        ops = ["|", "b"]
        for fork in plan.forks[1:]:
            ops += ["|"] * (fork - len(ops)) + ["@"]
        garden.vine(0, xb, "|", ops)
        xb += 2
    # D: the inputs' low hex digit.
    row, at = garden.horner(xb + 6, [plan.bit(j) for j in (3, 2, 1, 0)])
    assert garden.vine(row, at, "|", ["|", "d", "d", "@"])[0] <= plan.read_d
    xb += 8
    garden.seed(xb, _SIZE[0])
    garden.seed(xb + 1, _SIZE[1])
    garden.put(0, xb - 1, "\\")
    garden.put(0, xb, "\\")


def _bands(garden: _Garden, plan: _Plan, sig: _State, rg: _State) -> None:
    """At each band's start R_G reads G and merges with sigma, NOR(0, G) to O.

    The comparators, a high bit each at pointer 12, mark G before it.
    """
    comps = []
    for j in range(plan.high):
        col = plan.comps0 + 2 * j
        garden.seed(col, plan.bit(plan.high0 + j))
        comps.append(garden.vine(0, col, "|", ["|", *["b"] * 12]))
    x_sig = plan.x_sig
    for band in range(plan.bands + 1):
        boundary = plan.start + _CYCLE * plan.cycles * band - 2
        last = band == plan.bands
        sig = garden.wait(sig, boundary)
        garden.put(boundary, x_sig, "/")
        if not last:
            sig = garden.vine(boundary, x_sig, "|", ["\\", "|", "/"])
        rg = garden.wait(rg, boundary - 2)
        garden.vine(boundary - 2, x_sig + 2, "|", ["\\", "|", "o" if last else "*"])
        garden.put(boundary + 1, x_sig + 1, "@")
        rg = garden.vine(boundary - 2, x_sig + 2, "|", ["|", "|", "|", "@"])
        if last:
            garden.vine(*garden.wait(rg, plan.end + 1), ["d", "@", "b", "b", "@"])
            continue
        for j in range(plan.high):
            one = (band >> j) & 1
            state = garden.wait(comps[j], boundary - (12 if one else 5))
            assert state[0] == boundary - (12 if one else 5), (state, boundary)
            mark = ["\\", "|", *["d"] * 7, "^", "@"] if one else ["\\", "|", "^", "@"]
            garden.vine(*state, mark)
            state = garden.wait(state, boundary + 3)
            if band + 1 < plan.bands and ((band + 1) >> j) & 1 != one:
                state = garden.vine(*state, ["o"])
            comps[j] = state


def _constant(value: str) -> _Garden:
    """A constant's one vine writes its 1 to the answer's cell."""
    garden = _Garden()
    garden.seed(0, value)
    garden.vine(0, 0, "|", ["|", "d", "@"] if value == "1" else ["|"])
    garden.seed(3, _SIZE[0])
    garden.seed(4, _SIZE[1])
    garden.put(0, 2, "\\")
    garden.put(0, 3, "\\")
    return garden


def _slots(garden: _Garden) -> dict[int, int]:
    """The input seeds' columns and the inputs they stand for."""
    ground = garden.ground.items()
    return {col: seed[1] for col, seed in ground if isinstance(seed, tuple)}


def _sown(garden: _Garden, n: int, kept: list[int]) -> list[int] | None:
    """Return each input's column, left to right in input order, or None.

    The kept inputs take the garden's slots in turn; an ignored one stands
    alone in a free column before the next slot, where it stops at once.
    """
    slots = sorted(_slots(garden))
    right = max(*garden.ground, *(col for _, col in garden.grid)) + 2

    def free(col: int) -> bool:
        return (
            col not in garden.ground
            and (0, col) not in garden.grid
            and garden.grid.get((0, col - 1)) != "\\"
        )

    columns: list[int] = []
    last = -1
    for i in range(n):
        if i in kept:
            last = slots[len([c for c in columns if c in slots])]
        else:
            nxt = next((c for c in slots if c > last), None)
            cols = range(last + 1, right + n if nxt is None else nxt)
            last = next((c for c in cols if free(c)), -1)
            if last < 0:
                return None
        columns.append(last)
    return columns


def _garden(truth_table: str) -> _Garden:
    """Return the garden of the table read at its essential inputs.

    The slots stand left to right in input order.  The layout is the same for
    every table of its size, so the kept inputs go to the bits in the order of
    their seeds; an ignored input with no free column where its order puts it
    is kept.
    """
    n = _validate_truth_table(truth_table)
    kept = essential_inputs(truth_table, n)
    while True:
        k = len(kept)
        shape = _program("0" * (1 << k)) if kept else _constant(truth_table[0])
        columns = _sown(shape, n, kept)
        if columns is not None:
            break
        kept = sorted({*kept, next(i for i in range(n) if i not in kept)})
    if not kept:
        garden = shape
    else:
        slot = _slots(shape)
        order = [0] * k
        for i in kept:
            order[slot[columns[i]]] = i
        garden = _program(read_at(truth_table, order, n))
    for i, col in enumerate(columns):
        if i not in kept:
            garden.seed(col, ("in", i))
        else:
            assert garden.ground[col] == ("in", slot[col])
            garden.ground[col] = ("in", i)
    return garden


def _layout(truth_table: str) -> TemplateLayout:
    return _drawn(_garden(truth_table))


def _drawn(garden: _Garden) -> TemplateLayout:
    """Draw the garden, its input seeds as slots."""
    height = max(row for row, _ in garden.grid) + 1
    width = max(*garden.ground, *(col for _, col in garden.grid)) + 1
    above = [
        "".join(garden.grid.get((row, col), " ") for col in range(width)).rstrip()
        for row in reversed(range(height))
    ]
    parts: list[str | InputSlot] = [f"{line}\n" for line in above]
    ground = ""
    inputs = sorted(
        (seed[1], col) for col, seed in garden.ground.items() if isinstance(seed, tuple)
    )
    slots = {col for _, col in inputs}
    assert [i for i, _ in inputs] == list(range(len(inputs)))
    assert [col for _, col in inputs] == sorted(slots), "inputs out of order"
    for col in range(max(garden.ground) + 1):
        seed = garden.ground.get(col, " ")
        if col in slots:
            parts += [ground, _INPUT]
            ground = ""
        else:
            ground += str(seed)
    parts.append(ground)
    return layout_fragments(tuple(part for part in parts if part != ""))


def vines(truth_table: str) -> str:
    """Return the program with every input 0 (the template's zero fill)."""
    return _layout(truth_table).source.replace("$", PAIR[0])


def vines_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)


def vines_balance_request(request: BalanceRequest) -> TemplateLayout:
    """The default layout: every row's columns are fixed by the vines."""
    return request.template_source()
