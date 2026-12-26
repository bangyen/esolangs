"""Clockwise is weaker than one counter: docs/proofs/weaker-classes.md#clockwise.

Its halting is L-hard: docs/proofs/halting-cost.md#one-counter.
"""

from __future__ import annotations

import itertools
import random
from collections import deque
from collections.abc import Callable, Sequence
from functools import partial

import pytest

from esolangs.languages.clockwise.interpreter import _Machine, move
from esolangs.runtime.io import ScriptedIO
from tests.support.lasso import Lasso
from tests.support.stack_machine import run_machine


def _halts(rows: list[str]) -> bool:
    """Decide a program on the input ``0`` by its accumulator, a stack with a sign."""
    return _repeats_at(rows, (0, 1, 1, 0, 0, 0, 0)) is None


def _repeats_at(rows: list[str], bits: Sequence[int]) -> int | None:
    """Return the accumulator where the run on ``bits`` is seen to repeat, or None."""
    machine = _Machine(rows, ScriptedIO(""))
    machine._bits = tuple(map(str, bits))
    lasso = Lasso()
    while not machine.halted:
        *control, value, out, offset = machine._core
        # A parity test reads the last bit, which the height alone does not show.
        key = *control, out, offset, (value > 0) - (value < 0), value % 2
        if lasso.closes(key, abs(value)):
            return value
        try:
            machine.step()
        except ValueError:
            return None
    return None


def test_every_program_halts_or_repeats() -> None:
    rng = random.Random(0)
    count = [0, 0]
    for _ in range(5000):
        size = rng.randint(4, 6)
        rows = [rng.choices("+-R?!.; S", (3, 1, 3, 3, 2, 1, 1, 6, 1), k=size)]
        rows += [rng.choices("+-R?!  ", k=size) for _ in range(size - 1)]
        # A ring of turns keeps more of the runs inside.
        for row, col in ((0, -1), (-1, -1), (-1, 0)):
            rows[row][col] = "R"
        count[_halts(["".join(row) for row in rows])] += 1
    assert min(count) > 20, count


def test_no_two_places_lead_to_the_same_one() -> None:
    """For a fixed accumulator each step is one-to-one on cells and headings."""
    rng = random.Random(0)
    for value in (-3, 0, 1, 2) * 100:
        rows = ["".join(rng.choices("+-R?!.; S", k=6)) for _ in range(6)]
        places = [
            move(row, col, heading, rows, value)[:3]
            for row in range(6)
            for col in range(6)
            for heading in range(4)
        ]
        assert len(set(places)) == len(places)


#: The ring counts up by 2 at a 3 (0110011) and down by 2 at a 0 (0110000).
COMPARE = [" .?.....+.-.R", "             ", "R ?         R"]


def test_it_compares_two_counts() -> None:
    """``3^i 0^j`` halts iff ``i <= j``, which no finite machine decides."""
    for i in range(1, 11):
        for j in range(1, 11):
            machine = _Machine(COMPARE, ScriptedIO("3" * i + "0" * j))
            end = run_machine(machine, 20_000)
            assert end == ("halt" if i <= j else "limit"), (i, j)


#: Four reads a round, so an 8-bit character always meets them at the same bits.
DRIFT = ["  ?.+..+.--R", "            ", "R ?        R"]


def _peak(char: str, count: int) -> int:
    """Return the greatest accumulator of a run on ``char^n 0 char^n 1`` that halts."""
    machine = _Machine(DRIFT, ScriptedIO(f"{char * count}0{char * count}1"))
    peak = 0
    for _ in range(20_000):
        if machine.halted:
            return peak
        machine.step()
        peak = max(peak, abs(machine.acc))
    raise AssertionError("did not halt")


def test_the_bound_needs_characters_of_seven_bits() -> None:
    """The second run of an 8-bit character starts 7 bits off, and undoes the first."""
    assert _peak("\xaa", 100) > 4 * _peak("\xaa", 20) > 200
    # Control: ASCII characters.
    for char in "%.4AGNRTXgi":
        assert _peak(char, 100) == _peak(char, 20) <= 5


