"""Bitdeque interpreter behavior."""

import sys
from functools import partial

import pytest

import esolangs
from esolangs import run as execute
from esolangs.exceptions import HaltError
from esolangs.languages.bitdeque.interpreter import _Machine, run
from esolangs.languages.bitdeque.tests import deque_of
from esolangs.results import Completion
from esolangs.runtime.io import IO, ScriptedIO
from tests.interpreters.contract import (
    CycleContract,
    SnapshotContract,
    StateViewContract,
    machine_factory,
)
from tests.interpreters.runner import run_printing
from tests.support.fixtures import text
from tests.support.raises import assert_rejected_with_hint
from tests.support.vm_support import assert_rejected_output_retry

run_and_capture = partial(run_printing, run)


class TestBitdeque:
    def test_invert_then_push(self, monkeypatch) -> None:
        assert deque_of(run_and_capture("INVERT PUSH PUSH")) == "1 1"

        from esolangs.languages.bitdeque import interpreter
        from tests.support.prepared_support import check_image_reuse

        check_image_reuse(
            "Bitdeque",
            "INVERT PUSH PUSH",
            interpreter,
            "_prepare_source",
            monkeypatch,
            cases=(("", "Deque: 1 1\nRegister: 1"),) * 3,
        )

    def test_goto_is_conditional_and_counts_from_one(self) -> None:
        """GOTO jumps only on a nonzero register, and counts from one."""
        assert deque_of(run_and_capture("GOTO 2 PUSH PUSH")) == "0 0"
        # GOTO 3 lands on the first PUSH; 0-based it would skip to the second.
        assert deque_of(run_and_capture("INVERT GOTO 3 PUSH PUSH")) == "1 1"
        assert deque_of(run_and_capture("GOTO 0 PUSH")) == "0"
        with pytest.raises(HaltError, match="GOTO 0 names no command"):
            run_and_capture("INVERT GOTO 0 PUSH")

    @pytest.mark.parametrize(
        "code", ["INVERTPUSH", "PUSHPOP", "GOTO12", "INVERT GOTO 2PUSH"]
    )
    def test_commands_require_whitespace_boundaries(self, code: str) -> None:
        with pytest.raises(ValueError, match="is not a Bitdeque command"):
            run_and_capture(code)

    @pytest.mark.medium
    def test_inject_push_and_eject_take_the_right_ends(self) -> None:
        """PUSH appends the back, INJECT the front, EJECT pops the front."""
        from esolangs.languages.bitdeque.tests.oracle_checks import check_raw_bitdeque

        check_raw_bitdeque()
        assert deque_of(run_and_capture("INVERT PUSH INVERT INJECT")) == "0 1"
        assert deque_of(run_and_capture("INVERT PUSH PUSH INVERT INJECT")) == "0 1 1"
        assert deque_of(run_and_capture("INVERT PUSH PUSH INVERT PUSH")) == "1 1 0"
        assert deque_of(run_and_capture("INVERT PUSH INVERT PUSH EJECT PUSH")) == "0 1"
        assert deque_of(run_and_capture("INVERT PUSH INVERT PUSH POP PUSH")) == "1 0"

    def test_taking_from_an_empty_deque_gives_zero(self) -> None:
        """POP and EJECT on an empty deque clear the register."""
        assert deque_of(run_and_capture("INVERT POP PUSH")) == "0"
        assert deque_of(run_and_capture("INVERT EJECT PUSH")) == "0"


#: The wiki's Hello, world!, its ``[c] bits:`` labels dropped.
_WIKI_HELLO = text("bitdeque", "wiki_hello.txt")


class TestTheWikiExample:
    def test_hello_world_leaves_its_seven_bit_codes_in_the_deque(self) -> None:
        bits = deque_of(run_and_capture(_WIKI_HELLO)).replace(" ", "")
        assert bits == "".join(format(ord(c), "07b") for c in "Hello, world!")

    @pytest.mark.parametrize(
        ("productions", "queue", "left"),
        [
            (("011", "10", "101"), "1", "1101"),
            (("01", "", "0"), "1101", "010"),
            (("1", "00"), "01", "00"),
        ],
    )
    def test_the_cyclic_tag_construction(self, productions, queue, left) -> None:
        """It halts once the last production is produced from."""

        def push(bits: str) -> str:
            return "".join(
                " PUSH" if bit == "0" else " INVERT PUSH INVERT" for bit in bits
            )

        starts = [len(push(queue).split()) + 1]
        for production in productions:
            starts.append(starts[-1] + 3 + len(push(production).split()))
        code = push(queue)
        for production, after in zip(
            productions, [*starts[1:-1], starts[0]], strict=True
        ):
            code += f" EJECT INVERT GOTO {after}{push(production)}"
        assert deque_of(run_and_capture(code).replace(" ", "")) == left

    @pytest.mark.medium
    def test_a_goto_past_the_last_command_ends_the_run(self) -> None:
        assert deque_of(run_and_capture("INVERT GOTO 9 PUSH")) == ""
        api = esolangs.Language("Bitdeque")
        code = "INVERT PUSH GOTO\n" + "٩" * 4301
        limits = esolangs.ExecutionLimits(max_steps=3)
        cap = sys.get_int_max_str_digits()
        try:
            sys.set_int_max_str_digits(4300)
            for options in (
                {},
                {"limits": limits},
                {"isolated": True, "limits": limits},
            ):
                result = api.run(code, **options).unwrap()
                assert deque_of(result.output) == "1"
                assert result.completion.kind is Completion.POST_HALT
            debugger = api.make_debugger(code)
            assert debugger.run(limits=limits) == "halted"
            assert debugger.ip == 10**4301 - 2
            assert debugger.observation.steps == 3
            assert deque_of(debugger.output) == "1"
        finally:
            sys.set_int_max_str_digits(cap)


