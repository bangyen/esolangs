"""Two final dumps and minimal answers (docs/limitations.md output-shape rules).

A program's final output takes one value per answer over its rows: everything
but the answer ends the same on every row. A language that cannot (a
reversible run is injective on states) records why in ``language.toml``
``[answer_shape] final_dumps``. An answer value wider than one character
records in ``[answer_shape] answer_width`` why no shorter equal-width pair
works. Among the pairs of that width the answer is 0/1 where the page can print
it, else the smallest values, false the smaller: any other pair records why in
``[answer_shape] answer_pair`` (for page symbols, which one is true). A record
is required exactly where its rule fails, so a stale one fails too; an
``owed_<key>`` line names the job that owes a fix, a strict xfail. A dump ends
without a newline; a halt output the page defines ends as the page says.
"""

import contextlib
import importlib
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


#: Languages whose final output still differs between programs: the 3.0.0 fix
#: of each drops its name (the rule: docs/limitations.md "Two final outputs").
PENDING = frozenset(
    {
        "2D-Reverse",
        "A Painter Ant",
        "Back",
        "Combientièm",
        "Emblema",
        "Markont",
        "Retrograde",
        "Smallfuck",
        "Vines",
    }
)


def _constant_tables() -> list[tuple[int, str]]:
    """Constants, the identity and its negation, eight seeded tables each at n=2..5."""
    import random

    rng = random.Random(5)
    seeded = [
        (n, "".join(rng.choice("01") for _ in range(1 << n)))
        for n in (2, 3, 4, 5)
        for _ in range(8)
    ]
    return [(1, table) for table in ("00", "11", "01", "10")] + seeded


def final_outputs(
    monkeypatch: pytest.MonkeyPatch, name: str, tables: list[tuple[int, str]]
) -> dict[tuple[int, str | None], set[str]]:
    """Each answer's final outputs at each n, over every row of ``tables``."""
    import tests.support.evaluation as evaluation
    from esolangs.operations.boolean_io import _answer_token, _read_output_answer

    seen: dict[tuple[int, str | None], set[str]] = {}
    inputs = 0

    def record(
        name: str,
        output: str,
        values: tuple[str, str],
        pattern: re.Pattern[str] | None,
        note: str,
    ) -> str:
        key = (inputs, _answer_token(output, pattern))
        seen.setdefault(key, set()).add(output)
        return _read_output_answer(name, output, values, pattern, note)

    monkeypatch.setattr(evaluation, "_read_output_answer", record)
    for n, table in tables:
        inputs = n
        program = esolangs.generate(name, table)
        assert evaluation._evaluate(name, program, inputs=n) == table, (name, table)
    return seen


def _constant_params() -> list[object]:
    params = []
    for name in _printing():
        marks = []
        if name in PENDING:
            marks.append(
                pytest.mark.skip(reason="constant final output pending (3.0.0)")
            )
        elif _record(name, "final_dumps"):
            marks.append(pytest.mark.skip(reason="final_dumps: no program ends in two"))
        params.append(pytest.param(name, marks=marks, id=name))
    return params