def compile_path(to: list[list[int]], goal: int) -> list[str]:
    """Return a program that halts iff the path from node 0 comes to ``goal``.

    ``to`` has one way out of each node, or two that a bit of the input picks from, and
    then the program halts iff the input picks a path that does.  A node is a row that
    runs left.  An edge comes down on it with a number that is not 0, so ``?`` turns it
    there, and one that came in further right goes straight on with a 0.
    """
    edges: list[tuple[int | None, int]] = [(None, 0)]
    first, left = 2 * sum(map(len, to)) + 3, 3 * len(to) + 2
    cells = {(first + goal, 0): "R"}
    for node, ways in enumerate(to):
        if node != goal:
            # The left end is the way for a 0, and the ``?`` the one for a 1.
            edges += [(3 * node + 1 + bit, into) for bit, into in enumerate(ways)]
            for at, char in enumerate("R?."[: 2 * len(ways) - 1]):
                cells[first + node, 3 * node + 1 + at] = char
    for at, (out, into) in enumerate(edges):
        col, row = left + 2 * at, 2 * at
        cells |= {(row, col): "R", (row + 1, col): "+"}
        cells |= {(first + into, col): "?", (first + into, col - 1): "S"}
        if out is not None:
            cells[row, out] = "R"
    width = left + 2 * len(edges)
    return [
        "".join(cells.get((row, col), " ") for col in range(width))
        for row in range(first + len(to))
    ]


def test_a_path_in_a_graph_compiles() -> None:
    rng = random.Random(0)
    count = [0, 0]
    for _ in range(300):
        size = rng.randint(2, 9)
        to = [rng.randrange(size) for _ in range(size)]
        goal, at = rng.randrange(size), 0
        for _ in range(size):
            at = at if at == goal else to[at]
        machine = _Machine(compile_path([[node] for node in to], goal), ScriptedIO())
        seen = set()
        while not machine.halted and machine.state not in seen:
            seen.add(machine.state)
            machine.step()
        assert machine.halted == (at == goal), (to, goal)
        count[at == goal] += 1
    assert min(count) > 100, count


def _bits_that_halt(rows: list[str], cap: int = 40) -> str | None:
    """Return bits, each read once, on which a program halts, if there are any.

    The accumulator goes to ``cap`` at most.
    """
    start = 0, 0, 0, 0
    seen = {start}
    queue = deque([(start, "")])
    while queue:
        (row, col, heading, value), bits = queue.popleft()
        if row == col == 0 and heading:
            return bits
        try:
            row, col, heading, char = move(row, col, heading, rows, value)
        except ValueError:
            continue
        ways = [(value, bits)]
        if char == ".":
            ways = [((value | 1) - 1 + bit, f"{bits}{bit}") for bit in (0, 1)]
        elif char in "+-S":
            ways = [({"+": value + 1, "-": value - 1, "S": 0}[char], bits)]
        for number, read in ways:
            state = row, col, heading, number
            if abs(number) <= cap and state not in seen:
                seen.add(state)
                queue.append((state, read))
    return None


def _text(bits: str) -> str:
    """Return the characters of ``bits``, filled up with 0s."""
    bits += "0" * (-len(bits) % 7)
    return "".join(chr(int(bits[at : at + 7], 2)) for at in range(0, len(bits), 7))


def _ends(rows: list[str], text: str) -> bool:
    try:
        return run_machine(_Machine(rows, ScriptedIO(text)), 300) == "halt"
    except ValueError:
        return False