class TestStepMachine:
    def test_step_tracks_cursor_register_and_deque(self) -> None:
        machine = _Machine("INVERT PUSH", IO())
        assert (machine.ind, machine.reg, machine.deq) == (0, 0, ())
        machine.step()  # INVERT flips the register
        assert (machine.ind, machine.reg) == (1, 1)
        machine.step()  # PUSH appends the register
        assert machine.deq == (1,)
        assert machine.halted
        machine.step()  # the post-halt step renders, and moves nothing
        assert machine.ind == 2

    def test_the_deque_renders_once_however_far_it_is_stepped(
        self, monkeypatch
    ) -> None:
        """The post-halt step prints the deque, and only the first one does."""
        io_obj = ScriptedIO()
        machine = _Machine("PUSH INVERT", io_obj)
        while not machine.halted:
            machine.step()
        assert io_obj.getvalue() == ""  # nothing until the step past the halt
        machine.step()
        assert deque_of(io_obj.getvalue()) == "0"
        for _ in range(3):
            machine.step()
        assert deque_of(io_obj.getvalue()) == "0"
        cases = (
            ("INVERT PUSH PUSH", "Deque: 1 1\nRegister: 1", 3),
            ("INVERT", "Deque:\nRegister: 1", 1),
        )
        for source, output, steps in cases:
            assert_rejected_output_retry(
                "Bitdeque",
                source,
                output,
                output,
                prefix=steps,
                monkeypatch=monkeypatch,
                unchanged_if_unwritten=True,
                following_writes=(),
            )


class TestContract(SnapshotContract, CycleContract, StateViewContract):
    """The shared shapes, with this language's own programs."""

    machine = staticmethod(machine_factory(_Machine, IO))
    stepping_program = "PUSH"
    halting_program = "INVERT PUSH"
    looping_program = "INVERT GOTO 2"
    # `rendered` guards the end-of-run deque dump, so it only flips on the
    # step past the halt; it is read either side here, and `ip`/`memory` are
    # what the run moves.
    state_views = ("rendered", "ind", "memory")
    viewing_program = "INVERT PUSH"
    # `rendered` latches on the step *past* the halt, and the check
    # stops at the halt, so no program can move it here.
    constant_views = frozenset({"rendered"})


@pytest.mark.parametrize(
    ("code", "word"),
    [("xPUSH", "xPUSH"), ("x y PUSH", "x"), ("PUSH x INVERT", "x"), ("PUSH x y", "x")],
)
def test_stray_text_is_rejected_with_the_first_invalid_word(
    code: str, word: str
) -> None:
    expected = (
        f"{word!r} is not a Bitdeque command; the commands are "
        "INJECT, PUSH, EJECT, POP, INVERT and GOTO n, in upper case"
    )
    with pytest.raises(ValueError, match="not a Bitdeque command") as caught:
        run_and_capture(code)
    assert str(caught.value) == expected


@pytest.mark.medium
def test_malformed_source_carries_a_repair_hint() -> None:
    assert_rejected_with_hint("Bitdeque", "PUHS", "did you mean 'PUSH'")


class TestBitdequeRefusesNonsense:
    """A non-command is refused, not skipped."""

    @pytest.mark.medium
    def test_refuses_nonsense_and_still_runs_a_real_program(self) -> None:
        """``findall`` kept what matched and dropped the rest in silence."""
        with pytest.raises(esolangs.ProgramError, match="not a Bitdeque command"):
            execute(
                "Bitdeque",
                "PUSH FROB PUSH",
                stdin="",
                limits=esolangs.ExecutionLimits(execution_timeout=5),
            ).unwrap()
        # The whole language was a no-op for anyone who guessed the case.
        with pytest.raises(esolangs.ProgramError, match="upper case"):
            execute(
                "Bitdeque",
                "push invert push",
                stdin="",
                limits=esolangs.ExecutionLimits(execution_timeout=5),
            ).unwrap()
        # Three refusals are worth nothing if the valid case broke.
        assert (
            execute(
                "Bitdeque",
                "PUSH INVERT PUSH",
                stdin="",
                limits=esolangs.ExecutionLimits(execution_timeout=5),
            )
            .unwrap()
            .output
            == "Deque: 0 1\nRegister: 1"
        )
