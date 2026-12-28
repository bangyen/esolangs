"""Bifunge raw playfields, byte I/O and Boolean execution."""

import random
from math import sqrt

import pytest

import esolangs
from esolangs.exceptions import ExecutionBudgetError
from esolangs.generation.grid import grid_area
from esolangs.generation.machine import machine
from esolangs.languages.bifunge import generator
from esolangs.languages.bifunge._commands import Command
from esolangs.languages.bifunge.generator import _READ, _TAIL, _lookup, _render
from esolangs.languages.bifunge.interpreter import _Machine, _parse, run
from esolangs.languages.bifunge.walk import rows, walk
from esolangs.runtime.io import ScriptedIO
from tests.proofs._locality import worst_commands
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


def test_the_lookup_answers_every_row() -> None:
    """Both combs, every mux stage, and reads ignored before, between and after."""
    core = format(random.Random(4).getrandbits(128), "0128b")
    for ignored in (None, 0, 1, 5, 7):
        n = 7 if ignored is None else 8
        kept = [i for i in range(n) if i != ignored]
        table = "".join(
            core[int("".join(f"{row:0{n}b}"[i] for i in kept), 2)]
            for row in range(1 << n)
        )
        program = _render(rows(_lookup(table)))
        answers = [
            esolangs.run("Bifunge", program, stdin=f"{row:0{n}b}").unwrap().output
            for row in range(1 << n)
        ]
        assert "".join(answers) == table, ignored


@pytest.mark.parametrize(
    "prefixed", [generator._prefixed, lambda *_: None], ids=["printing", "plain"]
)
def test_the_staircase_answers_every_row(prefixed, monkeypatch) -> None:
    """Each width and heading, with the first read printing or not, and reads
    ignored before, between and after: every row right, every input read once."""
    monkeypatch.setattr(generator, "_prefixed", prefixed)
    core = format(random.Random(29).getrandbits(64), "064b")
    for ignored in (None, 0, 3, 6):
        n = 6 if ignored is None else 7
        kept = [i for i in range(n) if i != ignored]
        table = "".join(
            core[int("".join(f"{row:0{n}b}"[i] for i in kept), 2)]
            for row in range(1 << n)
        )
        programs = [_render(rows(c)) for c in generator._stair_lookups(table)]
        assert len(programs) == 6
        for program in programs:
            lines = program.split("\n")
            grid = _parse([line.ljust(max(map(len, lines))) for line in lines])
            for row in range(1 << n):
                running = _Machine(grid, ScriptedIO(f"{row:0{n}b}"))
                while not running.halted:
                    running.step()
                assert running.io.getvalue() == table[row], (ignored, row)
                assert running.io.progress() == n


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
    assert grid_area(str(esolangs.generate("Bifunge", adjacent).source)) == 968
