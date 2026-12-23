"""Clockwise is weaker than one counter: docs/proofs/weaker-classes.md#clockwise.

Its halting is L-hard: docs/proofs/halting-cost.md#one-counter.
"""

from __future__ import annotations

import random
from collections import deque

from esolangs.languages.clockwise.interpreter import _Machine, move
from esolangs.runtime.io import ScriptedIO
from tests.support.lasso import Lasso
from tests.support.stack_machine import run_machine


def _halts(rows: list[str]) -> bool:
    """Decide a program by its accumulator, a stack with a sign."""
    machine = _Machine(rows, ScriptedIO("0"))
    lasso = Lasso()
    while not machine.halted:
        *control, value, out, offset = machine._core
        # A parity test reads the last bit, which the height alone does not show.
        key = *control, out, offset, (value > 0) - (value < 0), value % 2
        if lasso.closes(key, abs(value)):
            return False
        try:
            machine.step()
        except ValueError:
            return True
    return True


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


def test_an_accumulator_that_grows_forever_is_a_repeat() -> None:
    assert not _halts([" ?+R", "    ", " R R"])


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
