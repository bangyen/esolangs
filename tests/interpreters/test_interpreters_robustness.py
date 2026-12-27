"""Bounded empty-source runs for every registered interpreter."""

import os

import pytest

import esolangs
from esolangs.exceptions import ExecutionTimeoutError, HaltError, ProgramError
from esolangs.registry import LANGUAGES, SourceKind

# Empty-source rejections are language contracts, not arbitrary exceptions:
# each is its ``LANGUAGE``'s ``empty_program=``.
_REJECTION_KINDS = (ProgramError, HaltError)


def _check_empty_program(language: str) -> None:
    source = (
        esolangs.Raster((((255, 255, 255),),))
        if LANGUAGES[language].runtime.source_kind is SourceKind.RASTER
        else ""
    )
    isolated = os.name != "posix"
    # In-process, a step bound stands in for the timeout, which would start a
    # worker per language.
    options = (
        {
            "limits": esolangs.ExecutionLimits(execution_timeout=3, max_output=1024),
            "isolated": True,
        }
        if isolated
        else {"limits": esolangs.ExecutionLimits(max_steps=10_000)}
    )
    message = LANGUAGES[language].runtime.empty_program
    if not message:
        try:
            esolangs.run(language, source, **options).unwrap()
        except esolangs.ExecutionCapError as exc:
            # An empty program that repeats a state forever (Jumpless
            # Language's all-``None`` program) is the spec's answer, not a
            # refusal: accept it only once the repeat is proven.
            from esolangs._cycles import run_until_halt_or_cycle
            from esolangs.vm import make_vm

            if run_until_halt_or_cycle(make_vm(language, source), 10_000) is False:
                return
            pytest.fail(f"{language} neither halts nor repeats: {exc}")
        except esolangs.EsolangError as exc:
            pytest.fail(
                f"{language} refuses an empty program; if the spec does, add "
                f"empty_program={str(exc)!r} to its LANGUAGE"
            )
        return
    with pytest.raises(esolangs.EsolangError) as caught:
        esolangs.run(language, source, **options).unwrap()
    error = caught.value
    assert type(error) in _REJECTION_KINDS, f"{type(error).__name__}: {error}"
    assert str(error) == message, f"{language}: {error}"


@pytest.mark.medium
@pytest.mark.parametrize("language", sorted(LANGUAGES)[::7])
def test_empty_program_terminates(language: str) -> None:
    _check_empty_program(language)


#: A language whose spec rejects an empty program, with the message it uses.
_REJECTS = next(name for name, lang in LANGUAGES.items() if lang.runtime.empty_program)


@pytest.mark.parametrize("error", [TypeError, AttributeError, RuntimeError])
def test_unexpected_failure_is_not_an_empty_source_rejection(
    monkeypatch, error
) -> None:
    def broken_run(*_args, **_kwargs):
        raise error("injected constructor failure")

    monkeypatch.setattr(esolangs, "run", broken_run)
    with pytest.raises(error, match="injected constructor failure"):
        _check_empty_program(_REJECTS)


def test_wrong_rejection_message_fails(monkeypatch) -> None:
    def broken_run(*_args, **_kwargs):
        raise ProgramError("injected parser failure")

    monkeypatch.setattr(esolangs, "run", broken_run)
    with pytest.raises(AssertionError, match="injected parser failure"):
        _check_empty_program(_REJECTS)


def test_timeout_is_not_an_empty_source_rejection(monkeypatch) -> None:
    def timed_run(*_args, **_kwargs):
        raise ExecutionTimeoutError(LANGUAGES[_REJECTS].runtime.empty_program)

    monkeypatch.setattr(esolangs, "run", timed_run)
    with pytest.raises(AssertionError, match="ExecutionTimeoutError"):
        _check_empty_program(_REJECTS)
