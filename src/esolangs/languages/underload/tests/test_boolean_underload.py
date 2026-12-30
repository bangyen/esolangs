"""Executed tests for the Underload Boolean generator."""

from collections.abc import Iterable
from dataclasses import replace
from itertools import product

import pytest

import esolangs
from esolangs import run as execute
from esolangs import serialization
from esolangs._bindings import TEMPLATE_CHAR, runs
from esolangs.languages.underload import interpreter
from esolangs.languages.underload.generator import (
    _CODES,
    _COMMANDS,
    _MARKERS,
    _PREPARE,
    _SHOW,
    _UNPACK,
    SETTERS,
    _frame,
    underload,
    underload_setters,
)
from esolangs.languages.underload.interpreter import run
from esolangs.languages.underload.walk import walked
from esolangs.registry import Catalog
from esolangs.runtime.io import ScriptedIO
from esolangs.vm import make_vm
from tests.support.analysis_support import assert_analysis_complement
from tests.support.generator_support import (
    measure_run,
    run_filled,
)
from tests.support.witness_tables import witnesses

#: What a setter leaves on the stack: the empty string keeps an entry.
_SELECTORS = ("", "~!")


def _check_rows(template: str, table: str, rows: Iterable[int]) -> None:
    n = len(table).bit_length() - 1
    setters = underload_setters(template, n)
    for row in rows:
        assert run_filled(run, template, setters, row, n) == table[row]


@pytest.mark.medium
def test_wrapped_templates_execute_every_three_input_table(
    subtests: pytest.Subtests,
) -> None:
    for width in [1, 3, 7, 8, 13, 40, 80]:
        with subtests.test(width=width):
            for table in witnesses(3):
                template = underload(table, width)
                assert max(map(len, template.split("\n"))) <= max(7, width)
                assert template.replace("\n", "") == underload(table)
                _check_rows(template, table, range(8))


@pytest.mark.medium
def test_wrapped_public_templates_preserve_input_slots() -> None:
    for n in range(1, 13):
        for bit in "01":
            for options in ({}, {"width": 1}, {"balance": True}):
                template = esolangs.generate("Underload", bit * (1 << n), **options)
                size = 5 * n + 13 if n >= 4 else 8 * n + 4
                assert len(template.source.replace("\n", "")) == size
                assert underload_setters(template.source, n) == (SETTERS,) * n
                for row in (0, 1, (1 << n) - 1):
                    bits = list(map(int, f"{row:0{n}b}"))
                    vm = make_vm("Underload", template.fill(bits))
                    steps, state = measure_run(vm)
                    assert vm.output == bit
                    if not options:
                        assert steps == (7 * n + 4 if n >= 4 else 4 * n + 2)
                        if n >= 4:
                            every = row == (1 << n) - 1
                            assert state.bits == (56 if every else 40) * n + (
                                189 if every else 205
                            )
    table = "0110100110010110"
    for width in (1, 7, 13, 40):
        template = esolangs.generate("Underload", table, width=width)
        for row in range(16):
            bits = [int(bit) for bit in f"{row:04b}"]
            io = ScriptedIO("")
            run(template.fill(bits).source, io)
            assert io.getvalue() == table[row]


@pytest.mark.parametrize("n", range(1, 4))
def test_first_eight_tables_through_three_inputs(n: int) -> None:
    """The remaining 248 tables killed no additional mutant."""
    width = 1 << n
    for value in range(min(8, 1 << width)):
        table = f"{value:0{width}b}"
        _check_rows(underload(table), table, range(width))


def test_setters_are_equal_width_and_embedded_once() -> None:
    assert_analysis_complement("Underload", "input_weights")
    assert len(SETTERS[0]) == len(SETTERS[1]) == 1
    for n in range(1, 8):
        head, before, after, _ = _frame(n)
        frames = head + (before + TEMPLATE_CHAR + after) * n
        for table in ("01" * (1 << (n - 1)), "0" * ((1 << n) - 1) + "1"):
            template = underload(table)
            assert underload_setters(template, n) == (SETTERS,) * n
            assert template.count(TEMPLATE_CHAR) == n
            assert template.startswith(frames)


