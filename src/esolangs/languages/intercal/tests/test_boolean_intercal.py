"""Executed tests for the INTERCAL generator."""

import random

import pytest

from esolangs.languages.intercal import generator
from esolangs.languages.intercal.descriptor import PAIR, TEMPLATE_CHAR
from esolangs.languages.intercal.generator import (
    intercal,
)
from esolangs.languages.intercal.interpreter import run
from tests.support.generator_support import (
    run_filled,
)


def _run(table: str, row: int) -> str:
    n = len(table).bit_length() - 1
    output = run_filled(run, intercal(table), [PAIR] * n, row, n, TEMPLATE_CHAR)
    assert output in {"IV\n", "VI\n"}
    return "1" if output == "VI\n" else "0"


def test_setters_are_equal_width_and_embedded_once() -> None:
    assert not hasattr(generator, "TEMPLATE_CHAR")
    # The slot is the digit alone; its constant's ``#`` is template text.
    assert PAIR == ("0", "1")
    for n in range(1, 8):
        template = intercal("01" * (1 << (n - 1)))
        assert template.count(TEMPLATE_CHAR) == template.count("#" + TEMPLATE_CHAR) == n


@pytest.mark.parametrize("n", range(4, 7))
@pytest.mark.medium
def test_templates_execute_on_sampled_tables(n: int) -> None:
    rng = random.Random(n)
    for _ in range(3):
        table = format(rng.getrandbits(1 << n), f"0{1 << n}b")
        assert "".join(_run(table, row) for row in range(1 << n)) == table
