"""Covers :mod:`esolangs.languages.combientiem.generator`."""

from random import Random

import pytest

import esolangs
from esolangs.languages.combientiem import generator
from esolangs.languages.combientiem.interpreter import run
from esolangs.runtime.io import ScriptedIO
from scripts.plain_audit import guard, random_tables
from tests.support.vm_support import _STEP_BUDGET


def _answers(template: str, n: int) -> str:
    assert template.count("$") == n
    found = ""
    for row in range(1 << n):
        source = template
        for bit in f"{row:0{n}b}":
            source = source.replace("$", "ab"[int(bit)], 1)
        io = ScriptedIO("")
        run(source, io)
        found += esolangs.read_answer("Combientièm", io.getvalue())
    return found


def test_a_node_is_a_state_the_inputs_revisit() -> None:
    """Divisible by 5 is five nodes at any arity; majority of 12 is seven."""
    fifth = "".join(str(int(r % 5 == 0)) for r in range(1 << 12))
    assert len(esolangs.generate("Combientièm", fifth).source) == 117
    majority = "".join(str(int(2 * r.bit_count() > 12)) for r in range(1 << 12))
    assert len(esolangs.generate("Combientièm", majority).source) == 143
    for table in (
        "".join("010010011"[r.bit_count()] for r in range(256)),
        "".join(str(int("11" in f"{r:08b}")) for r in range(256)),
    ):
        assert _answers(esolangs.generate("Combientièm", table).source, 8) == table


@pytest.mark.parametrize("held", [1, 2])
@pytest.mark.parametrize("width", [0, 17])
def test_stored_table_answers_every_row(width: int, held: int) -> None:
    """Idle inputs, constant blocks and line breaks inside the table."""
    rng = Random(1847)
    idle = "".join(rng.choice("01") for _ in range(64))
    tables = [idle * 2, "0" * 60 + "0110" + idle, "01" * 64]
    tables.append("".join(idle[r & 31] for r in range(128)))
    for table in tables:
        units = generator._stored(table, 7, held)
        # 01 repeated reads no input before the last two.
        assert (units is None) == (table == "01" * 64)
        if units is None:
            continue
        template = generator._layout(units, table=True, width=width).source
        if width:
            assert max(map(len, template.split("\n"))) <= width
        assert _answers(template, 7) == table


@pytest.mark.medium
def test_every_program_halts_within_the_step_budget() -> None:
    """Writing ``M`` and X into X's own Comp entry fires X at once, and loops.

    No entry points at itself, so every row of the n=5 tables and of random
    n=8 halts within the shared budget, its answer printed.
    """
    tables = [*random_tables(5).values(), *guard(5).values()]
    tables.append(next(iter(random_tables(8).values())))
    limits = esolangs.ExecutionLimits(max_steps=_STEP_BUDGET)
    for table in tables:
        n = len(table).bit_length() - 1
        source = esolangs.generate("Combientièm", table).source
        for row in range(1 << n):
            program = source
            for bit in f"{row:0{n}b}":
                program = program.replace("$", "ab"[int(bit)], 1)
            outcome = esolangs.run("Combientièm", program, limits=limits)
            output = outcome.unwrap().output
            assert esolangs.read_answer("Combientièm", output) == table[row], row
