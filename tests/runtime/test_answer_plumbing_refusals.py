"""How the API refuses, and what it says while refusing."""

from __future__ import annotations

import contextlib
import re
import signal
import sys

import pytest

import esolangs
import esolangs.debugger as debugger_api
from esolangs.runtime._artifact_source import check_program
from tests.support.execution import run_guard as _run
from tests.support.execution import run_observed
from tests.support.generator_support import evaluate_generated, verify_generated
from tests.support.pick import diverging_table, first, languages, one
from tests.support.reference import REFERENCE


class TestTheNewChecksRefuseTheirOwnBadInput:
    """The arguments the round's new parameters can be given wrongly."""

    def test_encode_inputs_names_a_non_string_table(self) -> None:
        """It is a table's *type* that is wrong, not the bit count."""
        with pytest.raises(esolangs.TruthTableError, match="got int"):
            esolangs.encode_inputs(REFERENCE, [1, 0], truth_table=110)

    def test_evaluate_names_a_non_string_table(self) -> None:
        """Reported before any generator sees it, for the same reason."""
        with pytest.raises(esolangs.TruthTableError, match="got list"):
            evaluate_generated(REFERENCE, [0, 1, 1, 0])


class TestEveryAuditedCapIsCatchable:
    """The n=11 probe that found the first five was bounded by n=11."""

    @pytest.mark.slow
    @pytest.mark.weekly
    @pytest.mark.cost_evidence("an unclassified exception from any n=12 generator")
    def test_nothing_escapes_the_contract_at_twelve_inputs(self) -> None:
        """A periodic table, so the generators that blow up stay small."""
        table = "0010" * (1 << 10)
        escaped = []
        for name in esolangs.list_languages():
            try:
                esolangs.generate(name, table)
            except esolangs.EsolangError:
                pass
            except Exception as exc:
                escaped.append(f"{name}: {type(exc).__name__}")
        assert not escaped, escaped


class TestErrorsSurviveAProcessBoundary:
    """The library's commonest error could not come home from a worker."""

    @pytest.mark.medium
    def test_input_exhausted_round_trips(self) -> None:
        """It built its message in ``__init__``, so unpickling passed one arg."""
        import pickle

        program = esolangs.generate(REFERENCE, "10010110")
        with pytest.raises(esolangs.InputExhaustedError) as caught:
            esolangs.run(
                REFERENCE,
                program,
                stdin="10",
                limits=esolangs.ExecutionLimits(execution_timeout=10),
            ).unwrap()
        restored = pickle.loads(pickle.dumps(caught.value))
        assert str(restored) == str(caught.value)
        assert restored.reads == caught.value.reads
        assert restored.supplied == caught.value.supplied
        # Both were dropped: the constructor arguments alone were replayed.
        assert restored.partial_output == caught.value.partial_output
        assert restored.__notes__ == caught.value.__notes__

    def test_unknown_language_does_not_grow_its_message(self) -> None:
        """It re-applied its prefix on every hop: "unknown language: " twice."""
        import pickle

        with pytest.raises(esolangs.UnknownLanguageError) as caught:
            esolangs.describe("nosuchlang")
        current: BaseException = caught.value
        for _ in range(3):
            current = pickle.loads(pickle.dumps(current))
        assert str(current) == str(caught.value)


class TestAnUnknownNameIsShownReadably:
    """A bare rendering can be a lie, and was for two shapes of input."""

    def test_an_empty_name_is_not_a_hole_in_a_sentence(self) -> None:
        """It read ``unknown language: ; `esolangs list` shows all of them``."""
        with pytest.raises(esolangs.UnknownLanguageError, match="unknown language: ''"):
            esolangs.describe("")

    def test_an_unprintable_name_is_quoted(self) -> None:
        """Otherwise the message renders the control character and lies."""
        with pytest.raises(esolangs.UnknownLanguageError) as caught:
            esolangs.describe("brain\x00fuck")
        assert "\\x00" in str(caught.value)

    def test_an_ordinary_miss_stays_unquoted(self) -> None:
        """Quoting every miss to cover the rare one makes the common case worse."""
        with pytest.raises(
            esolangs.UnknownLanguageError, match="unknown language: zzzz"
        ):
            esolangs.describe("zzzz")


