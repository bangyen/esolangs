"""What a character outside a language's commands does, per its declaration.

``RuntimeSpec.foreign`` (runtime/_definition.py) says what a foreign
character does: ``comment`` (no effect, no step: docs/limitations.md),
``error`` (refused when loaded or reached; in a grid, a cell the run never
enters is nothing), ``cell`` (occupies a position and does nothing there) or
``literal`` (the page makes it data).  The first test plants one in a
generated program, on a row that halts, and checks the declaration; the
second checks that no generated program carries a character the page does
not make a command, so no comment or no-op text can carry meaning (a setter
that was a comment letter, d8c1abb8b).  Each planted run is held to ten times
the base run's steps.
"""

import itertools
import random
from collections.abc import Iterator

import pytest

import esolangs
from esolangs.exceptions import EsolangError, ExecutionCapError
from esolangs.registry import LANGUAGES
from tests.support.generator_support import probe_table
from tests.support.reference import REFERENCE

#: The planted character: in no declared command set (asserted below).
FOREIGN = "\u00a7"

TEXT = sorted(
    name
    for name, language in LANGUAGES.items()
    if language.backend is not None
    and language.runtime.source_kind.name == "TEXT"
    and not language.runtime.compressed_source
)
COMMANDS = sorted(n for n in TEXT if LANGUAGES[n].runtime.commands)

#: A base run's bound; each planted run is held to ten times the base's steps.
_BASE = esolangs.ExecutionLimits(max_steps=2_000_000)
_SCOUT = esolangs.ExecutionLimits(max_steps=20_000)


def _rows(name: str) -> Iterator[tuple[str, str]]:
    """The probe table's programs, the row alternating 1 and 0 first: a
    termination language halts on only some rows, so the caller takes the
    first that halts."""
    language = esolangs.Language(name)
    table = probe_table(name)
    n = (len(table) - 1).bit_length()
    artifact = esolangs.generate(name, table)
    first = [(i + 1) % 2 for i in range(n)]
    rows = [first] + [
        bits for bits in itertools.product((0, 1), repeat=n) if list(bits) != first
    ]
    for bits in rows:
        if isinstance(artifact, esolangs.TemplateArtifact):
            yield language.instantiate(artifact, list(bits)).source, ""
        else:
            yield artifact.source, language.encode_inputs(list(bits))


def _run(name: str, source: str, stdin: str, limits) -> tuple[object, ...]:
    try:
        result = esolangs.run(name, source, stdin=stdin, limits=limits).unwrap()
    except ExecutionCapError:
        return ("cap",)
    except EsolangError as error:
        return ("error", type(error).__name__)
    return ("ok", result.output, result.steps)


def _sites(source: str) -> list[int]:
    """The end, and the end of each of the first three lines."""
    ends = [i for i, char in enumerate(source) if char == "\n"][:3]
    return [len(source), *ends]


def _spread(source: str) -> list[int]:
    """Nine positions spread over the source, both ends included."""
    return list(range(0, len(source) + 1, max(1, len(source) // 8)))


def _planted(name: str, sites) -> tuple[tuple[object, ...], list[tuple[object, ...]]]:
    # A short pass first: a row that never halts costs its whole bound.
    for limits in (_SCOUT, _BASE):
        for source, stdin in _rows(name):
            base = _run(name, source, stdin, limits)
            if base[0] == "ok":
                break
        if base[0] == "ok":
            break
    assert base[0] == "ok", base
    capped = esolangs.ExecutionLimits(max_steps=10 * max(1, base[2] or 1))
    runs = [
        _run(name, source[:i] + FOREIGN + source[i:], stdin, capped)
        for i in sites(source)
    ]
    return base, runs


def test_the_planted_character_is_no_declared_command() -> None:
    for name, language in LANGUAGES.items():
        assert FOREIGN not in language.runtime.commands, name


#: Medium: measured serially 2027-01-01, every language under 0.6 s but one
#: at 1.5 s (a long generated program run to its halt nine times).
@pytest.mark.medium
@pytest.mark.parametrize("name", TEXT)
def test_a_foreign_character_does_what_the_runtime_declares(name: str) -> None:
    check_declared(name, LANGUAGES[name].runtime.foreign)


def check_declared(name: str, policy: str) -> None:
    """A comment changes neither output nor steps; an error is refused; a cell
    or a literal means something at some position, or it would be a comment."""
    if policy == "error" and LANGUAGES[name].runtime.category == "grid_based":
        # Refused when the pointer enters its cell: a cell the run never
        # reaches is nothing, so each run is refused or exactly the base.
        base, runs = _planted(name, lambda source: [*_sites(source), *_spread(source)])
        assert all(run[0] == "error" or run == base for run in runs), (base, runs)
        assert any(run[0] == "error" for run in runs), (base, runs)
        return
    if policy in ("error", "comment"):
        base, runs = _planted(name, _sites)
        if policy == "error":
            assert all(run[0] == "error" for run in runs), runs
        else:
            assert all(run == base for run in runs), (base, runs)
        return
    base, runs = _planted(name, _spread)
    assert any(run != base for run in runs), (base, runs)


def test_a_wrong_declaration_is_caught() -> None:
    """Positive controls: the reference language (a comment language)
    declared ``error`` or ``cell`` fails, and so does a ``cell`` or
    ``literal`` language declared ``comment`` (not every one: a cell the run
    never reaches passes the line-end sites)."""
    for policy in ("error", "cell"):
        with pytest.raises(AssertionError):
            check_declared(REFERENCE, policy)
    meaningful = [
        n for n in TEXT if LANGUAGES[n].runtime.foreign in ("cell", "literal")
    ]

    def caught(name: str) -> bool:
        try:
            check_declared(name, "comment")
        except AssertionError:
            return True
        return False

    assert sum(map(caught, meaningful)) > len(meaningful) // 2


def _tables() -> list[str]:
    rng = random.Random(20270101)
    return ["01", "0110", "01101001", "".join(rng.choice("01") for _ in range(32))]


def _generated_text(name: str, table: str) -> str:
    artifact = esolangs.generate(name, table)
    text = artifact.source
    if isinstance(artifact, esolangs.TemplateArtifact):
        bindings = artifact.bindings
        text = text.replace(bindings.char, "") + "".join(
            itertools.chain.from_iterable(bindings.setters)
        )
    return text


def check_only_commands(name: str, text: str) -> None:
    allowed = set(LANGUAGES[name].runtime.commands) | set(" \t\n")
    assert set(text) <= allowed, sorted(set(text) - allowed)


@pytest.mark.parametrize("name", COMMANDS)
def test_generated_programs_hold_only_commands(name: str) -> None:
    """No comment or no-op text in a generated program, setters included."""
    for table in _tables():
        check_only_commands(name, _generated_text(name, table))


def test_a_comment_in_a_generated_program_is_caught() -> None:
    """Positive control: a generated program with one comment letter added,
    as the pre-d8c1abb8b setter pair ``x``/``*`` added one, fails the check
    above."""
    text = _generated_text(REFERENCE, "0110")
    check_only_commands(REFERENCE, text)
    with pytest.raises(AssertionError):
        check_only_commands(REFERENCE, text + "x")
