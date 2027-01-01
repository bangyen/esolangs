"""rotfuck generator tests."""

import random
from collections.abc import Iterable
from functools import cache
from itertools import product

import pytest

from esolangs.languages.rotfuck import generator as boolean
from esolangs.languages.rotfuck.generator import (
    _Builder,
    _parse,
)
from tests.generators.boolean_runners import _runner


def test_a_pad_is_the_shortest_hidden_net_zero_run() -> None:
    """Against every ``+-><`` run through six, for each seek or two loops may open."""
    seen: set[int] = set()
    for seeks in ((), (0,), (0, 3), (0, 4), (0, 5)):
        for rot, ahead in product(range(8), range(0, 8, 2)):
            builder = _Builder()
            builder._seeks, builder.rot = [*seeks], rot

            def hidden(run: Iterable[str], start: int = rot) -> bool:
                return all(
                    builder._hidden(cmd, start + at)  # noqa: B023
                    for at, cmd in enumerate(run)
                )

            target = (rot + ahead) % 8
            builder._pad_until(lambda at: at == target)  # noqa: B023
            run = "".join(
                boolean._rotfuck_rot(char, rot + at)
                for at, char in enumerate(builder.src)
            )
            seen.add(len(run))
            assert _is_net_zero(run)
            assert hidden(run)
            assert len(run) % 8 == ahead
            if len(run) > ahead:
                fits = (pad for pad in _search_pads() if len(pad) == ahead)
                assert not any(map(hidden, fits))
    assert seen == {0, 2, 4, 6, 10}


@pytest.mark.medium
def test_the_builder_refuses_what_no_pad_places() -> None:
    from unittest.mock import patch

    from .oracle_checks import check_raw_rotfuck

    check_raw_rotfuck()
    builder = _Builder()
    with (
        patch.object(builder, "_pair", return_value=None),
        pytest.raises(boolean._UnplaceableError, match="hidden from every"),
    ):
        builder._pad_until(lambda rot: rot == 2)
    with pytest.raises(boolean._UnplaceableError, match="reaches the target"):
        builder._pad_until(lambda rot: rot == 1)


run_rotfuck = _runner("rotfuck")


@cache
def _search_pads() -> tuple[str, ...]:
    """Every net-zero run of ``+-><`` of even length <= 6."""
    return tuple(
        "".join(run)
        for length in range(2, 7, 2)
        for run in product("+-><", repeat=length)
        if _is_net_zero(run)
    )


def _is_net_zero(run: Iterable[str]) -> bool:
    """Whether ``run`` leaves every cell and the pointer where they were."""
    cells: dict[int, int] = {}
    at = 0
    for char in run:
        at += (char == ">") - (char == "<")
        cells[at] = cells.get(at, 0) + (char == "+") - (char == "-")
    return at == 0 and not any(cells.values())


@pytest.mark.medium
@pytest.mark.parametrize("ignored", [None, 7, 8, 9, 10])
def test_an_ignored_input_answers(ignored: int | None) -> None:
    """An ignored input before, between and after the windows' reads."""
    rng = random.Random(ignored)
    core = "".join(rng.choices("01", k=1 << 10))
    n, table = 10, core
    if ignored is not None:
        n, below = 11, 10 - ignored
        table = "".join(
            core[(row >> below + 1 << below) | row & (1 << below) - 1]
            for row in range(1 << n)
        )
    program = boolean.rotfuck(table)
    for row in rng.sample(range(1 << n), 24):
        assert run_rotfuck(program, [f"{row:0{n}b}"]) == table[row]


@pytest.mark.medium
@pytest.mark.parametrize("low", [1, 2])
def test_each_window_answers(low: int) -> None:
    """Two and four rows a cell alone, every row, with an input ignored between."""
    from esolangs.generation.projection import read_at

    rng = random.Random(low)
    for n in range(low + 1, 7):
        sparse = "".join("1" if rng.random() < 1 / 8 else "0" for _ in range(1 << n))
        for core in ("".join(rng.choices("01", k=1 << n)), sparse):
            used = list(range(n))
            if n > low + 1:
                del used[rng.randrange(n - 1)]
            table = "".join(
                core[int("".join(f"{row:0{n}b}"[at] for at in used), 2)]
                for row in range(1 << n)
            )
            builder = _Builder()
            builder.emit(
                _parse(boolean._windowed(n, used, read_at(table, used, n), low))
            )
            for row in range(1 << n):
                assert run_rotfuck(builder.text(), [f"{row:0{n}b}"]) == table[row]


def _flip_tables() -> list[tuple[int, str]]:
    """Every table through n=3, and random ones at n=4, 5, 6 and 8."""
    rng = random.Random("landing")
    tables = [
        (n, format(value, f"0{1 << n}b"))
        for n in (1, 2, 3)
        for value in range(1 << (1 << n))
    ]
    return tables + [
        (n, "".join(rng.choices("01", k=1 << n)))
        for n in (4, 5, 6, 8)
        for _ in range(3)
    ]


@pytest.mark.medium
@pytest.mark.parametrize("options", [{}, {"balance": True}, {"width": 20}])
def test_no_close_bracket_fires_so_either_landing_answers(options: dict) -> None:
    """The page's "jump back to the matching [" leaves the landing open.

    Landing on the ``[`` runs it one rotation on, as ``.``; this repo resumes one
    past it.  Every row is run under both, and none may fire a ``]``, so the two
    readings run one trace.  A loop that fires, the control, prints under one.
    """
    from unittest.mock import patch

    import esolangs
    from esolangs.exceptions import HaltError
    from esolangs.languages.rotfuck import interpreter

    fires = []
    landed = [False]
    jump = interpreter._jump

    def counted(chars: tuple[str, ...], rot: int, ind: int, cycle: str) -> int:
        to = jump(chars, rot, ind, cycle)
        if interpreter._at(chars, rot, ind, cycle) == "]":
            fires.append(ind)
            return to - 1 if landed[0] else to
        return to

    with patch.object(interpreter, "_jump", counted):
        # Control: ++[-] fires its ] once; landing on the [ prints the cell, and the
        # rotation, one on from there, runs the rest as other commands.
        control = _Builder()
        control.emit(_parse("++[-]."))
        outputs = []
        for landing in (False, True):
            landed[0] = landing
            try:
                outputs.append(run_rotfuck(control.text(), []))
            except HaltError as error:
                outputs.append(type(error).__name__)
        assert outputs == ["\x00", "HaltError"], outputs
        assert len(fires) == 2
        fires.clear()
        wrong = 0
        for n, table in _flip_tables():
            program = esolangs.generate("rotfuck", table, **options)
            for landing in (False, True):
                landed[0] = landing
                for row in range(1 << n):
                    bits = [row >> n - 1 - at & 1 for at in range(n)]
                    wrong += program.evaluate(bits).answer != table[row]
    assert (wrong, len(fires)) == (0, 0)
