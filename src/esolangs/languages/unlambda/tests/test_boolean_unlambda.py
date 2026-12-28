"""unlambda generator tests."""

import pytest

import esolangs
from scripts.benchmark import WrittenState
from scripts.plain_audit import random_tables
from tests.support.event_io import ReadFirstIO, count_steps
from tests.support.generator_support import (
    constant_programs,
)


def test_a_constant_reads_every_input() -> None:
    from esolangs.languages.unlambda.interpreter import _Machine

    for n, bit, options, program in constant_programs("Unlambda", range(1, 13)):
        if not options:
            assert len(program) == 4 * n + 2
        for row in range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1):
            stdin = esolangs.encode_inputs("Unlambda", list(map(int, f"{row:0{n}b}")))
            io = ReadFirstIO(stdin + "7", expected=n)
            machine = _Machine(program, io)
            written = WrittenState(machine.workspace_snapshot())
            steps = count_steps(machine, 999, written=written)
            assert io.getvalue() == bit
            assert io.past_end == 0
            assert io.input_char() == ord("7")
            if not options:
                assert steps == 14 * n + 2


def test_a_quad_list_answers_every_row() -> None:
    from esolangs.languages.unlambda.generator import _quad_list

    every = "".join(f"{value:04b}" for value in range(16))
    for rows, n, used in (
        (every, 6, [0, 1, 2, 3, 4, 5]),
        (every, 7, [0, 1, 2, 3, 4, 5]),
        ("0110100111010001", 8, [1, 3, 4, 6]),
        ("01101001", 3, [0, 1, 2]),
    ):
        program = _quad_list(rows, n, used)
        for row, bit in enumerate(rows):
            for filler in "01":
                text = [filler] * n
                for place, digit in zip(used, f"{row:0{len(used)}b}", strict=True):
                    text[place] = digit
                run = esolangs.run("Unlambda", program, stdin="".join(text)).unwrap()
                assert run.output == bit
                assert run.input_position == n
                assert run.input_past_end == 0


def _looped_program(table: str, n: int) -> str:
    from esolangs.generation.projection import essential_inputs, read_at
    from esolangs.languages.unlambda.generator import _quad_list

    used = essential_inputs(table, n)
    return _quad_list(read_at(table, used, n), n, used)


def _misses(program: str, table: str, n: int) -> tuple[int, int]:
    """Count the rows whose printed answer is wrong, and those read short or past."""
    answers = misread = 0
    for row, bit in enumerate(table):
        run = esolangs.run("Unlambda", program, stdin=f"{row:0{n}b}").unwrap()
        answers += run.output != bit
        misread += run.input_position != n or run.input_past_end != 0
    return answers, misread


# 768 runs at n=8: 4.2 to 6.8 s locally.
@pytest.mark.slow
def test_a_looped_quad_list_reads_one_input_a_level(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """One level repeated by a numeral reads each index input once, in order.

    Random n=8 #0 ships it; a numeral one short or one over misreads every row
    and prints a wrong answer on 108 and 194 of the 256.
    """
    from esolangs.languages.unlambda import generator

    table = next(iter(random_tables(8).values()))
    program = _looped_program(table, 8)
    assert program == esolangs.generate("Unlambda", table).source
    assert generator._LEVEL in program
    assert _misses(program, table, 8) == (0, 0)
    # _times recurses through the module, so the numerals are written first.
    numerals = {count: generator._times(count) for count in range(1, 9)}
    for step, wrong in ((-1, 108), (1, 194)):
        monkeypatch.setattr(generator, "_times", lambda m, d=step: numerals[m + d])
        control = _looped_program(table, 8)
        assert generator._LEVEL in control
        assert _misses(control, table, 8) == (wrong, 256)


def test_a_looped_quad_list_reads_past_an_ignored_input() -> None:
    """A leading one is read past in front; one between levels splits the runs."""
    rest = next(iter(random_tables(6).values()))
    leading = rest * 2
    middle = "".join(rest[(row >> 4) << 3 | row & 7] for row in range(1 << 7))
    for table, mark in ((leading, "``@i`"), (middle, "``s`k``s`k@k")):
        program = _looped_program(table, 7)
        assert mark in program
        assert program.startswith("``@i`") == (table == leading)
        assert _misses(program, table, 7) == (0, 0)
