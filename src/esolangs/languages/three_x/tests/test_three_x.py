"""Unit tests for the 3x interpreter."""

import os
import subprocess
import sys
from decimal import Decimal
from fractions import Fraction
from functools import partial
from pathlib import Path

import pytest

from esolangs import ExecutionLimits, Language
from esolangs.exceptions import HaltError
from esolangs.languages.three_x.interpreter import _advance, _Machine, run
from esolangs.runtime.io import ScriptedIO
from esolangs.vm import run_until_halt, run_until_halt_or_cycle
from tests.interpreters import runner
from tests.interpreters.contract import (
    CycleContract,
    SnapshotContract,
    StateViewContract,
)
from tests.support.comments import COMMENT_IDS, COMMENTS, assert_comment_takes_no_step
from tests.support.raises import (
    assert_numeric_token_replayed,
    assert_rejected_with_hint,
)
from tests.support.vm_support import assert_rejected_output_retry

run_program = partial(runner.run_program, run, suppress_eof=False)


class Test3x:
    @pytest.mark.parametrize(
        ("code", "expected"),
        [
            # The literal ends at the first ], so trailing commands still run.
            pytest.param("[A]333x!", "A0", id="literal_skips_past_bracket"),
            pytest.param("3!", "3", id="push_three"),
            # (1-3)/3 = -2/3, printed as a fraction.
            pytest.param("3333333x3xx!", "-2/3", id="fraction_output"),
            # Store 0 under 3, then 3 under 0: the final lookup proves the first
            # binding survived the second, so a binding replaces only its key.
            pytest.param(
                "3333xv3333x3v3^!", "0", id="storing_a_second_key_keeps_the_first"
            ),
            # The loop body runs while the top is nonzero.
            pytest.param("3(33x)!", "0", id="loop_repeats"),
            # Pass 1 ends with a 3 on top (jump back), pass 2 with a 0 (exit).
            pytest.param("333(33x#)!", "0", id="loop_jumps_back_on_nonzero_top"),
            pytest.param("[", "", id="unmatched_print_bracket_prints_nothing"),
        ],
    )
    def test_output(self, code: str, expected: str) -> None:
        assert run_program(code) == expected

    @pytest.mark.medium
    def test_x_operation(self, monkeypatch) -> None:
        from esolangs.languages.three_x.tests.oracle_checks import check_raw_three_x

        check_raw_three_x()
        # (3-3)/3 = 0, (3-0)/3 = 1
        assert run_program("333x!") == "0"
        assert run_program("3333x3x!") == "1"
        for source, stdin, value, prefix in (
            ("?!", "12/5 trailing", "12/5", 1),
            ("?!", "123 trailing", 123, 1),
            ("[hello]", "", "hello", 0),
        ):
            assert_rejected_output_retry(
                "3x",
                source,
                value,
                str(value),
                prefix=prefix,
                stdin=stdin,
                monkeypatch=monkeypatch,
            )

    def test_swap(self) -> None:
        assert run_program("333x3!") == "3"
        assert run_program("333x3#!") == "0"  # swapped

    def test_printing_pops_one_value_at_a_time(self) -> None:
        """``!`` removes the top and leaves everything under it."""
        assert run_program("???!!!", "1\n2\n3\n") == "321"
        assert run_program("????!!!", "1\n2\n3\n4\n") == "432"

    def test_read(self) -> None:
        assert run_program("33?x!", "6\n") == "1"  # (6-3)/3
        assert run_program("?3^!", "6\n") == "3"  # unassigned variable -> 3

    def test_store_and_recall(self) -> None:
        assert run_program("3^!") == "3"  # default value for an unassigned key
        assert run_program("3333xv3^!") == "0"  # store 0 under 3, recall it

    def test_loop(self) -> None:
        # push 1, loop prints 0 then exits on the 0
        assert run_program("3333x3x(33x)!") == "0"
        # push 0, the loop skips
        assert run_program("333x(3)!") == "0"

    def test_error_empty_stack(self) -> None:
        with pytest.raises(HaltError):
            run_program("x")
        with pytest.raises(HaltError):
            run_program("!")
        with pytest.raises(HaltError):
            run_program("#")
        with pytest.raises(HaltError):
            run_program("(")
        with pytest.raises(HaltError):
            run_program(")")

    def test_division_by_a_zero_third_item_halts(self) -> None:
        with pytest.raises(HaltError, match="division by zero"):
            run_program("?33x", "0\n")

    @pytest.mark.parametrize("token", ["1/0", "1/-2", "1/+2", "1_0", "1.5", "1/2/3"])
    def test_bad_rational_input_keeps_prior_state(self, token: str) -> None:
        io = ScriptedIO(token)
        machine = _Machine("[before]3?", io)
        machine.step()
        machine.step()
        before = machine.state
        with pytest.raises(ValueError, match="integer or a fraction"):
            machine.step()
        assert (machine.state, io.getvalue(), io.reads) == (before, "before", 1)

    def test_skipped_loop_counts_nested_brackets(self, monkeypatch) -> None:
        # 333x leaves 0 on top, so the outer ( skips its body; the nested
        # () inside must be counted so the skip stops at the *matching* ),
        # not the inner one, leaving the trailing 3 to be printed
        assert run_program("333x(3()3)3!") == "3"
        assert run_program("333x(())3!") == "3"
        # Parentheses inside a literal do not change the nesting.
        assert run_program("333x([(]3!)3!") == "3"
        assert run_program("333x([)]3!)3!") == "3"

        from esolangs.languages.three_x import interpreter
        from tests.support.prepared_support import check_image_reuse

        check_image_reuse(
            "3x",
            "?([)]!?)?!",
            interpreter,
            "_prepare_source",
            monkeypatch,
            cases=(("0 7", "7"), ("1 0 7", ")17"), ("2 0 7", ")27")),
        )

    def test_error_unmatched_bracket(self) -> None:
        with pytest.raises(HaltError):
            run_program("333x(")
        with pytest.raises(HaltError):
            run_program("3(")
        with pytest.raises(HaltError):
            run_program("33)")