# Priced 2026-12-30: the census on these tables ran under a minute a language.
# Outputs may differ between n, never between tables of one n.
@pytest.mark.slow
@pytest.mark.parametrize("name", _constant_params())
def test_each_answer_has_one_final_output_for_the_language(
    monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    seen = final_outputs(monkeypatch, name, _constant_tables())
    varied = {answer: len(outputs) for answer, outputs in seen.items()}
    if _record(name, "constant_dumps") is None:
        assert all(count == 1 for count in varied.values()), varied
    else:
        assert any(count > 1 for count in varied.values()), (
            f"{name}: a constant_dumps record where every answer ends alike"
        )


@pytest.mark.medium
def test_one_differing_dump_breaks_the_constant_output(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Positive control: Minsky Swap ends alike at each n until one dump differs,
    and two n apart are never compared."""
    from esolangs.languages.minsky_swap import interpreter

    tables = [(1, "01"), (1, "10"), (2, "0110")]
    seen = final_outputs(monkeypatch, "Minsky Swap", tables)
    assert sorted(map(len, seen.values())) == [1, 1, 1, 1]
    calls = itertools.count()
    dump_text = interpreter.dump_text
    monkeypatch.setattr(
        interpreter,
        "dump_text",
        lambda *lines: ("" if next(calls) else "\n") + dump_text(*lines),
    )
    seen = final_outputs(monkeypatch, "Minsky Swap", tables)
    assert sorted(map(len, seen.values())) == [1, 1, 1, 2]


#: One-character Roman numerals, read as numbers (INTERCAL's READ OUT).
_ROMAN = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}


def _number(value: str) -> int | None:
    """A numeric answer's value, brackets dropped; None for page symbols."""
    text = value.strip("[]")
    if text.isdigit():
        return int(text)
    return _ROMAN.get(text)


def _pair_problem(pair: tuple[str, str], reason: str | None) -> str | None:
    """Why ``(false, true)`` breaks the tiebreak, or None."""
    false, true = map(_number, pair)
    if false is not None and true is not None and not false < true:
        return f"{pair}: false must be the smaller value"
    if (pair != ("0", "1")) != (reason is not None):
        return f"{pair}: a record exactly where the pair is not 0/1, got {reason!r}"
    return None


@pytest.mark.parametrize("name", _params("answer_pair"))
def test_the_answer_pair_reads_as_the_bit(name: str) -> None:
    """0/1, else the smallest values with false the smaller, else page symbols."""
    pair = tuple(LANGUAGES[name].contract.answer_values)
    assert _pair_problem(pair, _record(name, "answer_pair")) is None, name


def test_the_tiebreak_refuses_an_inverted_or_unexplained_pair() -> None:
    """Positive control: an inverted pair fails with or without a record, and a
    pair other than 0/1 fails without one."""
    assert _pair_problem(("1", "0"), None)
    assert _pair_problem(("[2]", "[1]"), "why")
    assert _pair_problem(("V", "I"), "why")
    assert _pair_problem(("[1]", "[2]"), None)
    assert _pair_problem(("0", "1"), "why")
    assert _pair_problem(("0", "1"), None) is None
    assert _pair_problem((".", "#"), "white is painted") is None


def _printed(name: str) -> tuple[str, str]:
    """Raw output of the one-input programs answering 0 and 1, read at input 0."""
    language = esolangs.Language(name)
    describe = esolangs.describe(name)
    outputs = []
    for table in ("00", "11"):
        artifact = language.generate(table)
        if describe.parameterized:
            artifact = artifact.fill([0])
        stdin = language.encode_inputs([0]) if describe.reads_input else ""
        outputs.append(language.run(artifact, stdin=stdin).unwrap().output)
    return outputs[0], outputs[1]


def _padding(printed: tuple[str, str], pair: tuple[str, str]) -> str | None:
    if printed != pair:
        return f"printed {printed!r}, the answers are {pair!r}"
    return None


# Priced 2026-12-30: 74 printing generators, all bare (census on 93c11dff9).
@pytest.mark.parametrize(
    "name",
    [n for n in _printing() if esolangs.describe(n).answer_mode == "output"],
)
def test_an_answer_prints_with_nothing_around_it(name: str) -> None:
    """An output answer prints bare: no whitespace or separator around it."""
    pair = tuple(LANGUAGES[name].contract.answer_values)
    assert _padding(_printed(name), pair) is None, name


def test_the_padding_check_refuses_a_newline_or_a_space() -> None:
    """Positive control: a trailing newline or a leading space fails."""
    assert _padding(("0\n", "1\n"), ("0", "1"))
    assert _padding((" 0", "1"), ("0", "1"))
    assert _padding(("0", "1"), ("0", "1")) is None


def _dumping() -> list[str]:
    """Languages whose answer is on a labelled dump line; docs/io.md's split."""
    from scripts.docs.io_table import PAGE_OUTPUT, answer_mode

    return [
        name
        for name in _printing()
        if esolangs.describe(name).answer_mode == "dump"
        and answer_mode(esolangs.describe(name)) != PAGE_OUTPUT
    ]


def _one_input_outputs(name: str) -> list[str]:
    """Every row's final output for the four one-input tables."""
    language = esolangs.Language(name)
    outputs = []
    for table, bit in itertools.product(("00", "01", "10", "11"), (0, 1)):
        program = language.generate(table)
        stdin = ""
        if isinstance(program, esolangs.TemplateArtifact):
            program = program.fill([bit])
        else:
            stdin = language.encode_inputs([bit])
        outputs.append(language.run(program, stdin=stdin).unwrap().output)
    return outputs


def _unended(outputs: list[str]) -> bool:
    return all(output and not output.endswith("\n") for output in outputs)


@pytest.mark.parametrize("name", _dumping())
def test_a_dump_ends_without_a_newline(name: str) -> None:
    outputs = _one_input_outputs(name)
    assert _unended(outputs), outputs


def test_a_dump_ending_in_a_newline_is_refused(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Positive control: a dump with a newline after its last line fails."""
    name = _dumping()[0]
    interpreter = importlib.import_module(
        f"esolangs.languages.{LANGUAGES[name].id}.interpreter"
    )
    assert _unended(_one_input_outputs(name))
    monkeypatch.setattr(
        interpreter, "dump_text", lambda *lines: "".join(f"{x}\n" for x in lines)
    )
    assert not _unended(_one_input_outputs(name))
