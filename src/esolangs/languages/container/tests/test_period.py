"""The period decode by itself, whatever the default race ships."""

import random

import pytest

from esolangs.languages.container.generator import (
    _WINDOW,
    _cheapest_stops,
    _period_program,
    container,
    input_weights,
)
from esolangs.languages.container.interpreter import _Machine
from tests.support.event_io import ReadFirstIO, count_steps


@pytest.mark.parametrize("n", [4, 5, 8])
@pytest.mark.parametrize("s", [2, 3])
def test_period_decode_reads_every_input(n: int, s: int) -> None:
    rng = random.Random(1847 * n + s)
    table = f"{rng.getrandbits(1 << n):0{1 << n}b}"
    program = _period_program(n, *input_weights(table, n), s, 10**9)
    assert program is not None, "every word's pattern is in the window"
    _assert_rows(program, table, n, rng)


@pytest.mark.parametrize("ignored", [0, 3, 5])
def test_period_decode_reads_an_ignored_input(ignored: int) -> None:
    """The readings that keep an ignored input reach the route too."""
    n, rng = 6, random.Random(ignored)
    bit = 1 << n - 1 - ignored
    table = "".join(
        f"{rng.getrandbits(1 << n):0{1 << n}b}"[row & ~bit] for row in range(1 << n)
    )
    program = container(table)
    assert "-1 PRINT>=1" in program, "the period decode ships"
    _assert_rows(program, table, n, rng)


def _assert_rows(program: str, table: str, n: int, rng: random.Random) -> None:
    for row in {0, (1 << n) - 1, *rng.sample(range(1 << n), min(6, 1 << n))}:
        io = ReadFirstIO(f"{row:0{n}b}!", expected=n)
        # Reads, then the window, then at most one period past it.
        count_steps(_Machine(program.splitlines(), io), (1 << n) + _WINDOW + 64)
        assert io.getvalue() == table[row]
        assert io.input_char() == ord("!")


def test_period_decode_cannot_beat_a_short_program() -> None:
    """Under the least length a changed word needs, nothing is built."""
    table = f"{random.Random(8).getrandbits(256):0256b}"
    assert _period_program(8, *input_weights(table, 8), 3, 10**9)
    assert _period_program(8, *input_weights(table, 8), 3, 100) is None


def _brute(choices: list[list[int]]) -> list[int]:
    """The plain shortest path: every earlier stop time, in order."""
    costs = {stop: len(str(stop)) for stop in choices[0]}
    back = []
    for choice in choices[1:]:
        new, links = {}, {}
        for stop in choice:
            new[stop], links[stop] = min(
                (cost + (0 if v == stop else len(str(stop - v)) + 1), v)
                for v, cost in costs.items()
            )
        back.append(links)
        costs = new
    stop = min(costs, key=lambda k: (costs[k], k))
    chain = [stop]
    for links in reversed(back):
        stop = links[stop]
        chain.append(stop)
    return chain[::-1]


@pytest.mark.parametrize("seed", range(20))
def test_cheapest_stops_is_the_plain_shortest_path(seed: int) -> None:
    rng = random.Random(seed)
    lo = rng.choice([90, 995, 9990])
    pool = range(lo, lo + _WINDOW)
    choices: list[list[int]] = []
    for _ in range(rng.randint(1, 12)):
        # A repeated word repeats its stop times, so a delta can be 0.
        if choices and rng.random() < 0.3:
            choices.append(choices[-1])
        else:
            choices.append(sorted(rng.sample(pool, rng.randint(1, 40))))
    assert _cheapest_stops(choices) == _brute(choices)
