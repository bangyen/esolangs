"""The bound of docs/proofs/cod-halting-decidable.md, checked against real runs."""

from __future__ import annotations

import random
from collections import Counter
from itertools import permutations

import pytest

from esolangs.exceptions import HaltError, ProgramError
from esolangs.languages.cod.interpreter import (
    _advance,
    _Cod,
    _Image,
    _parse,
    run,
)
from esolangs.languages.cod.tests.cod_compiler import (
    classify,
    compare,
    parity,
    readers,
    total,
)
from esolangs.languages.cod.tests.cod_decide import decide
from esolangs.languages.cod.tests.cod_model import ponds
from esolangs.runtime.io import ScriptedIO

LOOP = "~~~~~\n~>  ~\n~ ~ ~\n~   ~\n~~~~~"
BOUNCE = "~~~~~~~\n~>)(--~\n~~~~~~~"


def all_die(image: _Image, bound: int) -> bool:
    """Whether every cod dies, from the finite graph of ``|value| <= bound``.

    Walks each cod alone, depth first; False too if one meets an error.
    """
    done: set[_Cod] = set()
    for start in image.start:
        path, open_cods = [(start, iter([start]))], set()
        while path:
            cod, children = path[-1]
            child = next(children, None)
            if child is None:
                path.pop()
                open_cods.discard(cod)
                done.add(cod)
            elif child in open_cods or abs(child[3]) > bound:
                return False  # a repeat, or a climb that repeats a state
            elif child not in done:
                try:
                    after, _ = _advance((child,), image, ())
                except (ProgramError, HaltError):
                    return False
                open_cods.add(child)
                path.append((child, iter(after)))
    return True


def _run(image: _Image) -> str:
    state = image.start
    for _ in range(1000):
        if not state:
            return "dead"
        try:
            state, _ = _advance(state, image, ())
        except (ProgramError, HaltError) as error:
            return "met" if "meet" in str(error) else "error"
    return "alive"


@pytest.mark.medium
def test_the_bounded_graph_decides_whether_every_cod_dies() -> None:
    seen: Counter[tuple[bool, str]] = Counter()
    wrong = 0
    for source, _ in ponds(1, 3000, [LOOP, BOUNCE]):
        if "." in source:
            continue
        try:
            image = _parse(source)
        except ProgramError:
            continue
        states = 4 * sum(ch != "~" for row in image.grid for ch in row)
        dies, end = all_die(image, states), _run(image)
        assert end != ("alive" if dies else "dead"), source
        assert not (dies and end == "error"), source
        seen[dies, end] += 1
        # Control: a bound of 0 calls every cod that counts immortal.
        wrong += end == "dead" and not all_die(image, 0)
    assert seen[True, "dead"] > 600
    assert seen[False, "alive"] > 150
    assert wrong > 200


def sorter(count: int, depth: int = 10) -> str:
    """Return a program that reads odd numbers and prints their order.

    Each cod reads one, loses 2 a round between two ``_`` and leaves by the right
    one at 0.  It then prints which number it was, so the least comes first.
    """
    width = 7 * count + 2
    cells: dict[tuple[int, int], str] = {}
    for i in range(count):
        # From the right, each one's way out passes below those before it.
        left, out = 6 * (count - 1 - i) + 1, 3 + i * (depth + 3)
        bottom = out + depth + 1
        down, up = left + 2, left + 4
        cells |= {(row, left + 1): "." for row in range(3)}
        cells |= {(row, down): " " for row in range(2, bottom + 1)}
        cells |= {(row, up): " " for row in range(out, bottom + 1)}
        cells |= {(out, col): " " for col in range(up, width)}
        cells |= {(out, width - 4 - k): ")" for k in range(count - i)}
        cells |= {(out, width - 1 - k): "-" for k in range(3)}
        cells |= {(2, left): ">", (bottom, down + 1): "("}
        cells |= {(out + 1, down): "_", (out + 1, up): "_"}
    height = max(row for row, _ in cells) + 2
    return "\n".join(
        "".join(cells.get((row, col), "~") for col in range(width))
        for row in range(height)
    )


def _orders(depth: int) -> int:
    """Count the triples of odd numbers up to 13 that come out in order."""
    code, right = sorter(3, depth), 0
    for numbers in permutations(range(1, 14, 2), 3):
        io = ScriptedIO("\n".join(map(str, numbers)) + "\n")
        run(code, io)
        order = sorted(range(3), key=numbers.__getitem__)
        right += io.getvalue() == "".join(str(i + 1) for i in order)
    return right


def test_three_cods_sort_three_numbers() -> None:
    assert _orders(10) == 7 * 6 * 5
    # Control: rounds too short to make up for the longer ways out.
    assert _orders(1) < 7 * 6 * 5


def _ends(code: str, numbers: list[int], ticks: int) -> str:
    """Run for at most ``ticks``: "halt", "error" or "alive"."""
    image, feed = _parse(code), list(numbers)
    state = image.start
    for _ in range(ticks):
        if not state:
            return "halt"
        try:
            k = readers(state, image)
            if k > len(feed):
                return "error"
            state, _ = _advance(state, image, feed[:k])
            feed = feed[k:]
        except (ProgramError, HaltError):
            return "error"
    return "alive"