class TestStepMachine:
    def test_stack_commands_replace_or_consume_their_operands(self) -> None:
        """Arithmetic, output, and swap do not leave stale operands behind."""
        three = Fraction(3)
        zero = Fraction(0)
        assert _advance((0, (three, three, three), (), ()), "x") == (
            1,
            (zero,),
            (),
            (),
        )
        assert _advance((0, (three, zero), (), ()), "!") == (1, (three,), (), ())
        assert _advance((0, (three, zero), (), ()), "#") == (1, (zero, three), (), ())

    def test_an_open_paren_on_zero_skips_only_when_it_has_a_target(self) -> None:
        """``(`` on a zero jumps past the loop, or advances with no target."""
        zero = Fraction(0)
        assert _advance((0, (zero,), (), ()), "(") == (1, (zero,), (), ())
        assert _advance((0, (zero,), (), ()), "(", None, 9) == (10, (zero,), (), ())

    def test_a_close_paren_with_no_open_loop(self) -> None:
        """``)`` on a zero falls out of a loop it was never inside."""
        machine = _Machine("?)", ScriptedIO("0\n"))
        while not machine.halted:
            machine.step()
        assert machine.stack == (0,), "the zero is still there, unlooped"
        assert machine.jumps == ()

        def drain(machine: _Machine) -> None:
            while not machine.halted:
                machine.step()

        with pytest.raises(HaltError, match="unmatched"):
            drain(_Machine("?)", ScriptedIO("1\n")))

    def test_an_open_loop_is_recorded_in_jumps(self) -> None:
        machine = _Machine("3()", ScriptedIO(""))
        machine.step()
        machine.step()
        assert machine.jumps == (1,)

    def test_an_unterminated_literal_prints_nothing(self) -> None:
        """``[`` with no closing ``]`` prints the empty string, not the rest."""
        machine = _Machine("[abc", ScriptedIO())
        while not machine.halted:
            machine.step()
        assert machine.io.getvalue() == ""

    def test_a_literal_ends_at_its_own_closer(self) -> None:
        """Each ``[`` takes the *nearest* following ``]``, and may be empty."""
        assert run_program("[a]b[c]") == "ac"
        assert run_program("[hi][yo]") == "hiyo"
        assert run_program("[]") == ""
        # An empty literal alone prints nothing whether its closer is found
        # or missed, so it needs a real literal behind it: a search starting
        # a character late runs past this closer into the next pair.
        assert run_program("[][a]") == "a"

    def test_printing_uses_the_fraction_form_only_when_it_has_to(self) -> None:
        """A whole number prints bare; anything else prints as a fraction."""
        assert run_program("?!", "1/2") == "1/2"
        assert run_program("?!", "4/2") == "2"

    def test_a_closed_literal_prints_its_contents(self) -> None:
        """The companion to the unterminated case: a closed ``[`` prints."""
        closed = _Machine("[abc]", ScriptedIO())
        while not closed.halted:
            closed.step()
        assert closed.io.getvalue() == "abc"

    def test_a_loop_that_reads_is_not_a_cycle(self) -> None:
        """The snapshot holds the input cursor (214c4f77)."""
        io = ScriptedIO("1 1 0")
        assert run_until_halt_or_cycle(_Machine("?(!?)!", io), limit=100)
        assert io.getvalue() == "110"


def _machine(code: object) -> object:
    return _Machine(code, ScriptedIO())


class TestContract(SnapshotContract, CycleContract, StateViewContract):
    """The shared shapes, with this language's own programs."""

    machine = staticmethod(_machine)
    stepping_program = "3"
    halting_program = "3!"
    looping_program = "3()"
    state_views = ("ind", "variables", "ip")
    # Assigns a variable, so `variables` moves.
    viewing_program = "3333xv3^!"


