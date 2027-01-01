"""Bounded and portable execution paths."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from typing import Any

import pytest

import esolangs
from esolangs.registry._table import LANGUAGES
from tests.support.pick import languages
from tests.support.reference import REFERENCE
from tests.support.samples import SAMPLES

pytestmark = pytest.mark.medium


def test_bounded_run_matches_whole_program_execution() -> None:
    """``max_steps`` drives the machine; without it a language's runner does."""
    compared = endless = 0
    for language, (program, stdin) in SAMPLES.items():
        seed = {"seed": 0} if LANGUAGES[language].runtime.random else {}
        bounded = esolangs.run(
            language,
            program,
            stdin=stdin,
            limits=esolangs.ExecutionLimits(max_steps=10_000),
            **seed,
        )
        if isinstance(bounded.error, esolangs.ExecutionCapError):
            # A cap is real only where the whole run is longer, or has no
            # end to compare with: a language that never halts by itself.
            if not esolangs.describe(language).self_halts:
                endless += 1
                continue
            longer = esolangs.run(
                language,
                program,
                stdin=stdin,
                limits=esolangs.ExecutionLimits(max_steps=10_000_000),
                **seed,
            ).unwrap()
            assert longer.steps is not None, language
            assert longer.steps > 10_000, f"{language} capped a {longer.steps}-step run"
            continue
        whole = esolangs.run(language, program, stdin=stdin, **seed).unwrap()
        assert replace(bounded.unwrap(), steps=None) == whole, language
        compared += 1
    assert compared > 90
    # Only the languages that never halt by themselves may go uncompared.
    assert endless <= sum(not esolangs.describe(n).self_halts for n in SAMPLES)


def test_step_exhaustion_keeps_partial_output() -> None:
    for isolated in (False, True):
        with pytest.raises(esolangs.ExecutionCapError, match="max_steps") as caught:
            esolangs.run(
                REFERENCE,
                "+.[]",
                limits=esolangs.ExecutionLimits(max_steps=10),
                isolated=isolated,
            ).unwrap()
        assert caught.value.partial_output == "\x01"
        assert caught.value.bound == "max_steps"


def test_timeout_works_on_a_worker_thread() -> None:
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(
            esolangs.run,
            REFERENCE,
            "+[]",
            limits=esolangs.ExecutionLimits(
                max_steps=1_000_000, execution_timeout=0.01
            ),
        )
        with pytest.raises(esolangs.ExecutionTimeoutError) as caught:
            future.result(timeout=5).unwrap()
        assert caught.value.bound == "execution_timeout"


def test_time_and_step_bounds_allow_a_halt() -> None:
    for isolated in (False, True):
        assert (
            esolangs.run(
                REFERENCE,
                "+.",
                limits=esolangs.ExecutionLimits(
                    execution_timeout=1,
                    max_steps=2,
                    max_output=1 if isolated else None,
                ),
                isolated=isolated,
            )
            .unwrap()
            .output
            == "\x01"
        )
        assert (
            esolangs.run(
                REFERENCE,
                "",
                limits=esolangs.ExecutionLimits(max_steps=0),
                isolated=isolated,
            )
            .unwrap()
            .output
            == ""
        )
        assert (
            esolangs.run(
                REFERENCE,
                "+.",
                limits=esolangs.ExecutionLimits(max_steps=10**5000),
                isolated=isolated,
            )
            .unwrap()
            .output
            == "\x01"
        )


