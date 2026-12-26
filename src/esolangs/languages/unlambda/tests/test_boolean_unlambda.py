"""unlambda generator tests."""

import esolangs
from scripts.benchmark import WrittenState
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
