"""Boolfuck generator tests."""

import random

import pytest

import esolangs
from scripts.benchmark import WrittenState
from scripts.docs.evidence import construction_boundaries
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
    assert three_input_corpus_size("Boolfuck") == 15421


@pytest.mark.slow
def test_the_swim_reads_each_input_whole_and_nothing_past_it() -> None:
    from esolangs.languages.boolfuck.interpreter import _Machine
    from esolangs.languages.boolfuck.lifecycle import CAPABILITIES
    from esolangs.runtime._drive import drive
    from esolangs.runtime.io import ScriptedIO

    rng = random.Random(25)
    for n, rows in ((5, None), (6, None), (7, None), (8, None), (10, 6), (12, 2)):
        for ones in (1, 3):
            # A quarter or three quarters ones.
            table = "".join(str(int(rng.randrange(4) < ones)) for _ in range(1 << n))
            program = esolangs.generate("Boolfuck", table).source
            assert "[>,<,,,,,,,<]>+" in program
            picked = range(1 << n) if rows is None else rng.sample(range(1 << n), rows)
            for row in (*picked, (1 << n) - 1):
                io = ScriptedIO(f"{row:0{n}b}")
                machine = _Machine(program, io)
                drive(machine, policy=CAPABILITIES.completion)
                # n characters, all eight bits of each, and no read past the end.
                assert (io.reads, machine.state.remaining, io.past_end) == (n, 0, 0)
                assert io.getvalue() == table[row], (n, row)
