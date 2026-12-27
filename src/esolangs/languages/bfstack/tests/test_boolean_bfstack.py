"""Covers :mod:`esolangs.languages.bfstack.generator`."""

import random

import pytest

import esolangs
from esolangs import run
from esolangs.generation.projection import essential_inputs, input_weights
from esolangs.languages.bfstack import generator
from esolangs.languages.bfstack.descriptor import LANGUAGE
from esolangs.languages.bfstack.interpreter import _Machine
from esolangs.registry._certification import load as load_certification
from esolangs.runtime.io import ScriptedIO
from scripts.docs.evidence import construction_boundaries
from tests.support.evaluation import _evaluate
from tests.support.generator_support import (
    assert_saved_rows,
)


@pytest.mark.medium
def test_the_byte_index_does_not_wrap() -> None:
    """Eight inputs index at most 255, and ten and eleven pop codes."""
    language = esolangs.Language("BFStack")
    for witness in construction_boundaries(language.name)["eight_input_index"]:
        table = witness.table()
        rows = (0, 1, len(table) // 2, len(table) - 1)
        assert_saved_rows(language, language.generate(table), table, rows)

    places = [1 << k for k in reversed(range(8))]
    for table in ("1" * 252 + "0110", "0" * 255 + "1", "1" + "0" * 255):
        source = generator._summed(places, table)
        for row in range(256):
            io = ScriptedIO(f"{row:08b}")
            machine = _Machine(source, io)
            while not machine.halted:
                command = machine.code[machine.ind]
                if command == "+":
                    assert machine.stk[-1] < 255
                elif command == "-":
                    assert machine.stk[-1] > 0
                machine.step()
            assert io.getvalue() == table[row]


def test_every_pattern_of_two_rows_has_one_code() -> None:
    for cycle in generator._CYCLES:
        assert len({cycle[at : at + 2] for at in range(4)}) == 4


@pytest.mark.medium
def test_every_code_of_every_group_is_reached() -> None:
    """Every row, the last codes of a group included, with an ignored input too."""
    random_rows = random.Random(37)
    for bits, ignored in ((6, 0), (8, 0), (8, 3)):
        kept = "".join(random_rows.choice("01") for _ in range(1 << bits))
        half = 1 << (bits - 3)
        table = kept
        if ignored:
            table = "".join(
                kept[at : at + half] * 2 for at in range(0, 1 << bits, half)
            )
        inputs = len(table).bit_length() - 1
        program = generator._popped(*input_weights(table, inputs))
        assert program is not None
        assert "++[<++]<" in program or "--[<--]<" in program
        assert _evaluate("bfstack", program, inputs=inputs) == table


def test_a_walk_past_a_byte_is_not_tried(monkeypatch: pytest.MonkeyPatch) -> None:
    """The states fit twice in a cell, or four times round an ignored input."""
    table = "".join(str(int(row % 5 == 0)) for row in range(1 << 6))
    split = "".join(table[row >> 4 << 3 | row & 7] for row in range(1 << 7))

    def walk(rows: str, n: int) -> str | None:
        return generator._walk(rows, essential_inputs(rows, n), n)

    for size, both in ((20, True), (19, False)):
        monkeypatch.setattr(generator, "_BYTE", size)
        assert walk(table, 6) is not None
        assert (walk(split, 7) is not None) == both
    monkeypatch.setattr(generator, "_BYTE", 9)
    assert walk(table, 6) is None


def test_the_certified_payload_drops_the_input_cursor() -> None:
    machine = _Machine(",.", ScriptedIO("A"))
    machine.step()
    machine.step()
    assert machine.halted
    state = machine.snapshot()
    assert state[-1] > 0
    payload = load_certification(LANGUAGE).payload
    assert payload is not None
    assert payload(state) == (*state[:3], 0)
    assert payload((*state[:-1], 100)) == payload(state)
    assert run("BFStack", ",.", stdin="A").unwrap().output == "A"
