"""Two final dumps and minimal answers (docs/limitations.md output-shape rules).

A program's final output takes one value per answer over its rows: everything
but the answer ends the same on every row. A language that cannot (a
reversible run is injective on states) records why in ``language.toml``
``[answer_shape] final_dumps``. An answer value wider than one character
records in ``[answer_shape] answer_width`` why no shorter equal-width pair
works. A record is required exactly where the rule fails, so a stale one
fails too; ``owed_final_dumps`` or ``owed_answer_width`` names the job that
owes a fix, a strict xfail.
"""

import contextlib
import itertools
import re
import tomllib
from pathlib import Path

import pytest

import esolangs
from esolangs.registry import LANGUAGES
from tests.support.reference import REFERENCE

PACKAGES = Path(__file__).resolve().parents[2] / "src/esolangs/languages"

#: A rule a language owes: ``[answer_shape] owed_<key>`` names the job that
#: fixes it, and the test is a strict xfail until that job drops the line.
OWED = "owed_"


def _printing() -> list[str]:
    return [
        name
        for name in esolangs.list_languages()
        if esolangs.describe(name).boolean_generator
        and esolangs.describe(name).answer_mode != "termination"
    ]


def _params(key: str) -> list[object]:
    params = []
    for name in _printing():
        owed = _record(name, OWED + key)
        marks = [pytest.mark.xfail(strict=True, reason=owed)] if owed else []
        params.append(pytest.param(name, marks=marks, id=name))
    return params


def _record(name: str, key: str) -> str | None:
    package = LANGUAGES[name].id
    path = PACKAGES / package / "language.toml"
    if not path.exists():
        return None
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    value = data.get("answer_shape", {}).get(key)
    assert value is None or (isinstance(value, str) and value.strip()), name
    return value


def _tables() -> list[tuple[int, str]]:
    """Every table at n <= 3, then the twelve benchmark tables at n = 5."""
    from scripts.plain_audit import benchmark

    every = [
        (n, "".join(bits))
        for n in (1, 2, 3)
        for bits in itertools.product("01", repeat=1 << n)
    ]
    return every + [(5, table) for table in benchmark(5).values()]


def mixed_programs(
    monkeypatch: pytest.MonkeyPatch,
    name: str,
    tables: list[tuple[int, str]] | None = None,
) -> list[str]:
    """Name each program whose one answer ends in more than one final output."""
    import tests.support.evaluation as evaluation
    from esolangs.operations.boolean_io import _answer_token, _read_output_answer

    seen: dict[str | None, set[str]] = {}

    def record(
        name: str,
        output: str,
        values: tuple[str, str],
        pattern: re.Pattern[str] | None,
        note: str,
    ) -> str:
        seen.setdefault(_answer_token(output, pattern), set()).add(output)
        return _read_output_answer(name, output, values, pattern, note)

    monkeypatch.setattr(evaluation, "_read_output_answer", record)
    mixed = []
    for n, table in _tables() if tables is None else tables:
        seen.clear()
        with contextlib.suppress(esolangs.EsolangError):
            evaluation._evaluate(name, esolangs.generate(name, table), inputs=n)
        if any(len(outputs) > 1 for outputs in seen.values()):
            mixed.append(f"n={n} {table}: {sum(map(len, seen.values()))} outputs")
    return mixed


# Priced 2026-12-29: 52 s wall at -n 2, ~100 CPU-s over every printing
# language; Malbolge 18.7 s and LaserFuck 10.7 s break the medium band.
@pytest.mark.slow
@pytest.mark.parametrize("name", _params("final_dumps"))
def test_each_answer_ends_in_one_final_output(
    monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    mixed = mixed_programs(monkeypatch, name)
    proof = _record(name, "final_dumps")
    if proof is None:
        assert not mixed, mixed[:5]
    else:
        assert mixed, f"{name}: a final_dumps record where every answer ends alike"


@pytest.mark.parametrize("name", _params("answer_width"))
def test_an_answer_wider_than_one_character_records_why(name: str) -> None:
    width = max(map(len, LANGUAGES[name].contract.answer_values))
    reason = _record(name, "answer_width")
    assert (width > 1) == (reason is not None), (name, width, reason)


@pytest.mark.medium
def test_the_census_refuses_a_second_output_for_one_answer(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Positive control: a language with a final_dumps record or debt is caught, and
    a program that cleans up is not."""
    two = [(2, table) for table in ("0110", "0001")]
    proved = next(
        n
        for n in _printing()
        if _record(n, "final_dumps") or _record(n, OWED + "final_dumps")
    )
    assert mixed_programs(monkeypatch, proved, two)
    assert mixed_programs(monkeypatch, REFERENCE, two) == []
