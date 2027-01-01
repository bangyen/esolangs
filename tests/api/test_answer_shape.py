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
from types import ModuleType
from typing import Any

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
        marks = (
            [pytest.mark.xfail(strict=True, raises=AssertionError, reason=owed)]
            if owed
            else []
        )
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


#: The constancy rule's records (docs/limitations.md "Two final outputs"). A
#: proof that the output must vary with n steps the language down: its
#: ``dumps_extent`` template then states the whole output, blank but for the
#: answer. A proof that it varies within an n (or ``final_dumps``) exempts it.
WITH_N = "dumps_vary_with_n"
EXTENT = "dumps_extent"
WITHIN_N = "dumps_vary_within_n"

#: One row's final output: its n, its program's source length, the answer
#: token ``answer_pattern`` read, and the whole output.
Row = tuple[int, int | None, str | None, str]


def _constant_tables() -> list[tuple[int, str]]:
    """Constants, identity and negation; eight seeded tables at n=2..5, two at 6..8."""
    import random

    rng = random.Random(5)
    seeded = [
        (n, "".join(rng.choice("01") for _ in range(1 << n)))
        for n in (2, 3, 4, 5)
        for _ in range(8)
    ]
    # Constructions that only win at larger n (a packed route from n = 6) get
    # their own tables, seeded apart so the tables above stay as they were.
    large = random.Random(6)
    wide = [
        (n, "".join(large.choice("01") for _ in range(1 << n)))
        for n in (6, 7, 8)
        for _ in range(2)
    ]
    return [(1, table) for table in ("00", "11", "01", "10")] + seeded + wide


def final_rows(
    monkeypatch: pytest.MonkeyPatch,
    name: str,
    tables: list[tuple[int, str]],
    *,
    skew: bool = False,
) -> list[Row]:
    """Every row's final output over ``tables``, each table checked computed.

    Past ``_ALL_ROWS_UP_TO`` inputs a table runs ``_SAMPLED`` seeded rows; the
    rest read as the table says without running (n = 8 ran every row of the
    slowest language in 593 s). ``skew`` puts a newline in front of the first
    row's output, as if that one program had ended apart: the positive
    controls' fault.
    """
    import tests.support.evaluation as evaluation
    from esolangs.operations.boolean_io import _answer_token, _read_output_answer

    rows: list[Row] = []
    inputs, length = 0, None

    def record(
        name: str,
        output: str,
        values: tuple[str, str],
        pattern: re.Pattern[str] | None,
        note: str,
    ) -> str:
        answer = _answer_token(output, pattern)
        rows.append((inputs, length, answer, "\n" * (skew and not rows) + output))
        return _read_output_answer(name, output, values, pattern, note)

    import random

    keep: set[int] | None = None
    table = ""
    answerer = evaluation._row_answerer

    def sampled(*args: Any, **kwargs: Any) -> Any:
        run, rows_seen = answerer(*args, **kwargs), itertools.count()

        def answer(*row_args: Any) -> Any:
            row = next(rows_seen)
            if keep is not None and row not in keep:
                return table[row]
            return run(*row_args)

        return answer

    # Undone on return, so a second call wraps the real answerer, not this one.
    with monkeypatch.context() as patch:
        patch.setattr(evaluation, "_read_output_answer", record)
        patch.setattr(evaluation, "_row_answerer", sampled)
        for n, table in tables:
            keep = None
            if n > _ALL_ROWS_UP_TO:
                keep = set(random.Random(table).sample(range(1 << n), _SAMPLED))
            program = esolangs.generate(name, table)
            source = program.source
            inputs, length = n, len(source) if isinstance(source, str) else None
            computed = evaluation._evaluate(name, program, inputs=n)
            assert computed == table, (name, table)
    return rows


#: Tables up to this n run every row; larger ones run ``_SAMPLED`` rows.
_ALL_ROWS_UP_TO = 5
_SAMPLED = 8


#: The largest power an extent count may take: a cap on typos, not on grids.
_MOST = 1 << 20


