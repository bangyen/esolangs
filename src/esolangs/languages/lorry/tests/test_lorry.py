"""Tests for the Lorry interpreter."""

import random

import pytest

import esolangs
from esolangs.exceptions import HaltError
from esolangs.languages.lorry.generator import (
    TOP_LEVEL,
    _body,
    _body_chunked,
    _plan,
    _prefix,
    _scratch,
)
from esolangs.languages.lorry.interpreter import run
from esolangs.languages.lorry.tests.resource_witnesses import swinging_levels
from esolangs.runtime.io import ScriptedIO
from tests.support.evaluation import _evaluate


def _run(code: str, stdin: str = "") -> str:
    io = ScriptedIO(stdin)
    run(code, io)
    return io.getvalue()


@pytest.mark.parametrize(("x", "y"), [(0, 0), (0, 3), (2, 0), (3, 4)])
def test_page_addition_example(x: int, y: int) -> None:
    # The page: "-[----->>-<+<]->-<" computes f(x,y) = x+y.  Re-testing `[`
    # after `]` jumps back gets (0, 3) wrong.
    assert _run("-[----->>-<+<]->-<", f"{x}\n{y}\n").split()[0] == str(x + y)


def test_empty_loop_burns_the_whole_tank() -> None:
    # `[` enters with 1 burnt, then each `]` burns one until the tank is dry.
    assert _run("-----[]>+", "") == "0\n"


def test_moves_and_transfers_need_fuel() -> None:
    assert _run(">+", "5") == "5\n"  # empty tank: nothing moves
    assert _run("--->+", "5") == "6\n"
    assert _run("<<", "") == "0\n"  # no fuel, and depot 0 has no left


def test_left_at_depot_zero_keeps_fuel() -> None:
    # `<` at depot 0 burns nothing, so the one unit still carries the lorry.
    assert _run("-<>", "") == "0\n"
    assert _run("--<>+", "") == "1\n"


def test_depot_zero_is_infinite_and_empty_depots_give_nothing() -> None:
    assert _run("-+-+-+-->-+", "0") == "1\n"  # `-` on empty depot 1 adds none
    assert _run("--->--<<+", "1 7") == "0 7\n"


def test_dump_covers_every_reached_depot() -> None:
    assert _run("", "") == "0\n"
    assert _run("----->>>", "1") == "1 0 0\n"


def test_input_must_be_naturals() -> None:
    with pytest.raises(HaltError):
        _run("", "1 -2")


