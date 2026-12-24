"""Negation, the halved sweep and the shipped program over ignored inputs."""

import random

import pytest

from esolangs import generate, run
from esolangs.generation.lookup import constant_output
from esolangs.languages.suffolk import generator as boolean
from esolangs.languages.suffolk.interpreter import _Machine
from esolangs.languages.suffolk.tests.lookup_support import _suffolk_lookup
from esolangs.runtime.io import ScriptedIO


def test_nor_cancels_the_targets_old_value(subtests: pytest.Subtests) -> None:
    for bit in (0, 1):
        for target in (0, 1, 48):
            with subtests.test(bit=bit, target=target):
                code = boolean._nor(1, 0)
                machine = _Machine(code, ScriptedIO(""))
                machine.state = (0, 0, 0, (bit, target))
                for _ in code:
                    machine.step()
                assert machine.tape[1] == 1 - bit


def _execute(table, program, rows):
    n = len(table).bit_length() - 1
    for row in rows:
        machine = _Machine(program, ScriptedIO(f"{row:0{n}b}"))
        while not machine.halted:
            machine.step()
        assert machine.io.getvalue() == table[row]
        assert machine.io.progress() == n


def _witness_rows(n):
    """Rows 0, all-ones, single-bit and low-run rows plus complements, 32 seeded."""
    top = (1 << n) - 1
    rows = {0, top}
    for k in range(n):
        rows |= {1 << k, top ^ (1 << k), (1 << k) - 1, top ^ ((1 << k) - 1)}
    return sorted(rows | set(random.Random(n).sample(range(1 << n), 32)))


@pytest.mark.medium
@pytest.mark.parametrize("n", [9, 10])
def test_a_dense_table_ships_the_halved_sweep(n) -> None:
    table = f"{random.Random(n).getrandbits(1 << n):0{1 << n}b}"
    program = _suffolk_lookup(table)
    assert boolean.suffolk(table) == program
    _execute(table, program, _witness_rows(n))


@pytest.mark.medium
@pytest.mark.parametrize("start", range(0, 256, 32))
def test_parity_executes_both_ignored_input_fills(start) -> None:
    core = "".join(str(row.bit_count() & 1) for row in range(256))
    table = core * 256
    program = boolean.suffolk(table)
    rows = [fill << 8 | row for fill in (0, 255) for row in range(start, start + 32)]
    _execute(table, program, rows)


@pytest.mark.parametrize("table", ["00", "11"])
def test_constants_keep_the_stream_drain(table, monkeypatch) -> None:
    assert boolean.constant_output is constant_output
    monkeypatch.setattr(boolean, "constant_output", lambda _: str(1 - int(table[0])))
    assert (
        run("Suffolk", generate("Suffolk", table), stdin="0").unwrap().output
        != table[0]
    )


def test_repeated_passes_answer_each_record() -> None:
    table = "01101001" * 4
    program = boolean.suffolk(table)
    machine = _Machine(program, ScriptedIO("00000" + "11111" + "01001"))
    while not machine.halted:
        machine.step()
    assert machine.io.getvalue() == table[0] + table[31] + table[9]
