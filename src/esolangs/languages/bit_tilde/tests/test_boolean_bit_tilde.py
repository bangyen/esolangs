"""bit_tilde generator tests."""

import random
from unittest.mock import patch

import pytest

import esolangs
from esolangs.generation.machine import machine
from esolangs.generation.projection import input_weights
from esolangs.languages.bit_tilde import generator as boolean
from esolangs.languages.bit_tilde.interpreter import run
from esolangs.runtime.io import ScriptedIO
from scripts.benchmark import WrittenState
from tests.support.analysis_support import assert_analysis_complement
from tests.support.evaluation import _evaluate
from tests.support.event_io import ReadFirstIO, count_steps
from tests.support.generator_support import (
    assert_parity_at_most_doubles,
)


class TestBitTilde:
    def test_single_read_and_output(self) -> None:
        """One read per input and a single final output."""
        program = boolean.bit_tilde("0110")
        # The prologue paints the table and walks to the foot of it, so the
        # opening is moves and flips -- no loop, read or print among them.
        assert set(program[: program.index(")")]) <= {"<", "~"}
        assert program.count(")") == 2
        assert program.count("(") == 1
        assert program.endswith("(")


@pytest.mark.medium
def test_parity_source_at_most_doubles_per_input() -> None:
    assert_parity_at_most_doubles(boolean.bit_tilde, (7, 8), 214)


@pytest.mark.medium
@pytest.mark.parametrize("bit", "01")
def test_every_constant_row_within_written_state_bound(bit: str) -> None:
    from esolangs.languages.bit_tilde.interpreter import _Machine

    for n in range(1, 13):
        for options in ({}, {"width": 1}, {"balance": True}):
            program = esolangs.generate("bit~", bit * (1 << n), **options).source
            commands = n + 17 + 9 * int(bit)
            # Tape through cell 18/22, four pointer bits, cursor and input.
            workspace = 23 + 4 * int(bit) + commands.bit_length() + n.bit_length()
            for row in range(1 << n) if n in (1, 2, 3, 8) else (0, 1, (1 << n) - 1):
                stdin = esolangs.encode_inputs("bit~", list(map(int, f"{row:0{n}b}")))
                io = ReadFirstIO(stdin + "Q", expected=n)
                machine = _Machine("".join(program.split()), io)
                written = WrittenState(machine.workspace_snapshot())
                steps = count_steps(machine, commands, written=written)
                assert steps == commands
                assert written.bits == workspace
                assert io.getvalue() == bit
                assert io.input_char() == ord("Q")
    assert sum(len(boolean.bit_tilde(format(v, "08b"))) for v in range(256)) == 36426


def test_ignored_inputs_are_projected() -> None:
    with patch.object(boolean, "signed_sum", return_value=None):
        assert_analysis_complement("bit~", "input_weights", "00011011")


@pytest.mark.medium
@pytest.mark.parametrize("n", [3, 4, 5, 6, 8])
def test_marked_blocks_answer_every_row(n: int) -> None:
    """Even and odd counts of steps; ignored inputs before, among and after."""
    rng = random.Random(n)
    core = "".join(rng.choices("01", k=1 << n))
    for ignored in ((), (0,), (n // 2,), (n,), (0, 1, n + 1)):
        arity = n + len(ignored)
        used = [i for i in range(arity) if i not in ignored]
        rows = [
            sum((row >> (arity - 1 - i) & 1) << (n - 1 - k) for k, i in enumerate(used))
            for row in range(1 << arity)
        ]
        weights = [int(i in used) for i in range(arity)]
        program = boolean._blocks(weights, core)
        for row in rng.sample(range(1 << arity), min(1 << arity, 32)):
            io = ScriptedIO(f"{row:0{arity}b}Q")
            run(program, io)
            assert io.getvalue() == core[rows[row]]
            assert io.input_char() == ord("Q")


def test_negative_weights_answer_every_row() -> None:
    """a < b takes b's bits off a's, an ignored input before and between."""
    table = "".join(str(int((row >> 3 & 3) < (row & 3))) for row in range(64))
    program = boolean._summed(*input_weights(table, 6))
    assert ">~{" in program
    assert _evaluate("bit~", program, inputs=6) == table


def test_few_states_are_walked() -> None:
    adjacent = "".join(str(int(row & row >> 1 > 0)) for row in range(1 << 12))
    artifact = esolangs.generate("bit~", adjacent)
    assert len(artifact.source) == 309
    for row in range(0, 1 << 12, 131):
        bits = [row >> 11 - at & 1 for at in range(12)]
        assert artifact.evaluate(bits).answer == adjacent[row]
    found = machine(adjacent[:64], 127)
    assert found is not None
    assert _evaluate("bit~", boolean._walked(found, 6), inputs=6) == adjacent[:64]
