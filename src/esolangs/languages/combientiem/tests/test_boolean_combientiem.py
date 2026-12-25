"""Covers :mod:`esolangs.languages.combientiem.generator`."""

from random import Random

import pytest

import esolangs
from esolangs.generation.wrap import balance_score
from esolangs.languages.combientiem import generator
from esolangs.languages.combientiem.interpreter import run
from esolangs.runtime.io import ScriptedIO
from tests.support.generator_support import assert_halves_in_step


def _answers(template: str, n: int) -> str:
    assert template.count("$") == n
    found = ""
    for row in range(1 << n):
        source = template
        for bit in f"{row:0{n}b}":
            source = source.replace("$", "ab"[int(bit)], 1)
        io = ScriptedIO("")
        run(source, io)
        found += io.getvalue()
    return found


def test_a_node_is_a_state_the_inputs_revisit() -> None:
    """Divisible by 5 is five nodes at any arity; majority of 12 is seven."""
    fifth = "".join(str(int(r % 5 == 0)) for r in range(1 << 12))
    assert len(esolangs.generate("Combientièm", fifth).source) == 97
    majority = "".join(str(int(2 * r.bit_count() > 12)) for r in range(1 << 12))
    assert len(esolangs.generate("Combientièm", majority).source) == 129
    for table in (
        "".join("010010011"[r.bit_count()] for r in range(256)),
        "".join(str(int("11" in f"{r:08b}")) for r in range(256)),
    ):
        assert _answers(esolangs.generate("Combientièm", table).source, 8) == table


@pytest.mark.parametrize(("table", "side"), [("01", 16), ("0001", 16)])
def test_balance_tries_every_useful_width(table: str, side: int) -> None:
    program = esolangs.generate("Combientièm", table, balance=True)
    assert balance_score(program.source)[0] <= side


def test_two_numbers_are_compared() -> None:
    assert_halves_in_step("Combientièm", 1121)


@pytest.mark.parametrize("width", [0, 17])
def test_stored_table_answers_every_row(width: int) -> None:
    """Idle inputs, constant blocks and line breaks inside the table."""
    rng = Random(1847)
    idle = "".join(rng.choice("01") for _ in range(64))
    tables = [idle * 2, "0" * 60 + "0110" + idle, "01" * 64]
    tables.append("".join(idle[r & 31] for r in range(128)))
    for table in tables:
        units = generator._stored(table, 7)
        assert units is not None
        template = generator._layout(units, table=True, width=width).source
        if width:
            assert max(map(len, template.split("\n"))) <= width
        assert _answers(template, 7) == table


@pytest.mark.parametrize("n", [8, 10, 12])
def test_stored_table_is_a_character_a_block(n: int) -> None:
    """With every block of four answers in it, it is as long as it gets."""
    rng = Random(1847)
    blocks = [f"{block:04b}" for block in range(16)]
    table = "".join(blocks + rng.choices(blocks, k=(1 << n - 2) - 16))
    units, stored = generator._units(table)
    assert stored
    assert generator._size(units) == (1 << n - 2) + 19 * n + 328