class TestATableLengthNamesTheNearestLegalOnes:
    """The rule without the arithmetic, on the likeliest first error."""

    @pytest.mark.parametrize(
        ("table", "expected"),
        [
            ("0" * 3, "3 is between 2 (1 input) and 4 (2 inputs)"),
            ("0" * 100, "100 is between 64 (6 inputs) and 128 (7 inputs)"),
        ],
    )
    def test_the_brackets_are_named(self, table: str, expected: str) -> None:
        """And singular where it should be: "1 input", not "1 inputs"."""
        with pytest.raises(esolangs.TruthTableError, match=re.escape(expected)):
            esolangs.generate(REFERENCE, table)

    def test_an_empty_table_gets_no_brackets(self) -> None:
        """``2 ** -1`` is 0.5, so the arithmetic does not apply to nothing."""
        with pytest.raises(esolangs.TruthTableError) as caught:
            esolangs.generate(REFERENCE, "")
        assert "is between" not in str(caught.value)

    def test_the_brackets_are_actually_legal_lengths(self) -> None:
        """The message would be worse than none if it named an unusable size."""
        with pytest.raises(esolangs.TruthTableError) as caught:
            esolangs.generate(REFERENCE, "0" * 6)
        for length in (4, 8):
            assert f"{length} (" in str(caught.value)
            esolangs.generate(REFERENCE, "0" * length)  # so it builds


class TestASurroundingSpaceResolves:
    """Almost every name already tolerated one, and the one that did not."""

    @pytest.mark.parametrize("pad", [" {} ", "\t{}\n"])
    def test_every_language_tolerates_surrounding_space(self, pad: str) -> None:
        """All of them, because the one that failed was not the obvious one."""
        for name in esolangs.list_languages():
            assert esolangs.describe(pad.format(name)).name == name


class TestABadStdinIsAnArgumentFault:
    """Four entry points filed it as a *program* fault, and one did not."""

    @pytest.mark.parametrize(
        "call",
        [
            lambda: esolangs.run(REFERENCE, ",.", stdin=["0"]).unwrap().output,
            lambda: check_program(REFERENCE, ",.", ["0"]),
            lambda: debugger_api.make_vm(REFERENCE, ",.", stdin=["0"]),
            lambda: debugger_api.make_debugger(REFERENCE, ",.", stdin=["0"]),
        ],
    )
    def test_every_entry_point_agrees(self, call: object) -> None:
        """One fault, one class -- ``except ArgumentError`` has to cover all four."""
        with pytest.raises(esolangs.ArgumentError, match="stdin must be a string"):
            call()

    def test_a_bad_program_is_still_a_program_error(self) -> None:
        """The change must not blur the distinction the other way."""
        with pytest.raises(esolangs.ProgramError, match="program must be a string"):
            esolangs.run(REFERENCE, 42, stdin="").unwrap()


class TestBoolsAreRefusedForAStatedReason:
    """ "must be 0 or 1" reads as wrong when you passed True, which is 1."""

    def test_the_message_says_why(self) -> None:
        """The exclusion is deliberate and the reason is a past wrong answer."""
        with pytest.raises(esolangs.ArgumentError, match="True == 1"):
            esolangs.encode_inputs(REFERENCE, [True, False])


class TestRawInputKeepsItsNativeMeaning:
    @pytest.mark.medium
    def test_extra_input_does_not_change_the_row(self) -> None:
        program = esolangs.generate(REFERENCE, "00011011")
        assert (
            esolangs.run(
                REFERENCE,
                program,
                stdin="1\n1\n0\n0\n1\n1\n",
                limits=esolangs.ExecutionLimits(execution_timeout=10),
            )
            .unwrap()
            .output
            == "0"
        )


