"""Boolfuck generator tests."""

import random

import pytest

import esolangs
from scripts.benchmark import WrittenState
from scripts.docs.evidence import construction_boundaries
from tests.support.evaluation import _evaluate
from tests.support.event_io import ReadFirstIO
from tests.support.generator_support import (
    assert_saved_rows,
    constant_programs,
    three_input_corpus_size,
)


@pytest.mark.medium
def test_constants_read_every_byte_and_print_one_digit() -> None:
    from esolangs.languages.boolfuck.interpreter import _Machine

    language = esolangs.Language("Boolfuck")
    for witness in construction_boundaries(language.name)[
        "constant_batched_read_cutoff"
    ]:
        table = witness.table()
        artifact = language.generate(table)
        assert ("[,,,,,,,,>]" in artifact.source) == (witness.arity == 3)
        assert_saved_rows(language, artifact, table, range(len(table)))

    for n, bit, _options, program in constant_programs("Boolfuck", range(1, 13)):
        commands = (14 * n + 11 if n >= 3 else 8 * n + 10) + 2 * int(bit)
        for row in range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1):
            io = ReadFirstIO(f"{row:0{n}b}" + "Q", expected=n)
            machine = _Machine(program, io)
            written = WrittenState(machine.workspace_snapshot())
            steps = 0
            while not machine.halted:
                command = machine.code[machine.state.pc]
                machine.step()
                written.sample(machine.workspace_snapshot())
                steps += int(command in "><+[],;")
                assert steps <= commands
            assert (steps, io.getvalue()) == (commands, bit)
            assert (machine.state.remaining, io.past_end) == (0, 0)
            assert io.input_char() == ord("Q")
    assert three_input_corpus_size("Boolfuck") == 16141


def test_leading_inputs_branch() -> None:
    """Two levels at n=7: a branch stores its block and later inputs walk it."""
    from esolangs.languages.boolfuck.generator import boolfuck

    table = f"{random.Random(7).getrandbits(128):0128b}"
    program = boolfuck(table)
    assert program.startswith(",<,,,,,,,+>[+<+,<")
    assert program.count("]<[+") == 3
    assert _evaluate("Boolfuck", program, inputs=7) == table