@pytest.mark.medium
def test_an_input_that_halts_need_be_read_only_once() -> None:
    rng = random.Random(0)
    texts = [chr(code) for code in range(128)] + ["*U*", "U*", "\x7f\x00"]
    count = [0, 0]
    for _ in range(1500):
        size = rng.randint(4, 6)
        rows = [rng.choices("+-R?!. S", (3, 1, 3, 3, 2, 4, 1, 6), k=size)]
        rows += [rng.choices("+-R?!.  ", k=size) for _ in range(size - 1)]
        for row, col in ((0, -1), (-1, -1), (-1, 0)):
            rows[row][col] = "R"
        lines = ["".join(row) for row in rows]
        bits = _bits_that_halt(lines)
        # Those that halt without a read do so on every input.
        if bits:
            assert _ends(lines, _text(bits)), (lines, bits)
        elif bits is None:
            assert not any(_ends(lines, text) for text in texts), lines
        count[bool(bits)] += 1
    assert min(count) > 50, count


def test_the_input_picks_a_path_in_a_graph() -> None:
    rng = random.Random(0)
    count = [0, 0]
    for _ in range(100):
        size = rng.randint(3, 9)
        # Sparse enough that some goals are out of reach.
        to = [[rng.randrange(size) for _ in range(2)] for _ in range(size)]
        goal, reached = rng.randrange(1, size), {0}
        for _ in range(size):
            reached |= {into for node in reached if node != goal for into in to[node]}
        rows = compile_path(to, goal)
        bits = _bits_that_halt(rows)
        assert (bits is not None) == (goal in reached), (to, goal)
        if bits:
            machine = _Machine(rows, ScriptedIO(_text(bits)))
            assert run_machine(machine, 50_000) == "halt"
        count[bits is not None] += 1
    assert min(count) > 10, count


#: Eight reads a round.  It goes on round the ring on the left while the accumulator
#: is not 0, and then halts if the seventh bit from there is a 0.
EQUAL = [
    ".S      R            ",
    " R    ..?.......!-?+R",
    "        -         R R",
    "        -            ",
    "        -            ",
    "        .            ",
    "        .            ",
    "        +            ",
    " R+..+..R            ",
    "R               R    ",
]


def test_it_tells_equal_runs_of_an_8_bit_character() -> None:
    """With p > q the tests see the same numbers for each p - q, and more for more."""

    def halts(p: int, q: int, steps: int) -> bool:
        text = "\xaa" * p + "!" + "\xaa" * q + '"'
        end = run_machine(_Machine(EQUAL, ScriptedIO(text)), steps)
        assert end in ("halt", "limit")
        return end == "halt"

    for p in range(1, 11):
        for q in range(1, 11):
            assert halts(p, q, 5000) == (p == q), (p, q)
    assert halts(100, 100, 20_000)


def test_a_longer_first_run_gains_in_every_round_of_the_input() -> None:
    """After four rounds of the input the program is at the same place again."""
    for more in (1, 2, 5):
        text = "\xaa" * (1 + more) + '!\xaa"'
        machine = _Machine(EQUAL, ScriptedIO(text))
        bits = len(machine.inp)
        seen: list[list[tuple[int, int]]] = [[]]
        offset = 0
        while len(seen) <= 9:
            row, col, heading, value, _, now = machine._core
            if now < offset:
                seen.append([])
            offset = now
            if (row, col, heading) == (1, 8, 0):
                assert value > 0
                seen[-1].append((now, value))
            machine.step()
        assert 4 * bits % 8 == 0
        for early, late in zip(seen[1:5], seen[5:9], strict=True):
            gains = {
                (then[0] - was[0], then[1] - was[1])
                for was, then in zip(early, late, strict=True)
            }
            assert gains == {(0, 16 * more - 4)}


