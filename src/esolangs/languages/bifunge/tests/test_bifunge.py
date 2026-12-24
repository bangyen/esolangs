"""Bifunge raw playfields, byte I/O and Boolean execution."""

import random
from math import sqrt
from unittest.mock import patch

import pytest

import esolangs
from esolangs.exceptions import ExecutionBudgetError
from esolangs.generation.grid import grid_area
from esolangs.generation.machine import machine
from esolangs.languages.bifunge import generator
from esolangs.languages.bifunge._commands import Command
from esolangs.languages.bifunge.generator import _READ, _TAIL, _render
from esolangs.languages.bifunge.interpreter import _Machine, _parse, run
from esolangs.languages.bifunge.walk import walk
from esolangs.runtime.io import ScriptedIO
from tests.proofs._locality import worst_commands
from tests.support.generator_support import assert_three_parts, assert_two_halves
from tests.support.prepared_support import check_split_factory_rejections
from tests.support.witness_tables import SMALL_TABLES, row_bits, witnesses


def _rows(*commands: str) -> list[str]:
    """Lay out hexadecimal opcodes as one command row."""
    blocks = [f"{int(command, 16):04b}" for command in commands]
    return ["".join(cell[:2] for cell in blocks), "".join(cell[2:] for cell in blocks)]


def _check_raw_playfields() -> None:
    commands = _rows(*("7B" * 16), "F", "B", "D")
    code = [row.translate(str.maketrans("01", "BA")) for row in commands]
    io = ScriptedIO("\x81é")
    run(code, io)
    assert io.getvalue() == "\x81é"

    for opcode, output in (("1", "\0"), ("2", "ÿ"), ("4", "ÿ")):
        io = ScriptedIO()
        # Empty pop -> zero, NOT -> one, combine it with another empty pop.
        run(_rows(*(("8" + opcode + "B") * 8), "D"), io)
        assert io.getvalue() == output, opcode

    for source in ([], ["10"], ["1", "10"], ["é0", "01"]):
        with pytest.raises(ValueError, match="Bifunge"):
            run(source, ScriptedIO())
    with pytest.raises(ExecutionBudgetError):
        esolangs.run(
            "Bifunge",
            "\n".join(_rows("A", "D")),
            limits=esolangs.ExecutionLimits(max_steps=20),
        ).unwrap()


def test_bifunge_execution() -> None:
    _check_raw_playfields()
    for table in (*SMALL_TABLES, *witnesses(3), *witnesses(4), *witnesses(5)):
        n = len(table).bit_length() - 1
        program = esolangs.prepare("Bifunge", esolangs.generate("Bifunge", table))
        for row, answer in enumerate(table):
            stdin = esolangs.encode_inputs("Bifunge", row_bits(row, n))
            got = program.run(stdin=stdin).unwrap()
            assert (got.output, got.input_reads) == (answer, n), (table, row)
    _check_shared_tail_cutoff()


def test_bifunge_reference_model() -> None:
    from .oracle_checks import check_raw_bifunge

    check_raw_bifunge()


@pytest.mark.parametrize("table", ["0101", "01100110", "1111"])
def test_leading_ignored_input_needs_no_empty_stack_pop(table: str) -> None:
    source = esolangs.generate("Bifunge", table).source
    grid = _parse(source.splitlines())
    n = len(table).bit_length() - 1
    for row, answer in enumerate(table):
        stdin = esolangs.encode_inputs("Bifunge", row_bits(row, n))
        io = ScriptedIO(stdin)
        machine = _Machine(grid, io)
        for _ in range(500):
            if machine.halted:
                break
            line = grid[machine.y]
            # Past a row's end is unwritten, a NOP.
            command = line[machine.x] if machine.x < len(line) else Command.NOP
            if command in (Command.AND, Command.OR, Command.XOR):
                assert len(machine.stack) >= 2
            elif command in (
                Command.NOT,
                Command.HORIZONTAL,
                Command.VERTICAL,
                Command.OUTPUT,
            ):
                assert machine.stack
            machine.step()
        assert machine.halted
        assert (io.getvalue(), io.reads) == (answer, n)


def test_split_factory_rejects_raw_source_and_options():
    from esolangs.languages.bifunge.interpreter import prepare_machine

    check_split_factory_rejections(prepare_machine, ["@"])