def _cases() -> list[tuple[str, list[int], int]]:
    """Programs and inputs, many far past the exact bound, with a tick cap."""
    rng = random.Random(1)
    cases = []
    for source, stdin in ponds(1, 150, [LOOP, BOUNCE]):
        try:
            _parse(source)
        except ProgramError:
            continue
        scale = rng.choice((1, 3, 60, 400, 2000))
        cases.append((source, [int(t) * scale for t in stdin.split()], 20_000))
    for x in (3001,):
        cases += [
            (compare(1, 2, 3), [x, rng.randint(-50, 4000)], 10**6),
            (classify("01", "110"), [x], 10**6),
            (total(), [2 * x, 2 * x + 1, 2 * x + 3], 10**6),
            (parity(), [x, 2 * x + 1, x | 1], 10**6),
            (sorter(3, 5), [rng.randrange(1, x, 2) for _ in range(3)], 10**6),
        ]
    return cases


@pytest.mark.medium
def test_halting_is_decided_in_polynomial_time() -> None:
    wrong = blind_wrong = 0
    ends: Counter[str] = Counter()
    for nth, (code, numbers, ticks) in enumerate(_cases()):
        end = _ends(code, numbers, ticks)
        ends[end] += 1
        # Values cross a low bound far more often than the one of the proof.
        low = 4 * sum(ch not in "~\n" for ch in code) + 1
        ways: list[tuple[int | None, bool]] = [(low, False), (low, True)]
        if nth % 10 == 0:
            ways.append((None, False))
        for bound, blind in ways:
            got, _ = decide(code, numbers, bound=bound, blind=blind)
            miss = got != end and not (end == "alive" and got != "halt")
            wrong += miss and not blind
            blind_wrong += miss and blind
    assert wrong == 0
    assert min(ends.values()) > 10
    # Control: jumping past crossings, as if large values never came back to 0.
    assert blind_wrong > 2


#: For each state, what it adds, the next ones, and those if the value is then 0.
type _Counter = list[tuple[int, tuple[int, ...], tuple[int, ...]]]


def _crossings(machine: _Counter, cods: list[tuple[int, int]], bound: int) -> int:
    """Count the loops of ``decide`` that end at a crossing, in 2,000 ticks."""
    state = [(at, value, abs(value) > bound) for at, value in cods]
    count = 0
    for _ in range(2000):
        after = []
        crossed = False
        for at, old, high in state:
            add, to, on_zero = machine[at]
            value = old + add
            crossed |= high and not value
            big = high or abs(value) > bound
            after += [(way, value, big) for way in (to if value else on_zero)]
        state = after
        if crossed:
            count += 1
            state = [(at, value, abs(value) > bound) for at, value, _ in state]
        if len({at for at, *_ in state}) < len(state) or not state:
            break  # a meeting, or the end
    return count


def _check_counter_machines() -> None:
    """Require few loops between reads with the wide bound."""
    rng = random.Random(0)
    crossed = 0
    for _ in range(300):
        size = rng.randint(2, 8)
        machine: _Counter = []
        for _ in range(size):
            to = tuple(rng.sample(range(size), 1 if rng.random() < 0.7 else 2))
            on_zero = rng.choice(((), to, (rng.randrange(size),)))
            machine.append((rng.choice((-1, -1, 0, 1)), to, on_zero))
        bound = (size + 1) ** 2
        high = [(at, rng.randint(bound, 3 * bound)) for at in range(size)]
        count = _crossings(machine, rng.sample(high, rng.randint(1, 2)), bound)
        crossed += count > 0
        assert count <= 2 * size
    assert crossed > 20
    # Control: a cod circles 3 states and sheds copies that fall round 4 others.
    rings: _Counter = [(0, (1, 3), (1, 3)), (0, (2,), (2,)), (0, (0,), (0,))]
    rings += [(-1, (3 + (at + 1) % 4,), ()) for at in range(4)]
    assert _crossings(rings, [(0, 9)], bound=8) > 200
    assert _crossings(rings, [(0, 65)], bound=64) == 0


def test_the_loop_count_depends_on_the_program_not_the_numbers() -> None:
    _check_counter_machines()
    for power in (10, 300):
        big = 10**power
        cases = [
            (compare(1, 2, 3), [big + 1, big // 2], "halt"),
            (total(), [2 * big, big + 1, big + 3], "halt"),
            (sorter(3), [big + 1, big + 3, 3 * big + 1], "halt"),
            (compare(1, 1, 0), [-big, 3], "forever"),
        ]
        for code, numbers, end in cases:
            got, loops = decide(code, numbers)
            assert got == end
            assert loops <= 10
    # A value cycling 0, 1, 2 is decided at once with the wide bound.
    hover = (
        "~~~~~~~~~\n~>))+(( ~\n~ ~~ ~~ ~\n~ ~~-~~ ~\n~ ~~~~~ ~\n~       ~\n~~~~~~~~~"
    )
    assert _ends(hover, [], 5000) == "alive"
    assert decide(hover, []) == ("forever", 0)
    # Control: classes of only -1, 0 and 1 see a crossing every lap.
    with pytest.raises(AssertionError, match="too many loops"):
        decide(hover, [], bound=1, loops=100)