def _runs_on(rows: list[str], cap: int = 40) -> bool:
    """Return whether some bits, each read when it comes, keep the program running.

    Every input gives such bits, so if none do, no input runs forever.
    """
    graph: dict[tuple[int, int, int, int], list[tuple[int, int, int, int]]] = {}
    todo = [(0, 0, 0, 0)]
    while todo:
        state = todo.pop()
        if state in graph:
            continue
        row, col, heading, value = state
        graph[state] = []
        if row == col == 0 and heading:
            continue
        try:
            row, col, heading, char = move(row, col, heading, rows, value)
        except ValueError:
            continue
        values = [value]
        if char == ".":
            values = [(value | 1) - 1 + bit for bit in (0, 1)]
        elif char in "+-S":
            values = [{"+": value + 1, "-": value - 1, "S": 0}[char]]
        assert all(abs(number) <= cap for number in values)
        graph[state] = [(row, col, heading, number) for number in values]
        todo += graph[state]
    # A finite graph has an endless path iff taking away each state whose
    # successors are all gone leaves some.
    before: dict[tuple[int, int, int, int], list[tuple[int, int, int, int]]] = {}
    for state, after in graph.items():
        for other in set(after):
            before.setdefault(other, []).append(state)
    waiting = {state: len(set(after)) for state, after in graph.items()}
    gone = [state for state, count in waiting.items() if not count]
    for state in gone:
        for earlier in before.get(state, []):
            waiting[earlier] -= 1
            if not waiting[earlier]:
                gone.append(earlier)
    return len(gone) < len(graph)


def test_an_input_that_runs_forever_picks_a_path() -> None:
    """A graph without cycles but one at a node ``last``, and the goal past the rest.

    The control is the same graph without that cycle.
    """
    rng = random.Random(2)
    count = [0, 0]
    for _ in range(60):
        size = rng.randint(3, 8)
        last = rng.randrange(1, size)
        to = [
            [rng.randint(node + 1, size) for _ in range(rng.randint(1, 2))]
            for node in range(size)
        ]
        to[last] = [last]
        reached = {0}
        for _ in range(size):
            reached |= {into for node in reached if node < size for into in to[node]}
        rows = compile_path([*to, [size]], size)
        runs = _runs_on(rows)
        assert runs == (last in reached), (to, last)
        to[last] = [size]
        assert not _runs_on(compile_path([*to, [size]], size))
        count[runs] += 1
    assert min(count) > 15, count


type _Place = tuple[int, int, int]
#: A place, the accumulator and how many bits were read, modulo the cycle's.
type _Config = tuple[int, int, int, int, int]


def _apply(cell: str, value: int, bit: int) -> int:
    if cell in "+-":
        return value + (1 if cell == "+" else -1)
    if cell == ".":
        return (value | 1) - 1 + bit
    return 0 if cell == "S" else value


def _lap(rows: list[str], place: _Place) -> list[str] | None:
    """Return the cells left going round from ``place`` away from 0, if it closes."""
    cells, (row, col, heading) = [], place
    while not (row == col == 0 and heading):
        try:
            row, col, heading, cell = move(row, col, heading, rows, 1)
        except ValueError:
            return None
        cells.append(cell)
        if (row, col, heading) == place:
            return cells
    return None


def _values(
    cells: list[str], start: int, bit: Callable[[int], int]
) -> list[int] | None:
    """Return the accumulator after each cell over six laps, or None at a 0."""
    values, reads, value = [], 0, start
    for cell in cells * 6:
        value = _apply(cell, value, bit(reads))
        reads += cell == "."
        if value == 0:
            return None
        values.append(value)
    return values


def _one(read: int, *, at: int, bit: int, best: int) -> int:
    return bit if read == at else best


def _allowed(cells: list[str], sign: int) -> list[tuple[bool, bool]] | None:
    """Return which bits each read of the cycle may take, or None if none keep it.

    Above 0 the run reading 1s stays above every other, below it the one reading
    0s, as each step is monotone.  Its parity settles after one lap.  If it gains
    from there, any bits do; if not, a bit must leave the run as it is.
    """
    best, reads = int(sign > 0), cells.count(".")
    ahead = _values(cells, sign, lambda _: best)
    if "S" in cells or ahead is None:
        return None
    laps = ahead[len(cells) - 1 :: len(cells)]
    gain = (laps[2] - laps[0]) * sign
    if gain < 0:
        return None
    if gain or not reads:
        return [(True, True)]
    allowed = [(False, False)] * (2 * reads)
    for at in range(reads, 3 * reads):
        kept = [
            _values(cells, sign, partial(_one, at=at, bit=bit, best=best))
            for bit in (0, 1)
        ]
        allowed[at % (2 * reads)] = (
            kept[0] is not None and kept[0][-1] == ahead[-1],
            kept[1] is not None and kept[1][-1] == ahead[-1],
        )
    return allowed