@pytest.mark.parametrize(
    ("code", "message"),
    [("+x", "no command 'x'"), ("[", "unmatched"), ("]", "unmatched")],
)
def test_malformed_programs_are_rejected(code: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        _run(code)


@pytest.mark.medium
def test_whitespace_is_ignored() -> None:
    assert _run("- - -\n>\t+", "0") == "1\n"
    _check_constant_runs_top_the_index()
    _check_ignored_depot_is_the_scratch()


def _check_ignored_depot_is_the_scratch() -> None:
    """Seven live inputs are the fewest whose fold doubles through depot 2."""
    live = [1, *range(3, 9)]
    assert (_plan(8, live), _scratch(8, live, 1)) == (3, 2)
    rng = random.Random(1847)
    reduced = "".join(rng.choice("01") for _ in range(128))
    table = (reduced[:64] * 2) + (reduced[64:] * 2)
    artifact = esolangs.generate("lorry", table)
    assert _prefix(8, live) in str(artifact.source)
    assert _evaluate("lorry", artifact, inputs=8) == table


def _check_constant_runs_top_the_index() -> None:
    """Polarity can still save source on both run sizes after grouping."""
    rng = random.Random(8)
    for size in (128, 64):
        largest_saving = 0
        for at in range(0, 256 - size, size):
            bits = [rng.choice("01") for _ in range(256)]
            bits[at : at + size] = rng.choice("01") * size
            table = "".join(bits)
            artifact = esolangs.generate("lorry", table)
            saving = len(_body(table, 8, [*range(1, 9)])) - len(str(artifact.source))
            assert saving >= 0
            largest_saving = max(largest_saving, saving)
            assert _evaluate("lorry", artifact, inputs=8) == table
        assert largest_saving > 0


def test_level_moves_stay_under_their_price() -> None:
    """Levels move at most 8k + 7 over k digits, for every k.

    Digits move alike under any path, so the costs less the least of them
    are finitely many vectors; relax the excess over 8k to a fixed point.
    """
    targets = [range(level, TOP_LEVEL + 1, 16) for level in range(16)]
    excess = {((0, 0),): 0}
    changed = set(excess)
    while changed:
        pending, changed = changed, set()
        for vector in pending:
            for target in targets:
                costs = [min(c + abs(x - a) for a, c in vector) for x in target]
                low = min(costs)
                key = tuple(zip(target, (c - low for c in costs), strict=True))
                value = excess[vector] + low - 8
                if value > excess.get(key, value - 1):
                    excess[key] = value
                    changed.add(key)
    assert max(excess.values()) == 7


@pytest.mark.parametrize("live", [9, 10])
def test_chunks_answer_with_ignored_inputs(live: int) -> None:
    """Inputs in depots 2..6 share them with digits or the decoder's bits."""
    for ignored in [(), (3,), (6,), (1, 9), (4, 10)]:
        n = live + len(ignored)
        essential = [k for k in range(1, n + 1) if k not in ignored]
        rng = random.Random(live)
        table = [rng.randrange(2) for _ in range(1 << live)]
        source = _body_chunked(table, n, essential)
        for row in [0, (1 << n) - 1, *rng.sample(range(1 << n), 24)]:
            bits = f"{row:0{n}b}"
            answer = table[int("".join(bits[k - 1] for k in essential), 2)]
            assert _run(source, " ".join(bits)).split()[0] == str(answer), row


def test_swinging_levels_ship_their_sizes(monkeypatch: pytest.MonkeyPatch) -> None:
    # The witness splits into halves; this pins the chunked route.
    monkeypatch.setattr("esolangs.languages.lorry.generator._split", lambda *_: [])
    monkeypatch.setattr("esolangs.languages.lorry.generator._walk", lambda *_: None)
    for n, shipped in ((10, 3189), (12, 4447)):
        source = str(esolangs.generate("lorry", swinging_levels(n)).source)
        assert len(source) == shipped


@pytest.mark.parametrize("dropped", [2, 5])
def test_chunked_lookup_drains_an_ignored_digit_depot(dropped: int) -> None:
    """An ignored input in a digit depot once added to a digit (179/4096 rows)."""
    n = 12
    rng = random.Random(7)
    full = format(rng.getrandbits(1 << n), f"0{1 << n}b")
    low = n - 1 - dropped
    table = "".join(
        full[row >> (low + 1) << (low + 1) | row & ((1 << low) - 1)]
        for row in range(1 << n)
    )
    source = str(esolangs.generate("lorry", table).source)
    for row in rng.sample(range(1 << n), 48):
        dump = _run(source, " ".join(f"{row:0{n}b}"))
        assert dump.split()[0] == table[row], row


def test_few_states_are_walked_in_one_loop() -> None:
    """The inputs move down a depot a pass, for any number left to move."""
    from esolangs.languages.lorry import generator

    for n in (3, 4, 5, 7):
        rows = [f"{row:0{n}b}" for row in range(1 << n)]
        table = "".join(str(int("11" in row)) for row in rows)
        program = generator._walk(table, n)
        assert program is not None
        assert _evaluate("Lorry", program, inputs=n) == table
    adjacent = "".join(str(int(row & row >> 1 > 0)) for row in range(1 << 12))
    assert len(esolangs.generate("Lorry", adjacent).source) == 662