class TestReadAnswerExplainsInWords:
    """The regex was the whole explanation for the two pattern languages."""

    @pytest.mark.parametrize(
        "name",
        [
            name
            for name in languages(answer_mode="dump")
            if esolangs.describe(name).answer_pattern
            and esolangs.describe(name).answer_convention
        ],
    )
    def test_the_note_leads_and_the_pattern_follows(self, name: str) -> None:
        """Both halves, in that order."""
        with pytest.raises(esolangs.ProgramError) as caught:
            esolangs.read_answer(name, "garbage")
        message = str(caught.value)
        note = str(esolangs.describe(name).answer_convention)
        pattern = str(esolangs.describe(name).answer_pattern)
        assert note in message
        # The pattern is rendered with !r, so a backslash in it is doubled.
        assert repr(pattern) in message
        assert message.index(note) < message.index(repr(pattern))

    @pytest.mark.parametrize(
        ("output", "says"),
        [
            ("garbage", "as the last character"),
            ("answer: unknown\n", "expected '0' or '1'"),
            ("no digits here!", "no answer this could read"),
        ],
    )
    def test_a_plain_language_is_unchanged(self, output: str, says: str) -> None:
        """No pattern, no note, and nothing to add -- it was already clear."""
        with pytest.raises(esolangs.ProgramError, match=re.escape(says)) as caught:
            esolangs.read_answer(REFERENCE, output)
        assert "matched with" not in str(caught.value)

    def test_every_dump_language_says_something_in_words(self) -> None:
        """The general claim, not the two cases that prompted it."""
        for name in esolangs.list_languages():
            facts = esolangs.describe(name)
            if facts.answer_mode != "dump":
                continue
            with pytest.raises(esolangs.ProgramError) as caught:
                esolangs.read_answer(name, "garbage")
            note = facts.answer_convention
            assert note is not None, f"{name} reads a dump but states no convention"
            assert str(note) in str(caught.value), name