def _reach(
    rows: list[str], place: _Place, sign: int, allowed: list[tuple[bool, bool]]
) -> list[int] | None:
    """Return bits, each read once, that bring the run into ``place`` at ``sign``.

    A bit read as the ``n``th must be allowed at read ``n - m`` of the cycle, ``m``
    the number read before it starts, as the cycle reads it again there.
    """
    size = len(allowed)
    for ahead in range(size):
        start: _Config = (0, 0, 0, 0, 0)
        came: dict[_Config, tuple[_Config, int | None]] = {}
        todo = deque([start])
        while todo:
            now = todo.popleft()
            row, col, heading, value, reads = now
            if row == col == 0 and heading:
                continue
            try:
                row, col, heading, cell = move(row, col, heading, rows, value)
            except ValueError:
                continue
            for bit in (0, 1) if cell == "." else (None,):
                if bit is not None and not allowed[(reads - ahead) % size][bit]:
                    continue
                after = _apply(cell, value, bit or 0)
                then = (row, col, heading, after, (reads + (bit is not None)) % size)
                # A cap for these grids; the proof's bound on the peak is K (K + 1).
                if abs(after) > 60 or then in came or then == start:
                    continue
                came[then] = (now, bit)
                todo.append(then)
                if value == 0 and after == sign and then == (*place, sign, ahead):
                    bits: list[int] = []
                    while then != start:
                        then, was = came[then]
                        bits += [] if was is None else [was]
                    return bits[::-1]
    return None


def _ends_away_from_0(rows: list[str]) -> tuple[int, ...] | None:
    """Return bits on which the run ends going round a cycle away from 0, if any."""
    for row, col, heading in itertools.product(
        range(len(rows)), range(len(rows[0])), range(4)
    ):
        cells = _lap(rows, (row, col, heading))
        for sign in (1, -1) if cells else ():
            allowed = _allowed(cells or [], sign)
            bits = allowed and _reach(rows, (row, col, heading), sign, allowed)
            if allowed and bits is not None:
                pad = -len(bits) % len(allowed) + 64 * len(allowed)
                return (*bits, *[int(sign > 0)] * pad)
    return None


type _Read = tuple[int, int, int, int]


def _settle(rows: list[str], config: _Read) -> _Read | str:
    """Return where the run next reads, or ``halt``, or ``loop`` if it never does."""
    seen = set()
    row, col, heading, value = config
    while (row, col, heading, value) not in seen:
        if row == col == 0 and heading:
            return "halt"
        if 0 <= row < len(rows) and 0 <= col < len(rows[0]) and rows[row][col] == ".":
            return row, col, heading, value
        seen.add((row, col, heading, value))
        try:
            row, col, heading, cell = move(row, col, heading, rows, value)
        except ValueError:
            return "halt"
        value = _apply(cell, value, 0)
        assert abs(value) <= 400, "it grows, but ends no run away from 0"
    return "loop"