@pytest.mark.parametrize(
    "options", [{"max_steps": -1}, {"max_steps": True}, {"execution_timeout": 0}]
)
def test_invalid_bounds_are_refused(options: dict[str, Any]) -> None:
    with pytest.raises(esolangs.ArgumentError):
        esolangs.ExecutionLimits(**options)
    with pytest.raises(esolangs.ArgumentError, match="limits"):
        esolangs.run(REFERENCE, "", limits=options).unwrap()  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "language", languages(source_kind="raster", boolean_generator=True)
)
def test_raster_execution_obeys_the_step_bound(language: str) -> None:
    source = esolangs.generate(language, "01")
    stdin = esolangs.encode_inputs(language, [1])
    out = (
        esolangs.run(
            language,
            source,
            stdin=stdin,
            limits=esolangs.ExecutionLimits(max_steps=1000),
        )
        .unwrap()
        .output
    )
    assert esolangs.read_answer(language, out) == "1"
    with pytest.raises(esolangs.ExecutionCapError):
        esolangs.run(
            language, source, stdin=stdin, limits=esolangs.ExecutionLimits(max_steps=0)
        ).unwrap()


def test_interpreter_errors_are_preserved() -> None:
    with pytest.raises(esolangs.InputExhaustedError):
        esolangs.run(
            REFERENCE, ",", limits=esolangs.ExecutionLimits(max_steps=1)
        ).unwrap()


def test_a_program_error_echoing_the_digit_cap_text_stays_a_program_error() -> None:
    """Malformed source reading "Exceeds the limit (" is not a host limit."""
    from esolangs.runtime._interpreter_errors import interpreter_errors

    with pytest.raises(esolangs.ProgramError) as caught, interpreter_errors("deep"):
        raise ValueError("invalid expression: Exceeds the limit (")
    assert not isinstance(caught.value, esolangs.InterpreterLimitError)

    from esolangs.results import ExecutionResult
    from esolangs.runtime.io import ScriptedIO

    def normalize_twice(wrapped, supplied, port, normalized):
        with interpreter_errors("outer loading"):
            try:
                with interpreter_errors(
                    "inner loading", None if supplied is not None else port
                ):
                    try:
                        raise ValueError(
                            "Exceeds the limit (4300 digits) "
                            "for integer string conversion"
                        )
                    except ValueError as digit_error:
                        if wrapped:
                            error = esolangs.ProgramError("wrapped digit cap")
                            if supplied is not None:
                                error.partial_output = port.getvalue()
                                error.observation = supplied
                            raise error from digit_error
                        raise
            except esolangs.InterpreterLimitError as error:
                normalized.append(error)
                raise

    for wrapped, reported in ((False, False), (True, False), (True, True)):
        port = ScriptedIO()
        port.print_str("A")
        supplied = (
            ExecutionResult(port.getvalue(), port.position(), port.reads, port.past_end)
            if reported
            else None
        )
        normalized = []
        with pytest.raises(esolangs.InterpreterLimitError) as limited:
            normalize_twice(wrapped, supplied, port, normalized)
        assert type(limited.value) is esolangs.InterpreterLimitError
        assert limited.value is normalized[0]
        assert limited.value.partial_output == "A"
        assert limited.value.observation == ExecutionResult("A", 0, 0, 0)
        if reported:
            assert limited.value.observation is supplied


def test_worker_budgets_validate_before_acquisition_and_keep_output_limits():
    class Unread:
        def read(self, *_args):
            pytest.fail("invalid budgets must be refused before acquisition")

    for max_steps in (-1, True, 1.5):
        with pytest.raises(esolangs.ArgumentError, match="max_steps"):
            esolangs.run(
                REFERENCE,
                "+.",
                stdin=Unread(),
                isolated=True,
                limits=esolangs.ExecutionLimits(max_steps=max_steps),
            ).unwrap()
    with pytest.raises(esolangs.ExecutionCapError, match="output limit") as caught:
        esolangs.run(
            REFERENCE,
            "+..",
            isolated=True,
            limits=esolangs.ExecutionLimits(
                execution_timeout=5, max_steps=3, max_output=1
            ),
        ).unwrap()
    assert caught.value.partial_output == "\x01"
    with pytest.raises(esolangs.InputExhaustedError) as exhausted:
        esolangs.run(
            REFERENCE,
            "+.,",
            isolated=True,
            limits=esolangs.ExecutionLimits(max_steps=3),
        ).unwrap()
    assert exhausted.value.partial_output == "\x01"
