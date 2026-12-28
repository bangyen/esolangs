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
from tests.interpreters.runner import run_program


@pytest.mark.parametrize("rotation", ["backward", "forward"])
def test_a_pad_is_the_shortest_hidden_net_zero_run(rotation: str) -> None:
    """Against every ``+-><`` run through six, for each seek or two loops may open."""
    cycle = boolean.ROTFUCK_CYCLES[rotation]
    seen: set[int] = set()
    for seeks in ((), (0,), (0, 3), (0, 4), (0, 5)):
        for rot, ahead in product(range(8), range(0, 8, 2)):
            builder = _Builder(cycle)
            builder._seeks, builder.rot = [*seeks], rot

            def hidden(run: Iterable[str], start: int = rot) -> bool:
                return all(
                    builder._hidden(cmd, start + at)  # noqa: B023
                    for at, cmd in enumerate(run)
                )

            target = (rot + ahead) % 8
            builder._pad_until(lambda at: at == target)  # noqa: B023
            run = "".join(
                boolean._rotfuck_rot(char, rot + at, cycle)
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
def test_rotation_is_checked() -> None:
    from unittest.mock import patch

    from .oracle_checks import check_raw_rotfuck

    check_raw_rotfuck()
    with pytest.raises(ValueError, match="rotation"):
        boolean.rotfuck("01", rotation="sideways")
    for rotation, runner in (
        ("backward", run_rotfuck),
        ("forward", run_rotfuck_forward),
    ):
        # Trips of 4, 4, 12 and 16.
        for weight, low in ((1, 45), (1, 0), (3, 1), (8, 0)):
            builder = _Builder(boolean.ROTFUCK_CYCLES[rotation])
            builder.emit(_parse(boolean._unbias(weight, low) + "."))
            assert runner("".join(builder.src), []) == chr((-48 * weight - low) % 256)
    builder = _Builder()
    with (
        patch.object(builder, "_pair", return_value=None),
        pytest.raises(boolean._UnplaceableError, match="hidden from every"),
    ):
        builder._pad_until(lambda rot: rot == 2)
    with pytest.raises(boolean._UnplaceableError, match="reaches the target"):
        builder._pad_until(lambda rot: rot == 1)


run_rotfuck = _runner("rotfuck")


def run_rotfuck_forward(program: str, inputs: list[str]) -> str:
    """Run a ROTfuck program under the forward rotation."""
    from esolangs.languages.rotfuck.interpreter import run as _run

    return run_program(_run, program, "".join(inputs), rotation="forward")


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
def test_shared_carriers_answer(ignored: int | None) -> None:
    """The picks answer, with an ignored input before, between and after them."""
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
@pytest.mark.parametrize("rotation", ["backward", "forward"])
def test_the_free_strip_answers(rotation: str) -> None:
    """The carrier-free strip alone, for each sign pattern from two to eight inputs.

    A random table, a sparse one and one that ignores an input, at each size; random
    cells hold -1 to 2, so the walk's clear meets each.
    """
    from esolangs.generation.projection import read_at

    runner = run_rotfuck if rotation == "backward" else run_rotfuck_forward
    rng = random.Random(rotation)
    for n in range(2, 9):
        tables = [("".join(rng.choices("01", k=1 << n)), list(range(n)))]
        sparse = "".join("1" if rng.random() < 1 / 8 else "0" for _ in range(1 << n))
        tables.append((sparse, list(range(n))))
        if n > 2:
            skip = rng.randrange(n - 1)
            tables.append(
                (
                    "".join(rng.choices("01", k=1 << n)),
                    [*range(skip), *range(skip + 1, n)],
                )
            )
        for core, used in tables:
            table = "".join(
                core[int("".join(f"{row:0{n}b}"[at] for at in used), 2)]
                for row in range(1 << n)
            )
            text = boolean._free(n, used, read_at(table, used, n))
            builder = _Builder(boolean.ROTFUCK_CYCLES[rotation])
            builder.emit(_parse(text))
            program = builder.text()
            rows = range(1 << n) if n <= 5 else rng.sample(range(1 << n), 12)
            for row in rows:
                assert runner(program, [f"{row:0{n}b}"]) == table[row]
