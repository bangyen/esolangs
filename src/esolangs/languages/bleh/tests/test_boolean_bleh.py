"""Tests for the Bleh Boolean generator."""

import pytest

import esolangs
from esolangs import run
from esolangs.exceptions import HaltError
from tests.support.analysis_support import assert_analysis_complement
from tests.support.event_io import ReadFirstIO
from tests.support.generator_support import (
    assert_every_row,
    assert_halves_in_step,
    measure_run,
)

#: Nonconstant one- and two-input tables; a diagram's folding bugs show here first.
TABLES = [format(i, f"0{2**n}b") for n in (1, 2) for i in range(1, 2**2**n - 1)]


def test_every_row_prints_its_answer() -> None:
    assert_analysis_complement("Bleh", "decision_layers")
    for table in [*TABLES, "00010111", "01101001", "11101000"]:
        program = esolangs.generate("Bleh", table).source
        assert_every_row("Bleh", table, program=program)


@pytest.mark.medium
def test_constants_read_first_within_bounds_and_keep_a_sentinel() -> None:
    from esolangs.languages.bleh.interpreter import _Machine

    for n in (*range(1, 13), 19, 20, 21):
        for bit in "01":
            for options in ({}, {"width": 1}, {"balance": True}):
                program = esolangs.generate("Bleh", bit * (1 << n), **options).source
                if not options:
                    if n == 8:
                        assert len(program) == 97
                    assert program.count("a::next()") == 1
                    assert program.count("2()") == n
                rows = range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1)
                for row in rows:
                    stdin = esolangs.encode_inputs(
                        "Bleh", list(map(int, format(row, f"0{n}b")))
                    )
                    io = ReadFirstIO(stdin + "Q", expected=n)
                    machine = _Machine(program, io)
                    steps, _written = measure_run(machine, limit=12 * n + 6)
                    assert machine.halted
                    assert io.getvalue() == bit
                    assert steps == 11 * n + row.bit_count() + 6
                    assert io.reads == n
                    assert not io.past_end
                    assert io.input_char() == ord("Q")
    assert (
        sum(len(esolangs.generate("Bleh", format(v, "08b")).source) for v in range(256))
        == 27178
    )

    from esolangs.languages.bleh.tests.oracle_checks import check_accounting_bleh

    check_accounting_bleh()


def test_skipped_reads_reject_eof() -> None:
    for table, stdin in (("00", ""), ("0011", "0"), ("0101", ""), ("01", "")):
        with pytest.raises(HaltError, match="no branch"):
            run("Bleh", esolangs.generate("Bleh", table).source, stdin=stdin).unwrap()


def test_node_names_avoid_the_entrypoint_and_the_selectors() -> None:
    from esolangs.languages.bleh.generator import _LETTERS, _name

    index = 0
    for letter in "main":
        index = index * len(_LETTERS) + _LETTERS.index(letter) + 1
    assert _name(index - 1) == "mai0"
    names = [_name(i) for i in range(5000)]
    assert len(set(names)) == len(names)
    assert not {"o", "q", "s", "u", "z"} & set(names)


def test_interchangeable_inputs_drop_answers_from_a_literal() -> None:
    """Majority of 12 is 121 chars; a class of weight 5 matches off five bits."""
    majority = "".join(str(int(2 * r.bit_count() > 12)) for r in range(1 << 12))
    assert len(esolangs.generate("Bleh", majority).source) == 121
    # Inputs 0, 2, 4, 6 and 1, 3, 5, 7 of 9, input 8 ignored: every row.
    answers = "0010110100111010001101011"
    table = "".join(
        answers[(r >> 1 & 0xAA).bit_count() * 5 + (r >> 1 & 0x55).bit_count()]
        for r in range(512)
    )
    artifact = esolangs.generate("Bleh", table)
    assert "[_,_,_,_,_,r..]=r;" in artifact.source
    assert "o:x={z::next();x};" in artifact.source
    for r in range(512):
        bits = [r >> (8 - j) & 1 for j in range(9)]
        assert artifact.evaluate(bits).answer == table[r]


def test_two_numbers_are_read_in_step() -> None:
    assert_halves_in_step("Bleh", 228)