def _count(expression: str, n: int, length: int | None) -> int:
    """Evaluate an extent's count: integers, n, length, + - * // % **, max, min.

    A power's exponent is over n and integers alone, and a power past
    ``_MOST`` raises, so a typo cannot build a huge string.
    """
    import ast
    import operator

    binary = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.FloorDiv: operator.floordiv,
        ast.Mod: operator.mod,
    }
    names = {"n": n, "length": length}

    def value(node: ast.expr) -> int:
        if isinstance(node, ast.Constant) and type(node.value) is int:
            return node.value
        if isinstance(node, ast.Name) and names.get(node.id) is not None:
            return names[node.id]  # type: ignore[return-value]
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Pow):
            if any(
                isinstance(name, ast.Name) and name.id == "length"
                for name in ast.walk(node.right)
            ):
                raise ValueError(f"not an extent count: {ast.unparse(node)}")
            base, power = value(node.left), value(node.right)
            if power < 0 or (abs(base) > 1 and power > _MOST.bit_length()):
                raise ValueError(f"extent count too large: {ast.unparse(node)}")
            result: int = base**power
            if abs(result) > _MOST:
                raise ValueError(f"extent count too large: {ast.unparse(node)}")
            return result
        if isinstance(node, ast.BinOp) and type(node.op) in binary:
            return binary[type(node.op)](value(node.left), value(node.right))
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return -value(node.operand)
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id in {"max", "min"}
            and node.args
            and not node.keywords
        ):
            pick = max if node.func.id == "max" else min
            return pick(value(arg) for arg in node.args)
        raise ValueError(f"not an extent count: {ast.unparse(node)}")

    return value(ast.parse(expression.strip(), mode="eval").body)


#: The any-count field's head: ``{*:text}`` repeats ``text`` any number of times.
ANY = "*"


class AnyCountError(ValueError):
    """An extent with an any-count field states a set of outputs, not one."""


def expected_output(template: str, answer: str, n: int, length: int | None) -> str:
    """Expand a ``dumps_extent`` template for one row.

    ``{answer}`` is the answer token; ``{count:text}`` repeats ``text`` count
    times, count an expression in n and length (the program's source length),
    and ``text`` may hold fields itself, so a grid is rows of cells; ``{{`` and
    ``}}`` are literal braces, so a nested field cannot end where its parent
    does.  Everything else is literal.  ``{*:text}`` repeats ``text`` any
    number of times, so it has no one expansion: it raises ``AnyCountError``, and
    ``extent_matches`` reads it.
    """
    text, end = _expand(template, 0, answer, n, length, pattern=False)
    if end != len(template):
        raise ValueError(f"not an extent field: a stray }} at {end}")
    return text


def extent_matches(
    template: str, output: str, answer: str, n: int, length: int | None
) -> bool:
    """Whether ``output`` is one the template states: every part pinned exactly,
    an any-count field zero or more whole repeats of its text."""
    regex, end = _expand(template, 0, answer, n, length, pattern=True)
    if end != len(template):
        raise ValueError(f"not an extent field: a stray }} at {end}")
    return re.fullmatch(regex, output, re.DOTALL) is not None


def _expand(
    template: str,
    at: int,
    answer: str,
    n: int,
    length: int | None,
    *,
    pattern: bool,
) -> tuple[str, int]:
    """Expand from ``at`` to the ``}`` closing this level; return text and its index.

    With ``pattern`` the text is a regular expression matching the outputs.
    """
    literal = re.escape if pattern else str
    out: list[str] = []
    while at < len(template):
        pair = template[at : at + 2]
        if pair in ("{{", "}}"):
            out.append(literal(pair[0]))
            at += 2
        elif template[at] == "}":
            return "".join(out), at
        elif template[at] == "{":
            head = re.match(r"[^{}:]*", template[at + 1 :])
            body = head.group(0) if head else ""
            after = at + 1 + len(body)
            if body == "answer" and template[after : after + 1] == "}":
                out.append(literal(answer))
                at = after + 1
                continue
            if template[after : after + 1] != ":":
                raise ValueError(f"not an extent field: {{{body}")
            inner, close = _expand(
                template, after + 1, answer, n, length, pattern=pattern
            )
            if close >= len(template):
                raise ValueError(f"not an extent field: {{{body}: unclosed")
            if body.strip() == ANY:
                if not pattern:
                    raise AnyCountError(f"{{{body}:...}} has no one expansion")
                out.append(f"(?:{inner})*")
            elif pattern:
                out.append(f"(?:{inner}){{{max(_count(body, n, length), 0)}}}")
            else:
                out.append(inner * max(_count(body, n, length), 0))
            at = close + 1
        else:
            out.append(literal(template[at]))
            at += 1
    return "".join(out), at


