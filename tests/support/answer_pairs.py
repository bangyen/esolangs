"""Read the captured answer token of real runs (docs/limitations.md one-pair rule)."""

import contextlib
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

    def record(
        name: str,
        output: str,
        values: tuple[str, str],
        pattern: re.Pattern[str] | None,
        note: str,
    ) -> str:
        seen.append(_answer_token(output, pattern))
        return _read_output_answer(name, output, values, pattern, note)

    monkeypatch.setattr(evaluation, "_read_output_answer", record)
    for n, program in programs:
        # A token it could not read is recorded before the read raises.
        with contextlib.suppress(esolangs.EsolangError):
            evaluation._evaluate(name, program, inputs=n)
    return seen


def pair_problems(name: str, tokens: list[str | None]) -> list[str]:
    """Name how ``tokens`` fail to be exactly the language's one answer pair."""
    values = set(LANGUAGES[name].contract.answer_values)
    found = set(tokens)
    return [] if found == values else [f"{name}: {sorted(found, key=str)}"]