# n=8 measures 9 tables x 256 rows of VM execution (7.5s serial here,
# 5.4s on CI), so it is medium; n=4 is 0.09s.
@pytest.mark.parametrize("n", [4, pytest.param(8, marks=pytest.mark.medium)])
def test_worst_sampled_table_meets_the_locality_floor(n: int) -> None:
    """Some table needs it: one cell a command from the corner, sixteen commands."""
    t = 1 << n
    assert worst_commands("Bifunge", n) >= sqrt(t / 2) - 2


def _check_shared_tail_cutoff() -> None:
    """Exercise both sides of the n=5 shared-bottom-tail switch."""
    from scripts.docs import evidence

    for witness in evidence.construction_boundaries("Bifunge")["shared_tail_cutoff"]:
        n = witness.arity
        table = witness.table()
        source = esolangs.generate("Bifunge", table).source
        for row in (0, 1, 1 << (n - 1), (1 << n) - 1):
            stdin = esolangs.encode_inputs("Bifunge", row_bits(row, n))
            out = esolangs.run("Bifunge", source, stdin=stdin).unwrap()
            assert esolangs.read_answer("Bifunge", out.output) == table[row]


@pytest.mark.parametrize("m", [4, 5])
def test_interleaved_combs_answer_every_row(m: int) -> None:
    """Both combs, every mux stage, and reads ignored before, between and after."""
    from esolangs.languages.bifunge.generator import _bifunge_chunks

    core = format(random.Random(m).getrandbits(128), "0128b")
    for ignored in (None, 0, 1, 7):
        n = 7 if ignored is None else 8
        kept = [i for i in range(n) if i != ignored]
        table = "".join(
            core[int("".join(f"{row:0{n}b}"[i] for i in kept), 2)]
            for row in range(1 << n)
        )
        program = _bifunge_chunks(table, m)
        assert program is not None
        answers = [
            esolangs.run("Bifunge", program, stdin=f"{row:0{n}b}").unwrap().output
            for row in range(1 << n)
        ]
        assert "".join(answers) == table


def test_the_diagram_folds_its_reader() -> None:
    """Two adjacent ones: 6,937 chars at n=10 with the reader on one row."""
    tables = {
        n: "".join(str(int(row & (row >> 1) != 0)) for row in range(1 << n))
        for n in (6, 10)
    }
    with patch.object(generator, "machine", return_value=None):
        assert len(esolangs.generate("Bifunge", tables[10]).source) == 2_333
    # At six inputs the root leaves the top row to spare a reader column.
    for n, rows in ((6, range(64)), (10, range(0, 1024, 31))):
        program = esolangs.prepare("Bifunge", esolangs.generate("Bifunge", tables[n]))
        for row in rows:
            stdin = esolangs.encode_inputs("Bifunge", row_bits(row, n))
            assert program.run(stdin=stdin).unwrap().output == tables[n][row]


def test_few_states_are_walked() -> None:
    """Forced walks answer every row and read each input once."""
    for rule in (0b1000, 0b0110, 0b1011):
        for n in (1, 3, 6):
            table = "".join(
                str(rule >> 2 * (row.bit_count() % 2) + (row & row >> 1 & 1) & 1)
                for row in range(1 << n)
            )
            found = machine(table)
            assert found is not None
            lines = _render(walk(found, n, _READ, _TAIL)).split("\n")
            grid = _parse([line.ljust(max(map(len, lines))) for line in lines])
            for row in range(1 << n):
                running = _Machine(grid, ScriptedIO(f"{row:0{n}b}"))
                while not running.halted:
                    running.step()
                assert running.io.getvalue() == table[row], (n, row)
                assert running.io.progress() == n
    adjacent = "".join(str(int(row & row >> 1 > 0)) for row in range(1 << 12))
    assert grid_area(str(esolangs.generate("Bifunge", adjacent).source)) == 836


def test_parts_are_looked_up_one_after_the_other() -> None:
    """One table of six inputs xor another: 22,865 chars as one lookup."""
    assert_two_halves("Bifunge", 3_491)
    # Three tables of four inputs xored: 3,909 chars as two lookups.
    assert_three_parts("Bifunge", 2_265)