def _constancy_problem(rows: list[Row], records: dict[str, str | None]) -> str | None:
    """Why these rows break the constancy rule under these records, or None."""
    per_n: dict[tuple[int, str | None], set[str]] = {}
    every_n: dict[str | None, set[str]] = {}
    for n, _, answer, output in rows:
        per_n.setdefault((n, answer), set()).add(output)
        every_n.setdefault(answer, set()).add(output)
    varies = any(len(outputs) > 1 for outputs in every_n.values())
    with_n, extent, within_n = (records.get(k) for k in (WITH_N, EXTENT, WITHIN_N))
    if within_n:
        if with_n or extent:
            return f"{WITHIN_N} exempts: no {WITH_N} or {EXTENT} beside it"
        if any(len(outputs) > 1 for outputs in per_n.values()):
            return None
        return f"a {WITHIN_N} record, yet each n ends alike"
    if bool(with_n) != bool(extent):
        return f"{WITH_N} and {EXTENT} come together"
    if not with_n:
        return "an answer ends apart across tables" if varies else None
    if not varies:
        return f"a {WITH_N} record, yet every n ends alike"
    for n, length, answer, output in rows:
        if not extent_matches(extent or "", output, answer or "", n, length):
            try:
                expected = repr(expected_output(extent or "", answer or "", n, length))
            except AnyCountError:
                expected = f"one of {extent!r}"
            return f"n={n} length={length}: {output!r}, the extent says {expected}"
    return None


def _constant_params() -> list[object]:
    params = []
    for name in _printing():
        owed = _record(name, OWED + "constant_output")
        marks = (
            [pytest.mark.xfail(strict=True, raises=AssertionError, reason=owed)]
            if owed
            else []
        )
        if _record(name, "final_dumps"):
            marks = [pytest.mark.skip(reason="final_dumps: no program ends in two")]
        params.append(pytest.param(name, marks=marks, id=name))
    return params