class TestStateViewValues:
    """The named views read the slots they claim, not one another."""

    def test_variables_is_the_variable_map(self) -> None:
        """The assignment lands in ``variables``, and ``memory`` stays empty."""
        machine = _machine("3333xv3^!")
        while not machine.halted:
            machine.step()
        assert machine.variables == {Fraction(3): Fraction(0)}
        assert not hasattr(machine, "memory")


@pytest.mark.medium
@pytest.mark.medium
@pytest.mark.parametrize("options", [(), ("--isolated",)])
def test_cli_transports_exact_large_rationals(
    tmp_path: Path, options: tuple[str, ...]
) -> None:
    large = 10**4800
    numerator = f"{Decimal(large + 3):f}"
    denominator = f"{Decimal(large + 1):f}"
    base = 10**2400
    lower, upper = base + 1, base + 3
    cases = [
        (
            "?![|]?!",
            f"+{numerator} -{numerator}/{denominator}",
            f"{numerator}|-{numerator}/{denominator}",
        ),
        ("3??x!", f"1/{lower} 1/{upper}", f"-2/{Decimal(3 * lower * upper):f}"),
    ]
    path = tmp_path / "program"
    for source, stdin, expected in cases:
        path.write_text(source, encoding="utf-8")
        result = subprocess.run(
            [sys.executable, "-m", "esolangs", "run", *options, "3x", str(path)],
            env={**os.environ, "PYTHONINTMAXSTRDIGITS": "4300"},
            input=stdin.encode(),
            capture_output=True,
            timeout=10,
            check=False,
        )
        assert (result.returncode, result.stdout, result.stderr) == (
            0,
            expected.encode(),
            b"",
        )


@pytest.mark.medium
def test_hints_for_bad_programs_and_input() -> None:
    assert_rejected_with_hint(
        "3x", "?", "fraction with nonzero denominator", stdin="oops"
    )


class TestThreeXUnmatchedOpen:
    def test_a_zero_test_with_no_matching_close_falls_through(self) -> None:
        """``(`` over a zero jumps to its ``)``, or advances when there is none."""
        with pytest.raises(HaltError, match="empty stack"):
            run_program("1(", "")

        language = Language("3x")
        limits = ExecutionLimits(max_steps=1)

        def catch_fault_and_request_stop(machine, *, errors, requested):
            with pytest.raises(HaltError, match=r"unmatched \(") as caught:
                machine.step()
            errors.append(caught.value)
            return requested

        for requested in (False, True):
            for with_breakpoint in (False, True):
                debug = language.make_debugger("3(")
                debug.step()
                errors = []
                callback = partial(
                    catch_fault_and_request_stop, errors=errors, requested=requested
                )
                if with_breakpoint:
                    debug.break_when(callback)
                    execute = partial(debug.run, limits=limits)
                else:
                    execute = partial(
                        run_until_halt, debug, limit=1, stop=partial(callback, debug)
                    )
                with pytest.raises(HaltError, match=r"unmatched \(") as caught:
                    execute()
                assert caught.value is errors[0]
                assert caught.value.observation.completion is None
                assert debug.observation.steps == 1


def test_retry_replays_a_rejected_numeric_token():
    assert_numeric_token_replayed("3x", "?!", "7/2", "7/2")


def test_one_shot_searches_an_unclosed_literal_suffix_once() -> None:
    class Source(str):
        searches = 0

        def find(self, sub, *args):
            self.searches += sub == "]"
            return super().find(sub, *args)

    source = Source("[ok]" + "[" * 2000 + "3!")
    io = ScriptedIO()
    run(source, io)
    assert io.getvalue() == "ok3"
    assert source.searches == 2


def test_deep_stack_keeps_order_through_growth_and_refill() -> None:
    numbers = tuple(range(1, 81))
    io = ScriptedIO(" ".join(map(str, numbers)))
    machine = _Machine("?" * len(numbers) + "!" * len(numbers), io)
    for _ in numbers:
        machine.step()
    saved = machine.state
    for remaining in reversed(range(len(numbers))):
        machine.step()
        assert machine.stack == numbers[:remaining]
    assert io.getvalue() == "".join(map(str, reversed(numbers)))
    machine.state = saved
    assert machine.stack == numbers


def test_equal_fraction_keys_replace_one_binding_and_preserve_saved_state():
    machine = _Machine("??v??v?^", ScriptedIO("1/2 7 2/4 0 3/6"))
    for _ in range(3):
        machine.step()
    saved = machine.state
    while not machine.halted:
        machine.step()
    assert machine.stack == (0,)
    assert machine.variables == {Fraction(1, 2): 0}
    machine.state = saved
    assert machine.variables == {Fraction(1, 2): 7}


@pytest.mark.parametrize("comment", COMMENTS, ids=COMMENT_IDS)
def test_a_comment_takes_no_step(comment: str) -> None:
    assert_comment_takes_no_step("3x", "~3~3~3~x~!~", comment)
