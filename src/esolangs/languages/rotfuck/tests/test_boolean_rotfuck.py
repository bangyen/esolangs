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


class TestRotfuck:
    """The ROTfuck boolean generator."""

    def test_net_zero_runs_are_pairs_wrapped_in_inverses_and_chained(self) -> None:
        """The brute-force pad set (every ``+-><`` run <= 6) is the grammar's."""
        inverse = {"+": "-", "-": "+", "<": ">", ">": "<"}
        grown: dict[int, set[str]] = {0: {""}}
        for size in range(2, 7, 2):
            made = {
                step + run + inverse[step] for step in "+-><" for run in grown[size - 2]
            }
            for left in range(2, size, 2):
                made |= {a + b for a in grown[left] for b in grown[size - left]}
            grown[size] = made
        assert set(_search_pads()) == set().union(*grown.values()) - {""}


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
        for weight, low in ((1, 45), (1, 0), (3, 1)):
            builder = _Builder(boolean.ROTFUCK_CYCLES[rotation])
            builder.emit(_parse(boolean._unbias(weight, low) + "."))
            assert runner("".join(builder.src), []) == chr((-48 * weight - low) % 256)
    builder = _Builder()
    with (
        patch.object(builder, "_unit", return_value=None),
        patch.object(builder, "_wrapped", return_value=None),
        pytest.raises(boolean._UnplaceableError, match="no neutral pad"),
    ):
        builder._pad(4)


run_rotfuck = _runner("rotfuck")


def run_rotfuck_forward(program: str, inputs: list[str]) -> str:
    """Run a ROTfuck program under the forward rotation."""
    from esolangs.languages.rotfuck.interpreter import run as _run

    return run_program(_run, program, "".join(inputs), rotation="forward")


@cache
def _search_pads() -> tuple[str, ...]:
    """Every net-zero run of ``+-><`` of even length <= 6 (the old pad set)."""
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
