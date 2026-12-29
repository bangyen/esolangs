"""bit~ generator tests: the blocks printed in place answer every row."""

import random

import pytest

import esolangs
from esolangs.languages.bit_tilde.generator import _blocks, _shifted


def _in_place(weights: list[int], table: str, low: int) -> str:
    return _blocks(weights, table, low, in_place=True)


ROUTES = pytest.mark.parametrize(
    "route", [_shifted, _in_place], ids=["shifted", "in place"]
)


def _answers(program: str, table: str, weights: list[int]) -> None:
    """Every row prints its answer and reads every input, an ignored one either way."""
    rng = random.Random(table)
    for row, bit in enumerate(table):
        bits = iter(f"{row:0{len(table).bit_length() - 1}b}")
        text = "".join(next(bits) if weight else rng.choice("01") for weight in weights)
        result = esolangs.run("bit~", program, stdin=text).unwrap()
        assert (result.output, result.input_reads) == (bit, len(weights))


def _tables(kept: int) -> list[str]:
    rng = random.Random(kept)
    rows = 1 << kept
    return [
        "".join(rng.choice("01") for _ in range(rows)),
        "0" * (rows - 1) + "1",
        "1" + "0" * (rows - 1),
        "".join("01"[row.bit_count() % 2] for row in range(rows)),
    ]


@ROUTES
@pytest.mark.parametrize("low", [3, 4])
def test_blocks_printed_in_place_answer_every_row(route, low) -> None:
    """Both in-place routes, their live-cell reads included, up to seven inputs."""
    for kept in range(low + 2, 8):
        weights = [1 << place for place in reversed(range(kept))]
        for table in _tables(kept):
            _answers(route(weights, table, low), table, weights)


@ROUTES
def test_blocks_printed_in_place_read_ignored_inputs(route) -> None:
    """An ignored input first, inside or last reads into a window no one uses."""
    table = "".join(random.Random(6).choice("01") for _ in range(64))
    for at in (0, 3, 6):
        weights = [1 << place for place in reversed(range(6))]
        weights.insert(at, 0)
        _answers(route(weights, table, 3), table, weights)