def _forever_on_some_input(rows: list[str]) -> tuple[int, ...] | None:
    """Return bits that run the program forever, if there are any.

    If no run ends away from 0, every stretch stays under a bound, so the
    program is a finite machine on its reads.  Bits ``w`` that run it forever
    can be repeated until they take the first read to some ``r`` and ``r`` to
    itself, so a search over pairs of reads finds them.
    """
    bits = _ends_away_from_0(rows)
    if bits is not None:
        return bits
    first = _settle(rows, (0, 0, 0, 0))
    if isinstance(first, str):
        return (0,) if first == "loop" else None
    reads: list[_Read | str] = [first]
    todo, after = [first], {}
    while todo:
        row, col, heading, value = config = todo.pop()
        for bit in (0, 1):
            try:
                row2, col2, heading2, cell = move(row, col, heading, rows, value)
                then = _settle(rows, (row2, col2, heading2, _apply(cell, value, bit)))
            except ValueError:
                then = "halt"
            after[config, bit] = then
            if then not in reads:
                reads.append(then)
                if not isinstance(then, str):
                    todo.append(then)
    number = {config: at for at, config in enumerate(reads)}
    steps = [
        tuple(number[c if isinstance(c, str) else after[c, bit]] for c in reads)
        for bit in (0, 1)
    ]
    found = []
    for goal in range(len(reads)):
        if reads[goal] == "halt":
            continue
        # The first read may be the goal, so the word starts with one bit.  A
        # halt leads only to itself, so a pair that halts never reaches the goal.
        words: dict[tuple[int, int], tuple[int, ...]] = {}
        start: tuple[tuple[int, int], tuple[int, ...]] = ((0, goal), ())
        queue = deque([start])
        while queue and (goal, goal) not in words:
            (one, two), word = queue.popleft()
            for bit, step in enumerate(steps):
                pair = step[one], step[two]
                if pair not in words:
                    words[pair] = (*word, bit)
                    queue.append((pair, words[pair]))
        if (goal, goal) in words:
            found.append(words[goal, goal])
    if found:
        return min(found, key=len)
    return None


#: Their accumulator's parity changes in the first lap, so its gain from the start
#: is 1 but from the first lap 0, and no bits keep them away from 0.  The first two
#: of 4,000,000 random grids that a gain from the start gets wrong.
_PARITY_TRAPS = (
    [".R+?S!", "R..!.!", "?R-R -"],
    ["..+-R", ".! R?", "!!-+!", "+- .-", "!? RR"],
)


#: Bits chosen freely keep these running, but each needs a first bit that never
#: comes round again, as in ``1 0 0 0 ...``, so no input does.
_NO_INPUT = (
    [".!.!", "-R?R"],
    [".!.R", "+R !"],
    [".!.?", "?!.R"],
    ["SR!!", "!.?-", "RRR+"],
    [" R!", "R.R", "R!?"],
)


def _needs(period: int) -> list[str]:
    """Return a ring that runs forever only on ``0^(period - 1) 1``, again and again."""
    top = " ?" + "S.?" * (period - 1) + "S.!R"
    return [top, " +".ljust(len(top)), " R".ljust(len(top) - 1) + "R"]


@pytest.mark.medium
def test_whether_some_input_runs_forever_is_decided() -> None:
    """docs/proofs/halting-cost.md#forever-on-some-input, against every short input.

    An answer's bits run forever.  If a run on bits of up to 6 repeats away from
    0 one ends away from 0, and if any repeats there is an answer.  Programs are
    kept if bits of up to 2 run forever.
    """
    for rows in _PARITY_TRAPS:
        assert _ends_away_from_0(rows) is None
    for rows in _NO_INPUT:
        assert _runs_on(rows), rows
        assert _forever_on_some_input(rows) is None, rows
    for period in (3, 9):
        assert _forever_on_some_input(_needs(period)) == (0,) * (period - 1) + (1,)
    rng = random.Random(3)
    count = [0, 0]
    while min(count) < 40:
        size, width = rng.randint(2, 6), rng.randint(2, 6)
        weights = (3, 3, 4, 3, 3, 3, 1, 4)
        rows = ["".join(rng.choices("+-R?!.S ", weights, k=width)) for _ in range(size)]
        if all(_repeats_at(rows, w) is None for w in ((0,), (1,), (0, 1), (1, 0))):
            continue
        short = [w for n in range(1, 7) for w in itertools.product((0, 1), repeat=n)]
        ends = {_repeats_at(rows, w) for w in short} - {None}
        bits = _ends_away_from_0(rows)
        assert (bits is not None) >= (ends != {0}), rows
        if bits is not None:
            assert _repeats_at(rows, bits) not in (None, 0), rows
        some = _forever_on_some_input(rows)
        assert some is not None, rows
        assert _repeats_at(rows, some) is not None, rows
        count[bits is not None] += 1
