"""Combientièm's state-machine nodes: sizes and every row."""

import pytest

import esolangs
from tests.support.generator_support import assert_halves_in_step


def test_a_node_is_a_state_the_inputs_revisit() -> None:
    """Divisible by 5 is five nodes at any arity; majority of 12 is seven."""
    fifth = "".join(str(int(r % 5 == 0)) for r in range(1 << 12))
    assert len(esolangs.generate("Combientièm", fifth).source) == 77
    majority = "".join(str(int(2 * r.bit_count() > 12)) for r in range(1 << 12))
    assert len(esolangs.generate("Combientièm", majority).source) == 95
    for table in (
        "".join("010010011"[r.bit_count()] for r in range(256)),
        "".join(str(int("11" in f"{r:08b}")) for r in range(256)),
    ):
        artifact = esolangs.generate("Combientièm", table)
        for r in range(256):
            bits = [r >> (7 - j) & 1 for j in range(8)]
            assert artifact.evaluate(bits).answer == table[r]


@pytest.mark.parametrize(("table", "side"), [("01", 10), ("0001", 12)])
def test_balance_tries_every_useful_width(table: str, side: int) -> None:
    """From width 16 up these were 16."""
    from esolangs.generation.wrap import balance_score

    program = esolangs.generate("Combientièm", table, balance=True)
    assert balance_score(program.source)[0] <= side


def test_two_numbers_are_read_in_step() -> None:
    assert_halves_in_step("Combientièm", 103)
