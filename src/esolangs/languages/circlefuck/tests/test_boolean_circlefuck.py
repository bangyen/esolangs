"""Circlefuck boolean generation: the deleting lookup and its index."""

import random
from unittest.mock import patch

import pytest

import esolangs
from esolangs import run as execute
from esolangs.languages.circlefuck import generator as boolean
from esolangs.runtime.io import ScriptedIO
from scripts.docs.evidence import construction_boundaries
from tests.generators.boolean_runners import _runner
from tests.support.analysis_support import assert_analysis_complement
from tests.support.evaluation import _evaluate
from tests.support.event_io import ReadFirstIO
from tests.support.generator_support import (
    assert_constant_output,
    assert_two_classes_of_six,
    constant_programs,
    measure_run,
)
from tests.support.witness_tables import dense

run_circlefuck = _runner("circlefuck")


def _rows(program: str, table: str, n: int) -> None:
    for combo in range(2**n):
        bits = [str((combo >> (n - 1 - i)) & 1) for i in range(n)]
        got = run_circlefuck(program, bits)
        assert got == table[combo], f"inputs {bits}"


@pytest.mark.medium
@pytest.mark.parametrize("n", [1, 3, 8])
@pytest.mark.parametrize("bit", ["0", "1"])
def test_constant_reads_into_spent_code_and_prints_a_literal_tail(n, bit) -> None:
    from esolangs.languages.circlefuck.interpreter import _Machine

    if n == 1 and bit == "0":
        _check_constants()
    table = bit * (1 << n)
    program = esolangs.generate("Circlefuck", table).source
    assert program == "," * n + "<.@" + bit
    assert len(program) == n + 4
    for options in ({}, {"width": 1}, {"width": 8}, {"width": 40}, {"balance": True}):
        wrapped = esolangs.generate("Circlefuck", table, **options).source
        assert _evaluate("Circlefuck", wrapped, inputs=n) == table
    for row in range(1 << n):
        io = ScriptedIO(format(row, f"0{n}b") + "0")
        machine = _Machine(program, io)
        for _ in range(n + 3):
            assert not machine.halted
            machine.step()
        assert machine.halted
        assert io.getvalue() == bit
        assert io.reads == n
        assert io.position() == n
        assert machine.ptr == n + 3
        assert len(machine.cells) == n + 4


class TestCirclefuck:
    def test_the_index_survives_more_than_one_digit(self) -> None:
        """Past 256 rows the index needs a second digit, and it is spent right."""
        n = 9
        table = "".join("1" if row * row % 11 < 5 else "0" for row in range(2**n))
        # Two bits delete blocks of 128 rows, 22 characters each.
        with patch.object(boolean, "signed_sums", return_value=[]):
            program = boolean.circlefuck(table)
        assert f"[-{{{'+' * 22}[-<}}]}}]" in program
        for row in (0, 127, 128, 129, 255, 256, 257, 383, 384, 511):
            bits = [str((row >> (n - 1 - i)) & 1) for i in range(n)]
            assert run_circlefuck(program, bits) == table[row], row

    @pytest.mark.parametrize("fed", ["", "1\n", "x\ny\nz\n", "9\n9\n9\n"])
    def test_a_byte_outside_the_alphabet_still_lands_in_the_table(
        self, fed: str
    ) -> None:
        """Whatever is read, a sum or a packed index stays inside the table."""
        from esolangs.languages.circlefuck.interpreter import run
        from tests.interpreters.runner import run_program

        for table in ("01101001", "00101101", dense(7)):
            program = boolean.circlefuck(table)
            assert boolean._PARITY in program
            assert run_program(run, program, fed) in {"0", "1"}

    def test_the_table_is_a_character_for_six_rows(self) -> None:
        """Doubling the arity doubles the program's table and little else."""
        rng = random.Random(11)
        sizes = {}
        for n in (12, 13, 14):
            table = "".join(rng.choice("01") for _ in range(2**n))
            sizes[n] = len(boolean.circlefuck(table))
        for n in (12, 13):
            assert abs(sizes[n + 1] - sizes[n] - 2**n / 6) < 0.15 * 2**n / 6

    def test_an_inessential_input_is_read_but_not_tabulated(self) -> None:
        """A degenerate table is the smaller table it really is."""
        assert_analysis_complement("Circlefuck", "read_at", dense(7))
        assert len(boolean.circlefuck("11111111")) < len(
            boolean.circlefuck("10101010"),
        )
        assert len(boolean.circlefuck("10101010")) < len(
            boolean.circlefuck("00101101"),
        )
        assert len(boolean.circlefuck("11110000")) < len(
            boolean.circlefuck("00101101"),
        )
        _rows(boolean.circlefuck("11111111"), "11111111", 3)
        _rows(boolean.circlefuck("11110000"), "11110000", 3)


def test_run_uses_native_eof() -> None:
    program = boolean.circlefuck("10")  # reads one input bit
    assert execute("Circlefuck", program, stdin="").unwrap().output == "1"


def _check_constants() -> None:
    from esolangs.languages.circlefuck.interpreter import run

    for n, bit, _options, program in constant_programs("Circlefuck", range(1, 13)):
        for row in ("0" * n, "1" * n):
            io = ReadFirstIO(row + "7", expected=n)
            assert_constant_output(run, program, io, bit, n)
            assert io.input_char() == ord("7")


def test_rows_give_way_to_packed_entries() -> None:
    from esolangs.languages.circlefuck.interpreter import run

    language = esolangs.Language("Circlefuck")
    boundaries = construction_boundaries("Circlefuck")
    for witness, marked in zip(
        boundaries["row_entries_to_packed"], (False, True), strict=True
    ):
        n, table = witness.arity, witness.table()
        artifact = language.generate(table)
        assert (boolean._UNIT in artifact.source) == marked
        restored = language.from_json(language.to_json(artifact))
        prepared = language.prepare(restored)
        for row in (0, 1, len(table) // 2, len(table) - 1):
            bits = [int(bit) for bit in f"{row:0{n}b}"]
            result = prepared.evaluate(bits)
            assert result.answer == table[row]
            assert result.observation.input_reads == n

    total = 0
    for value in range(256):
        table = f"{value:08b}"
        program = str(esolangs.generate("Circlefuck", table).source)
        total += len(program)
        for row in range(8):
            io = ReadFirstIO(f"{row:03b}" + "7", expected=3)
            run(program, io)
            assert io.getvalue() == table[row]
            assert io.past_end == 0
            assert io.input_char() == ord("7")
    assert total == 17280

    from esolangs.languages.circlefuck.interpreter import _Machine

    table = "00110110"
    for options in ({}, {"width": 1}, {"balance": True}):
        program = str(esolangs.generate("Circlefuck", table, **options).source)
        io = ReadFirstIO("1117", expected=3)
        machine = _Machine(program, io)
        _steps, _written = measure_run(machine)
        assert io.getvalue() == table[7]
        assert io.input_char() == ord("7")


@pytest.mark.medium
def test_packed_entries_answer_every_row() -> None:
    """Every entry value halves out its six rows, below one high digit or none."""
    for n, seed in ((7, 1), (8, 2), (9, 3)):
        rng = random.Random(seed)
        table = "".join(rng.choice("01") for _ in range(1 << n))
        assert boolean._UNIT in boolean.circlefuck(table)
        assert _evaluate("Circlefuck", boolean.circlefuck(table), inputs=n) == table


@pytest.mark.medium
def test_two_classes_of_six_are_counted() -> None:
    assert_two_classes_of_six("Circlefuck", 129)