# Priced 2026-12-31: 42 tables (8 sampled rows past n = 5), slowest 18 s (Malbolge).
@pytest.mark.slow
@pytest.mark.parametrize("name", _constant_params())
def test_each_answer_has_one_final_output_for_the_language(
    monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    rows = final_rows(monkeypatch, name, _constant_tables())
    records = {key: _record(name, key) for key in (WITH_N, EXTENT, WITHIN_N)}
    assert _constancy_problem(rows, records) is None, rows[:4]


def _control_dumper() -> tuple[str, ModuleType]:
    """A dump language held to every rule, and the interpreter it dumps through."""

    records = (OWED + "constant_output", "final_dumps", WITH_N, EXTENT, WITHIN_N)
    for name in _dumping():
        if not any(_record(name, key) for key in records):
            package = f"esolangs.languages.{LANGUAGES[name].id}.interpreter"
            interpreter = importlib.import_module(package)
            if hasattr(interpreter, "dump_text"):
                return name, interpreter
    raise AssertionError("no dump language to patch")


@pytest.mark.medium
def test_one_differing_dump_breaks_the_constant_output(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Positive control: a dump that differs between programs fails the default,
    and each record is refused where its rule does not fail."""
    name, _ = _control_dumper()
    tables = [(1, "01"), (1, "10"), (2, "0110")]
    clean = final_rows(monkeypatch, name, tables)
    assert _constancy_problem(clean, {}) is None
    step_down = {WITH_N: "why", EXTENT: "{answer}"}
    assert _constancy_problem(clean, step_down), "a stale step-down passes"
    assert _constancy_problem(clean, {WITHIN_N: "why"}), "a stale exemption passes"
    assert _constancy_problem(clean, {WITH_N: "why"}), "a step-down with no extent"
    assert _constancy_problem(clean, {**step_down, WITHIN_N: "why"})
    across = final_rows(monkeypatch, name, tables[:1] + tables[2:], skew=True)
    assert _constancy_problem(across, {}), "a dump apart between two n passes"
    within = final_rows(monkeypatch, name, tables[:2], skew=True)
    assert _constancy_problem(within, {}), "a dump apart within one n passes"
    assert _constancy_problem(within, {WITHIN_N: "why"}) is None


def test_an_any_count_field_matches_only_whole_blank_repeats() -> None:
    """Positive control: ``{*:0 }`` matches any run of blank cells, never a cell
    that is not blank, and pins everything around it exactly."""
    extent = "Tape: {*:0 }[{answer}]"
    for blanks in ("", "0 ", "0 0 0 "):
        assert extent_matches(extent, f"Tape: {blanks}[1]", "1", 3, None), blanks
    for wrong in ("Tape: 0 1 0 [1]", "Tape: 0 0 [0]", "Tape: 0 0[1]", "Tape: 0 [1] "):
        assert not extent_matches(extent, wrong, "1", 3, None), wrong
    assert extent_matches("{n:{*:.}|}", "..||.|", "1", 3, None)
    assert not extent_matches("{n:{*:.}|}", "..|.|", "1", 3, None)
    with pytest.raises(AnyCountError):
        expected_output(extent, "1", 3, None)
    rows: list[Row] = [(n, None, "1", "Tape: " + "0 " * n * 2 + "[1]") for n in (1, 2)]
    assert _constancy_problem(rows, {WITH_N: "why", EXTENT: extent}) is None
    rows.append((3, None, "1", "Tape: 0 1 0 [1]"))
    assert _constancy_problem(rows, {WITH_N: "why", EXTENT: extent})


def test_the_step_down_refuses_a_cell_beyond_its_extent() -> None:
    """Positive control: rows that match their extent pass; a non-blank cell
    besides the answer, a missing cell or a wrong label fails."""
    extent = "Tape: {n + 1:0 }[{answer}]{length // 10 - 1: 0}\nDirection: forward"
    rows: list[Row] = [
        (n, length, answer, expected_output(extent, answer, n, length))
        for n, length in ((1, 20), (2, 10), (3, 30))
        for answer in "01"
    ]
    assert rows[0][3] == "Tape: 0 0 [0] 0\nDirection: forward"
    assert rows[2][3] == "Tape: 0 0 0 [0]\nDirection: forward"
    records = {WITH_N: "why", EXTENT: extent}
    assert _constancy_problem(rows, records) is None
    for wrong in (
        "Tape: 0 1 [0] 0\nDirection: forward",
        "Tape: 0 [0] 0\nDirection: forward",
        "Tape: 0 0 [0] 0\nDirection: reverse",
    ):
        assert _constancy_problem([(1, 20, "0", wrong), *rows[1:]], records), wrong
    assert expected_output("{{{answer}}}{2*n:-}", "1", 2, None) == "{1}----"
    with pytest.raises(ValueError, match="extent count"):
        expected_output("{length:0}", "1", 2, None)
    with pytest.raises(ValueError, match="extent count"):
        expected_output("{__import__('os'):0}", "1", 2, None)
    assert expected_output("{2 ** n:0}|{2 ** (n - 1) * 3:1}", "1", 3, None) == (
        "00000000|111111111111"
    )
    grid = "{n: {2 ** n:0}|\n}."
    assert expected_output(grid, "1", 2, None) == " 0000|\n 0000|\n."
    with pytest.raises(ValueError, match="extent field"):
        expected_output("{n:{n:0}", "1", 2, None)
    with pytest.raises(ValueError, match="too large"):
        expected_output("{2 ** (n + 18):0}", "1", 3, None)
    with pytest.raises(ValueError, match="extent count"):
        expected_output("{2 ** length:0}", "1", 3, 4)
    assert expected_output("{2 ** max(0, n - 4):0}", "1", 3, None) == "0"


def _uneven(
    monkeypatch: pytest.MonkeyPatch,
    name: str,
    tables: list[tuple[int, str]],
    *,
    skew: bool = False,
) -> list[str]:
    """Name each table whose final outputs take more than one width."""
    uneven = []
    for n, table in tables:
        rows = final_rows(monkeypatch, name, [(n, table)], skew=skew)
        widths = {len(output) for *_, output in rows}
        if len(widths) > 1:
            uneven.append(f"n={n} {table}: widths {sorted(widths)}")
    return uneven


def _width_params() -> list[object]:
    return [
        pytest.param(
            name,
            marks=[pytest.mark.skip(reason="final_dumps: the state differs by row")]
            if _record(name, "final_dumps")
            else [],
            id=name,
        )
        for name in _printing()
    ]


@pytest.mark.slow
@pytest.mark.parametrize("name", _width_params())
def test_a_program_s_final_outputs_are_one_width(
    monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    assert not _uneven(monkeypatch, name, _constant_tables())


@pytest.mark.medium
def test_a_padded_final_output_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    """Positive control: one row's output a character longer is two widths."""
    name, _ = _control_dumper()
    tables = [(2, "0110")]
    assert not _uneven(monkeypatch, name, tables)
    assert _uneven(monkeypatch, name, tables, skew=True)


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


# Every dump-mode language, page outputs included: a page-defined
# output line once ended in a newline its page never asks for (2027-01-01).
@pytest.mark.parametrize(
    "name",
    [n for n in _printing() if esolangs.describe(n).answer_mode == "dump"],
)
def test_a_dump_ends_without_a_newline(name: str) -> None:
    outputs = _one_input_outputs(name)
    assert _unended(outputs), outputs


def test_a_dump_ending_in_a_newline_is_refused(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Positive control: a dump with a newline after its last line fails."""
    name, interpreter = _control_dumper()
    assert _unended(_one_input_outputs(name))
    monkeypatch.setattr(
        interpreter, "dump_text", lambda *lines: "".join(f"{x}\n" for x in lines)
    )
    assert not _unended(_one_input_outputs(name))


def _padded(output: str) -> list[str]:
    """The output with one character added before or after it: a blank, a
    bit, or a copy of its own first or last character."""
    extra = {" ", "\n", "0", "1", output[:1], output[-1:]} - {""}
    return sorted({pad + output for pad in extra} | {output + pad for pad in extra})


def _misread(read: Any, outputs: list[str]) -> list[str]:
    """Each padded output that ``read`` still turns into a bit."""
    loose = []
    for output in outputs:
        for padded in _padded(output):
            with contextlib.suppress(esolangs.ProgramError):
                read(padded)
                loose.append(padded)
    return loose


# Every printing language over the constancy test's tables, final_dumps ones too.
@pytest.mark.slow
@pytest.mark.parametrize("name", _printing())
def test_the_answer_is_read_from_the_whole_output(
    monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    """Every final output reads whole, and one character more reads as no answer."""
    rows = final_rows(monkeypatch, name, _constant_tables())
    values = LANGUAGES[name].contract.answer_values
    assert all(answer in values for *_, answer, _ in rows), rows[:4]
    outputs = sorted({output for *_, output in rows})
    loose = _misread(lambda output: esolangs.read_answer(name, output), outputs)
    assert not loose, loose[:4]


def test_a_pattern_that_admits_text_around_the_answer_is_refused() -> None:
    """Positive control: a pattern with slack reads a padded output; a whole
    one reads none, and neither does the bare reading."""
    from esolangs.operations.boolean_io import _answer_token

    def reader(pattern: re.Pattern[str] | None) -> Any:
        def read(output: str) -> str:
            token = _answer_token(output, pattern)
            if token not in ("0", "1"):
                raise esolangs.ProgramError(f"no answer in {output!r}")
            return token

        return read

    dumps = ["Tape: 0 [1]", "Tape: 0 [0]"]
    assert _misread(reader(re.compile(r"Tape: (?:0 )*\[([01])\].*")), dumps)
    assert _misread(reader(re.compile(r"\s*Tape: (?:0 )*\[([01])\]")), dumps)
    assert not _misread(reader(re.compile(r"Tape: (?:0 )*\[([01])\]")), dumps)
    assert not _misread(reader(None), ["0", "1"])
    with pytest.raises(esolangs.ProgramError):
        reader(None)("junk0")
    assert _answer_token("Tape: 0 [1]\n", re.compile(r"Tape: 0 \[([01])\]")) is None