class TestATimeoutCannotKillTheProcess:
    """The test-only alarm guard's defects; public ``run`` uses a worker."""

    def test_a_bound_too_short_to_service_is_refused(self) -> None:
        """The floor, which is what makes restoring the disposition safe."""
        with pytest.raises(esolangs.ArgumentError, match=r"at least 0\.001"):
            run_observed(REFERENCE, "+.", stdin="", timeout=0.0001)

    @pytest.mark.parametrize(
        "handler",
        # ``SIG_DFL``, which the previous fix kept for itself, and a custom
        # handler -- the case that always worked, kept so it cannot regress.
        [signal.SIG_DFL, lambda _signum, _frame: None],
        ids=["default", "custom"],
    )
    def test_the_caller_gets_their_disposition_back(self, handler: object) -> None:
        previous = signal.signal(signal.SIGALRM, handler)
        try:
            program = esolangs.generate(REFERENCE, "0110")
            stdin = esolangs.encode_inputs(REFERENCE, [0, 1], truth_table="0110")
            run_observed(REFERENCE, program, stdin=stdin, timeout=5)
            assert signal.getsignal(signal.SIGALRM) is handler
        finally:
            signal.signal(signal.SIGALRM, previous)

    def test_the_timer_is_always_disarmed(self) -> None:
        """A timer left armed is the next run's stray alarm."""
        import signal

        program = esolangs.generate(REFERENCE, "0110")
        stdin = esolangs.encode_inputs(REFERENCE, [0, 1], truth_table="0110")
        for bound in (10, 0.001):
            with contextlib.suppress(esolangs.ExecutionTimeoutError):
                run_observed(REFERENCE, program, stdin=stdin, timeout=bound)
            assert signal.getitimer(signal.ITIMER_REAL) == (0.0, 0.0)

    def test_an_alarm_while_the_program_is_read_is_a_timeout(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Not a ProgramError: the timeout is a TimeoutError, so an OSError."""
        from esolangs.runtime import _source
        from esolangs.runtime._validate import _has_backing_type as checked

        program = esolangs.generate(REFERENCE, "0110")
        stdin = esolangs.encode_inputs(REFERENCE, [0, 1], truth_table="0110")

        def alarm(value: object, kind: type) -> bool:
            if sys._getframe(1).f_code.co_name != "_read_container":
                return checked(value, kind)
            monkeypatch.setattr(_source, "_has_backing_type", checked)
            raise esolangs.ExecutionTimeoutError("execution exceeded the timeout")

        monkeypatch.setattr(_source, "_has_backing_type", alarm)
        with pytest.raises(esolangs.ExecutionTimeoutError):
            run_observed(REFERENCE, program, stdin=stdin, timeout=5)

    @pytest.mark.slow
    def test_many_runs_at_the_floor_neither_die_nor_leak(self) -> None:
        """The stress the floor was chosen against, in process."""
        import signal

        program = esolangs.generate(REFERENCE, "0110")
        stdin = esolangs.encode_inputs(REFERENCE, [0, 1], truth_table="0110")
        previous = signal.signal(signal.SIGALRM, signal.SIG_DFL)
        try:
            for _ in range(400):
                with contextlib.suppress(esolangs.ExecutionTimeoutError):
                    run_observed(REFERENCE, program, stdin=stdin, timeout=0.001)
                assert signal.getitimer(signal.ITIMER_REAL) == (0.0, 0.0)
                assert signal.getsignal(signal.SIGALRM) is signal.SIG_DFL
        finally:
            signal.signal(signal.SIGALRM, previous)


class TestEvaluateCanRunOffTheMainThread:
    """The wall-clock guard was a signal, and there was no way to opt out."""

    @pytest.mark.medium
    def test_an_explicit_none_means_unbounded(self) -> None:
        """As it does in ``run``; here the same word meant "use the default"."""
        import concurrent.futures as cf

        # One of each way to answer: output, no self-halt, termination, a
        # dump, and a row-index reader.
        names = [
            REFERENCE,
            first(self_halts=False, boolean_generator=True),
            first(answer_mode="termination", boolean_generator=True),
            first(answer_mode="dump", boolean_generator=True),
            *one(input_shape="row_index"),
        ]
        with cf.ThreadPoolExecutor(4) as pool:
            got = list(
                pool.map(lambda n: verify_generated(n, diverging_table(n), None), names)
            )
        assert all(got), dict(zip(names, got, strict=True))


class TestDivergenceIsProvenNotWaitedOut:
    """A repeated state settles it exactly, and in milliseconds."""

    @pytest.mark.parametrize(
        "name", languages(answer_mode="termination", boolean_generator=True)[:2]
    )
    def test_the_proven_answer_is_the_table(self, name: str) -> None:
        """The answers must be the ones the clock used to give, exactly."""
        table = diverging_table(name, "00011011")
        assert evaluate_generated(name, table) == table


def test_nested_signal_guard_keeps_the_outer_deadline() -> None:
    import time

    from esolangs.runtime.io import ScriptedIO

    def inner(*_args):
        time.sleep(0.1)

    def outer(*_args):
        _run(inner, "", ScriptedIO(""), 1)

    with pytest.raises(esolangs.ExecutionTimeoutError, match=r"0\.02-second"):
        _run(outer, "", ScriptedIO(""), 0.02)


def test_signal_guard_deducts_elapsed_time_from_pending_alarm(monkeypatch) -> None:
    import signal
    import time

    from esolangs.runtime.io import ScriptedIO

    clock = [0.0]
    monkeypatch.setattr(time, "monotonic", lambda: clock[0])
    previous = signal.signal(signal.SIGALRM, lambda *_args: None)
    saved = signal.setitimer(signal.ITIMER_REAL, 10)
    try:

        def work(*_args):
            clock[0] = 1

        _run(work, "", ScriptedIO(""), 5)
        remaining, _interval = signal.getitimer(signal.ITIMER_REAL)
        assert 8.9 < remaining < 9.1
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)
        signal.setitimer(signal.ITIMER_REAL, *saved)


def test_periodic_caller_alarm_fires_during_guard() -> None:
    import signal
    import time

    from esolangs.runtime.io import ScriptedIO

    calls = []
    previous = signal.signal(signal.SIGALRM, lambda *_args: calls.append(1))
    saved = signal.setitimer(signal.ITIMER_REAL, 0.01, 0.01)
    try:
        _run(lambda *_args: time.sleep(0.06), "", ScriptedIO(""), 1)
        assert len(calls) >= 2
        _remaining, interval = signal.getitimer(signal.ITIMER_REAL)
        assert interval == 0.01
        # Darwin reported zero for 28/30 live native timers; verify a later tick.
        for _ in range(2):
            before = len(calls)
            time.sleep(0.03)
            assert len(calls) > before
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)
        signal.setitimer(signal.ITIMER_REAL, *saved)


def test_ignored_caller_alarm_does_not_cancel_execution() -> None:
    import signal
    import time

    from esolangs.runtime.io import ScriptedIO

    previous = signal.signal(signal.SIGALRM, signal.SIG_IGN)
    saved = signal.setitimer(signal.ITIMER_REAL, 0.01)
    try:
        _run(lambda *_args: time.sleep(0.03), "", ScriptedIO(""), 1)
        assert signal.getitimer(signal.ITIMER_REAL) == (0.0, 0.0)
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)
        signal.setitimer(signal.ITIMER_REAL, *saved)


@pytest.mark.medium
def test_default_caller_alarm_keeps_its_termination_behavior() -> None:
    import signal
    import subprocess
    import sys

    code = """
import signal
import sys
import time
from tests.support.execution import run_guard as _run
from tests.support.execution import run_observed
from esolangs.runtime.io import ScriptedIO
signal.signal(signal.SIGALRM, signal.SIG_DFL)
signal.setitimer(signal.ITIMER_REAL, 0.02)
_run(lambda *_args: time.sleep(0.1), '', ScriptedIO(''), 1)
"""
    child = subprocess.run([sys.executable, "-c", code], timeout=2, check=False)
    assert child.returncode == -signal.SIGALRM


def test_default_alarm_is_forwarded_to_the_restored_disposition(monkeypatch) -> None:
    import signal
    import time

    from esolangs.runtime.io import ScriptedIO

    clock = [0.0]
    forwarded = []
    monkeypatch.setattr(time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(signal, "raise_signal", forwarded.append)
    previous = signal.signal(signal.SIGALRM, signal.SIG_DFL)
    saved = signal.setitimer(signal.ITIMER_REAL, 1)
    try:

        def work(*_args):
            clock[0] = 2
            handler = signal.getsignal(signal.SIGALRM)
            assert callable(handler)
            handler(signal.SIGALRM, None)
            assert signal.getsignal(signal.SIGALRM) is signal.SIG_DFL

        _run(work, "", ScriptedIO(""), 3)
        assert forwarded == [signal.SIGALRM]
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)
        signal.setitimer(signal.ITIMER_REAL, *saved)


def test_caller_handler_time_counts_against_execution_deadline(monkeypatch) -> None:
    import signal
    import time

    from esolangs.runtime.io import ScriptedIO

    clock = [0.0]
    monkeypatch.setattr(time, "monotonic", lambda: clock[0])

    def caller(*_args):
        clock[0] = 2

    previous = signal.signal(signal.SIGALRM, caller)
    saved = signal.setitimer(signal.ITIMER_REAL, 0.2)
    try:

        def work(*_args):
            clock[0] = 0.3
            handler = signal.getsignal(signal.SIGALRM)
            assert callable(handler)
            handler(signal.SIGALRM, None)

        with pytest.raises(esolangs.ExecutionTimeoutError, match="1-second"):
            _run(work, "", ScriptedIO(""), 1)
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)
        signal.setitimer(signal.ITIMER_REAL, *saved)
