"""bit_tilde generator tests."""

from unittest.mock import patch

import pytest

import esolangs
from esolangs.languages.bit_tilde import generator as boolean
from esolangs.languages.bit_tilde.interpreter import run
from esolangs.runtime.io import ScriptedIO
from scripts.benchmark import WrittenState
from tests.support.analysis_support import assert_analysis_complement
from tests.support.event_io import ReadFirstIO, count_steps
from tests.support.generator_support import (
    assert_halves_in_step,
    assert_parity_at_most_doubles,
    evaluate_generated,
    measure_run,
)
from tests.support.witness_tables import dense


class TestBitTilde:
    def test_single_read_and_output(self) -> None:
        """One read per input and a single final output."""
        program = boolean.bit_tilde("0110")
        # The prologue paints the table and walks to the top of it, so the
        # opening is moves and flips -- no loop, read or print among them.
        assert set(program[: program.index(")")]) <= {">", "~"}
        assert program.count(")") == 2
        assert program.count("(") == 1
        assert program.endswith("(")
        for bit in "01":
            source = boolean._single_lookup([], bit, 2)
            for row in range(4):
                result = esolangs.run("bit~", source, stdin=f"{row:02b}Q").unwrap()
                assert result.output == bit
                assert result.input_position == 2


@pytest.mark.medium
def test_parity_source_at_most_doubles_per_input() -> None:
    assert_parity_at_most_doubles(boolean.bit_tilde, (7, 8), 255)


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
    assert sum(len(boolean.bit_tilde(format(v, "08b"))) for v in range(256)) == 33420
    if bit == "0":
        _check_split_inputs()


def test_xor_window_scratch_read_comes_back_eight() -> None:
    """An ignored input is read into a scratch window eight cells over.

    The excursion goes out eight and must come back eight:
    coming back nine leaves the pointer a cell left of the
    window, the fix-up plants land a cell off, and the program
    walks off the tape.  Each table below is affine with an
    ignored input, so the xor-window form is the shipped one.
    """
    from esolangs.generation.algebraic import affine_form
    from tests.generators.boolean_runners import _runner

    with patch.object(boolean, "signed_sums", return_value=[]):
        assert_analysis_complement("bit~", "read_at", "00011011")
    assert boolean.affine_form is affine_form
    with patch.object(
        boolean,
        "affine_form",
        side_effect=lambda table, n: (
            None
            if (form := affine_form(table, n)) is None
            else form._replace(bias=1 - form.bias)
        ),
    ) as corrupted:
        assert evaluate_generated("bit~", "01101001") == "10010110"
        assert corrupted.called
    run = _runner("bit_tilde")
    for table in ("0011", "1100", "10100101"):
        n = len(table).bit_length() - 1
        program = boolean.bit_tilde(table)
        for row in range(1 << n):
            bits = list(f"{row:0{n}b}")
            assert run(program, bits) == table[row]


def _check_split_inputs() -> None:
    from esolangs.languages.bit_tilde.interpreter import _Machine

    # First-bit exits and odd/even ignored prefixes, including before planting.
    for n, used in ((5, list(range(5))), (6, [1, 2, 3, 4, 5]), (7, [2, 3, 4, 5, 6])):
        table = "".join(
            str(int(all((row >> (n - 1 - i)) & 1 for i in used)))
            for row in range(1 << n)
        )
        for options in ({}, {"width": 1}, {"balance": True}):
            program = esolangs.generate("bit~", table, **options).source
            for row in (0, (1 << n) // 3, (1 << n) - 1):
                io = ScriptedIO(f"{row:0{n}b}Q")
                machine = _Machine("".join(program.split()), io)
                while not machine.halted:
                    machine.step()
                assert io.getvalue() == table[row]
                assert io.reads == n
                assert io.past_end == 0
                assert io.input_char() == ord("Q")
    # Retain source witnesses 6/8 when the ledger's default span moves to 4/6.
    for n, expected_steps, expected_bits in (
        (4, 269, 90),
        (5, 363, 116),
        (6, 533, 165),
        (8, 1611, 480),
    ):
        quarter = 1 << (n - 2)
        e0 = [1] * (quarter - 1) + [0, 1] + [0] * (quarter - 1)
        table = "".join(f"{bit}{1 - bit}" for bit in e0)
        # Its middle inputs interchange, so the counted walk ships it; the
        # witness is the block lookup's.
        program = boolean._program(table).lstrip("<>")
        assert len(program) == 3 * (1 << n) + 19 * n + (55 if n == 8 else 103)
        io = ScriptedIO("0" * n)
        machine = _Machine(program, io)
        steps, written = measure_run(machine)
        assert steps == expected_steps
        assert written.bits == expected_bits


@pytest.mark.medium
def test_quarter_folds_branch_on_every_constant_quarter() -> None:
    from random import Random

    from tests.support.evaluation import _evaluate

    for n in (3, 4, 6):
        quarter = 1 << (n - 2)
        # Random live quarters, so each half takes a lookup or a fold.
        live = "".join(Random(n).choices("01", k=3 * quarter - 2)) + "01"
        for q in range(4):
            for digit in "01":
                table = live[: q * quarter] + digit * quarter + live[q * quarter :]
                if not boolean._constant_quarter(table, n):
                    continue
                program = boolean._branched(table)
                assert _evaluate("bit~", program, inputs=n) == table
    # A first arm that branches, directly or in a fold's live arm, ends where
    # the second arm's guard does not skip: the first shipped wrong.
    for table in ("0001001100001111", "00000000101111000110100110010110"):
        n = len(table).bit_length() - 1
        assert _evaluate("bit~", boolean._branched(table), inputs=n) == table
    # The race picks it at n=11 on random live quarters: 4,188 against 4,483.
    rows = "".join(Random(11).choices("01", k=1536))
    assert boolean.bit_tilde("1" * 512 + rows).startswith("~<<<<<<<<)")


@pytest.mark.parametrize("ignored", [(), (0,), (3,), (7,), (1, 5)])
def test_every_group_count_answers(
    monkeypatch: pytest.MonkeyPatch, ignored: tuple[int, ...]
) -> None:
    """Any split between runs and strides agrees and costs what it was priced."""
    n = 8
    used = [i for i in range(n) if i not in ignored]
    core = dense(len(used))
    table = "".join(
        core[int("".join(f"{row:0{n}b}"[i] for i in used), 2)] for row in range(1 << n)
    )
    steps = len(used) - 2
    sizes = []
    for runs in range(steps + 1):
        monkeypatch.setattr(boolean, "run_inputs", lambda _, runs=runs: runs)
        program = boolean._lookup(table, n)
        sizes.append(len(program) - boolean.jump_cost(runs, steps))
        for row in {0, 255, 30, 31, *range(0, 256, 11)}:
            io = ScriptedIO(f"{row:0{n}b}")
            run(program, io)
            assert io.getvalue() == table[row]
    assert len(set(sizes)) == 1


def test_two_numbers_are_read_in_step() -> None:
    assert_halves_in_step("bit~", 292)