def test_short_selectors_keep_public_provenance_and_uniform_width(monkeypatch) -> None:
    for width in (1, 2, 3, 4, 5, 13, 40, 80):
        table = "0110"
        template = esolangs.generate("Underload", table, width=width)
        template = serialization.from_json(
            "Underload", serialization.to_json("Underload", template)
        )
        setters = underload_setters(template.source, 2)
        assert setters == template.bindings.setters
        assert len(set(setters)) == 1
        assert all(
            not char.isspace() for pair in setters for value in pair for char in value
        )
        assert setters == (("!", "*"),) * 2
        for row, expected in enumerate(table):
            filled = esolangs.Language("Underload").instantiate(
                template, [row // 2, row % 2], truth_table=table
            )
            assert execute("Underload", filled).unwrap().output == expected
            if width < 5:
                assert max(map(len, filled.source.splitlines())) <= max(3, width)
        with pytest.raises(esolangs.TemplateError, match="not the template"):
            esolangs.Language("Underload").instantiate(
                template, [0, 1], truth_table="0001"
            )

        from esolangs.languages.underload.generator import _same_layout

        layout = underload(table, width)
        assert _same_layout(template.source, layout, None)
        assert not _same_layout(template.source + "+", layout, None)

    _check_scoped_portable_bindings(monkeypatch)


def _check_scoped_portable_bindings(monkeypatch) -> None:
    language = esolangs.Language("Underload")
    declaration = language.catalog.languages[language.name]

    def validate(**options):
        if options.get("left") == 2 and options.get("right") == 1:
            raise esolangs.ArgumentError("left=2 requires right=2")

    def scoped_execute(code, io, *, left=1, right=1):
        validate(left=left, right=right)
        return interpreter._execute(code, io)

    monkeypatch.setattr(interpreter, "scoped_execute", scoped_execute, raising=False)
    schema = esolangs.DialectSchema(
        language.name, {"left": (1, 2), "right": (1, 2)}, {"left": 1, "right": 1}
    )
    runtime = replace(
        declaration.runtime,
        dialect=validate,
        dialect_schema=schema,
        completion_entrypoint="scoped_execute",
    )
    catalog = Catalog([replace(declaration, runtime=runtime)])
    scope = catalog.bind(language.name)
    template = scope.generate("01")
    assert isinstance(template, esolangs.TemplateArtifact)
    partial = replace(template, settings=scope.settings(left=2))
    restored = scope.from_json(scope.to_json(partial))
    assert restored.settings.options() == {"left": 2}
    sparse = replace(template, settings=scope.settings(right=2))

    for table in (None, "01"):
        with pytest.raises(esolangs.ArgumentError, match="left=2 requires right=2"):
            scope.instantiate(restored, [1], truth_table=table)
        with pytest.raises(esolangs.ArgumentError, match="exactly 1"):
            scope.instantiate(restored, [1, 0], truth_table=table)

        filled = scope.instantiate(sparse, [1], truth_table=table)
        assert filled.settings.options() == {"right": 2}
        assert scope.run(filled).unwrap().output == "1"
        repaired = scope.instantiate(
            restored, [1], truth_table=table, settings=scope.settings(right=2)
        )
        assert repaired.settings.options() == {"left": 2, "right": 2}
        assert scope.run(repaired).unwrap().output == "1"

    defaults = esolangs.DialectSchema(
        language.name, schema.choices, {"left": 2, "right": 1}
    )
    bad_runtime = replace(runtime, dialect_schema=defaults)
    scope = Catalog([replace(declaration, runtime=bad_runtime)]).bind(language.name)
    no_choices = replace(template, settings=None)
    for table in (None, "01"):
        with pytest.raises(esolangs.ArgumentError, match="left=2 requires right=2"):
            scope.instantiate(no_choices, [1], truth_table=table)
        filled = scope.instantiate(
            no_choices, [1], truth_table=table, settings=scope.settings(right=2)
        )
        assert filled.settings.options() == {"right": 2}
        assert scope.run(filled).unwrap().output == "1"


def test_short_selector_floor_and_actual_narrow_corpus() -> None:
    template = underload("0110", 1)
    assert max(map(len, template.splitlines())) == 3
    assert len(template) == 67
    # One body for both pairs: the promise tree took 40,592.
    assert sum(len(underload(format(value, "08b"), 1)) for value in range(256)) == 24936


def test_layout_provenance_does_not_ignore_output_literal_newlines() -> None:
    template = esolangs.generate("Underload", "0000", width=1)
    source = template.source.replace("(0)", "(0\n)")
    spans = tuple(runs(source, template.bindings.char, template.bindings.setters))
    with pytest.raises(esolangs.TemplateError, match="not the template"):
        esolangs.Language("Underload").instantiate(
            replace(template, source=source, spans=spans),
            [0, 1],
            truth_table="0000",
        )

    api = esolangs.Language("Underload")
    plain = api.generate("01")
    for bit in (0, 1):
        changed = replace(
            plain, source=plain.source.replace(f"({bit})", f"(\n{bit})", 1)
        )
        assert api.run(changed.fill([bit])).unwrap().output == f"\n{bit}"
        with pytest.raises(esolangs.TemplateError, match="not the template"):
            api.instantiate(changed, [bit], truth_table="01")

    wrapped = replace(plain, source=plain.source.removesuffix("S") + "\nS")
    for valid in (wrapped, *(api.generate("01", width=width) for width in (1, 4, 8))):
        for bit in (0, 1):
            filled = api.instantiate(valid, [bit], truth_table="01")
            assert api.run(filled).unwrap().output == str(bit)


@pytest.mark.parametrize("n", [4, 5, 6])
def test_short_selectors_execute_larger_tables(n: int) -> None:
    for table in [format(0x6996 % 2 ** (2**n), f"0{2**n}b"), "0110" * 2 ** (n - 2)]:
        for width in [1, 4]:
            _check_rows(underload(table, width), table, (0, 1, 2**n // 3, 2**n - 1))


def test_each_entry_code_leaves_its_four_answers() -> None:
    """The first answer is on top, so ``k`` drops print answer ``k``."""
    for value in range(16):
        entry = _PREPARE + _CODES[value] + _UNPACK
        printed = "".join(
            str(esolangs.run("Underload", entry + "!" * k + "S").observation.output)
            for k in range(4)
        )
        assert printed == f"{value:04b}", value


@pytest.mark.parametrize("row", [0, 1])
def test_a_marker_tells_its_row_under_any_commands(row: int) -> None:
    """The first command decides the digit, whatever runs after it."""
    place = "()" * 6 + _MARKERS + _SELECTORS[row] + "!^^"
    for pair, command in _COMMANDS.items():
        for length in range(4):
            for rest in product(_COMMANDS.values(), repeat=length):
                source = place + command + "".join(rest) + _SHOW
                printed = esolangs.run("Underload", source).observation.output
                assert str(printed) == pair[row], source


def test_a_state_walk_repeats_its_step() -> None:
    """One step's string is repeated an input; ignored ones split the runs."""
    for rule, sizes in (
        (lambda row: row & row >> 1 > 0, (135, 153)),
        (lambda row: (row & ~(row >> 1)).bit_count() % 3 == 1, (242, 260)),
    ):
        for n, size in zip((8, 12), sizes, strict=True):
            table = "".join(str(int(rule(row))) for row in range(1 << n))
            assert len(underload(table)) == size
        for n, kept in (
            (6, [0, 1, 2, 3, 4, 5]),
            (7, [1, 2, 4, 5]),
            (7, [0, 3, 4, 6]),
        ):
            size = len(kept)
            core = "".join(str(int(rule(row))) for row in range(1 << size))
            body = walked(core, n, kept)
            assert body is not None
            for row in range(1 << n):
                bits = f"{row:0{n}b}"
                slots = "".join("()(~!)" + SETTERS[int(bit)] for bit in bits)
                answer = core[int("".join(bits[i] for i in kept), 2)]
                assert execute("Underload", slots + body).unwrap().output == answer
