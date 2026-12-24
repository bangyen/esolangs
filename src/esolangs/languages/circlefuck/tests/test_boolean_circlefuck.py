"""Circlefuck boolean generation: the deleting lookup and its index."""

import random
from itertools import product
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
        # Five bits delete blocks of 16 rows, three characters each.
        with patch.object(boolean, "signed_sums", return_value=[]):
            program = boolean.circlefuck(table)
        assert "[-{+++[-<}]}]" in program
        for row in (0, 127, 128, 129, 255, 256, 257, 383, 384, 511):
            bits = [str((row >> (n - 1 - i)) & 1) for i in range(n)]
            assert run_circlefuck(program, bits) == table[row], row

    @pytest.mark.parametrize("fed", ["", "1\n", "x\ny\nz\n", "9\n9\n9\n"])
    def test_a_byte_outside_the_alphabet_still_lands_in_the_table(
        self, fed: str
    ) -> None:
        """Whatever is read, the index stays inside the table."""
        from esolangs.languages.circlefuck.interpreter import run
        from tests.interpreters.runner import run_program

        table = "01101001"
        got = run_program(run, boolean.circlefuck(table), fed)
        assert got in set(table), got

    def test_the_table_is_a_character_for_six_rows(self) -> None:
        """Doubling the arity doubles the program's table and little else."""
        rng = random.Random(11)
        sizes = {}
        for n in (12, 13, 14):
            table = "".join(rng.choice("01") for _ in range(2**n))
            sizes[n] = len(boolean.circlefuck(table))
        for n in (12, 13):
            assert abs(sizes[n + 1] - sizes[n] - 2**n / 6) < 0.15 * 2**n / 6

    def test_a_filled_gap_is_cheaper_than_its_loop(self) -> None:
        """An ignored input between used ones is indexed while the table is short."""
        table = "".join("0111000110110100"[row & 1 | row >> 1 & 6] for row in range(16))
        with patch.object(boolean, "_classed", return_value=None):
            program = boolean.circlefuck(table)
        assert len(program) == 66
        _rows(program, table, 4)
        assert len(boolean.circlefuck(table)) == 57

    def test_an_inessential_input_is_read_but_not_tabulated(self) -> None:
        """A degenerate table is the smaller table it really is."""
        assert_analysis_complement("Circlefuck", "read_at")
        assert_analysis_complement(
            "Circlefuck", "symmetric_outputs", "0110100110010110"
        )
        assert len(boolean.circlefuck("11111111")) < len(
            boolean.circlefuck("10101010"),
        )
        assert len(boolean.circlefuck("10101010")) < len(
            boolean.circlefuck("10010110"),
        )
        assert len(boolean.circlefuck("11110000")) < len(
            boolean.circlefuck("10010110"),
        )
        _rows(boolean.circlefuck("11111111"), "11111111", 3)
        _rows(boolean.circlefuck("11110000"), "11110000", 3)


def test_run_uses_native_eof() -> None:
    program = boolean.circlefuck("10")  # reads one input bit
    assert execute("Circlefuck", program, stdin="").unwrap().output == "0"


def _check_constants() -> None:
    from esolangs.languages.circlefuck.interpreter import run

    for n, bit, _options, program in constant_programs("Circlefuck", range(1, 13)):
        for row in ("0" * n, "1" * n):
            io = ReadFirstIO(row + "7", expected=n)
            assert_constant_output(run, program, io, bit, n)
            assert io.input_char() == ord("7")


def test_entries_and_readers_change_where_they_are_shorter() -> None:
    from esolangs.languages.circlefuck.interpreter import run

    language = esolangs.Language("Circlefuck")
    boundaries = construction_boundaries("Circlefuck")
    for label, code in (
        ("row_entries_to_packed", boolean._UNIT),
        ("bit_reader_to_byte_sum", boolean._RAW),
    ):
        for witness, marked in zip(boundaries[label], (False, True), strict=True):
            n, table = witness.arity, witness.table()
            artifact = language.generate(table)
            assert (code in artifact.source) == marked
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
    assert total == 13494

    from esolangs.languages.circlefuck.interpreter import _Machine

    table = "00110110"
    for options in ({}, {"width": 1}, {"balance": True}):
        program = str(esolangs.generate("Circlefuck", table, **options).source)
        io = ReadFirstIO("1117", expected=3)
        machine = _Machine(program, io)
        _steps, _written = measure_run(machine)
        assert io.getvalue() == table[7]
        assert io.input_char() == ord("7")


@pytest.mark.slow
def test_a_constant_span_leaves_the_table() -> None:
    """Every half's and quarter's fold runs every row, at either digit count."""
    for n, parts, digit in product((4, 7), (2, 4), "01"):
        for index in range(parts):
            rng = random.Random(n * 16 + parts + index * 2 + int(digit))
            size = (1 << n) // parts
            cells = [rng.choice("01") for _ in range(1 << n)]
            cells[index * size : (index + 1) * size] = digit * size
            table = "".join(cells)
            plans = list(boolean._plans(n, list(range(n)), table))
            for plan in {plan.block: plan for plan in plans}.values():
                if plan.fold is not None:
                    program = boolean._packed(plan)
                    assert len(program) - program.count("\\\\") == plan.size
                    assert _evaluate("Circlefuck", program, inputs=n) == table


@pytest.mark.medium
def test_packed_entries_answer_every_row() -> None:
    """Every entry value halves out its six rows, through either reader."""
    for n, seed in ((7, 1), (8, 2), (9, 3)):
        rng = random.Random(seed)
        table = "".join(rng.choice("01") for _ in range(1 << n))
        assert boolean._UNIT in boolean.circlefuck(table)
        assert _evaluate("Circlefuck", boolean.circlefuck(table), inputs=n) == table


@pytest.mark.medium
def test_two_classes_of_six_are_counted() -> None:
    assert_two_classes_of_six("Circlefuck", 113)
