"""Read the captured answer token of real runs (docs/limitations.md one-pair rule)."""

import re

import pytest

import esolangs
from esolangs.registry import LANGUAGES


def answer_tokens(
    monkeypatch: pytest.MonkeyPatch,
    name: str,
    programs: list[tuple[int, esolangs.ProgramSource]],
) -> list[str | None]:
    """Run each ``(n, program)`` on every row; return each read's captured token."""
    import tests.support.evaluation as evaluation
    from esolangs.operations.boolean_io import _answer_token, _read_output_answer

    seen: list[str | None] = []
    unread: list[BaseException] = []

    def record(
        name: str,
        output: str,
        values: tuple[str, str],
        pattern: re.Pattern[str] | None,
        note: str,
    ) -> str:
        seen.append(_answer_token(output, pattern))
        try:
            return _read_output_answer(name, output, values, pattern, note)
        except esolangs.EsolangError as error:
            unread.append(error)
            raise

    monkeypatch.setattr(evaluation, "_read_output_answer", record)
    for n, program in programs:
        # A token it could not read is recorded before the read raises; only
        # that refusal ends a program here.  A run that fails before its
        # output is read would leave its rows out of the census, so it fails.
        try:
            evaluation._evaluate(name, program, inputs=n)
        except esolangs.EsolangError as error:
            if not any(_caused_by(error, refusal) for refusal in unread):
                raise
    return seen


def _caused_by(error: BaseException, refusal: BaseException) -> bool:
    """Whether ``error`` is ``refusal`` or was raised from it."""
    current: BaseException | None = error
    while current is not None:
        if current is refusal:
            return True
        current = current.__cause__ or current.__context__
    return False


def pair_problems(name: str, tokens: list[str | None]) -> list[str]:
    """Name how ``tokens`` fail to be exactly the language's one answer pair."""
    values = set(LANGUAGES[name].contract.answer_values)
    found = set(tokens)
    return [] if found == values else [f"{name}: {sorted(found, key=str)}"]
