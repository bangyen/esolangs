"""Executed tests for the Underload promise-tree generator."""

from collections.abc import Iterable
from dataclasses import replace

import pytest

import esolangs
from esolangs import run as execute
from esolangs import serialization
from esolangs._bindings import TEMPLATE_CHAR, runs
from esolangs.generation.helpers import _validate_truth_table, constant_span_test
from esolangs.languages.underload import interpreter
from esolangs.languages.underload.generator import (
    _BIT_PAIR,
    _CODES,
    _PREPARE,
    _UNPACK,
    LIST_PAIR,
    underload,
    underload_setters,
)
from esolangs.languages.underload.interpreter import run
from esolangs.languages.underload.walk import walked
from esolangs.registry import Catalog
from esolangs.runtime.io import ScriptedIO
from esolangs.vm import make_vm
from tests.generators.sample_tables import five_input_sample
from tests.support.analysis_support import assert_analysis_complement
from tests.support.generator_support import (
    assert_halves_in_step,
    assert_three_parts,
    assert_two_halves,
    measure_run,
    run_filled,
    verify_generated,
)
from tests.support.witness_tables import witnesses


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
                if width >= 5:
                    assert template.replace("\n", "") == underload(table)
                _check_rows(template, table, range(8))


@pytest.mark.medium
def test_wrapped_public_templates_preserve_input_slots() -> None:
    for n in range(1, 13):
        for bit in "01":
            for options in ({}, {"width": 1}, {"balance": True}):
                template = esolangs.generate("Underload", bit * (1 << n), **options)
                pair = _BIT_PAIR if options.get("width") == 1 else LIST_PAIR
                if pair == LIST_PAIR:
                    assert len(template.source.replace("\n", "")) == 5 * n + 4
                assert underload_setters(template.source, n) == (pair,) * n
                for row in (0, 1, (1 << n) - 1):
                    bits = list(map(int, f"{row:0{n}b}"))
                    vm = make_vm("Underload", template.fill(bits))
                    steps, state = measure_run(vm)
                    assert vm.output == bit
                    if not options:
                        assert steps == 2 * n + 2
                        assert state.bits == 16 * n + (5 * n + 4).bit_length()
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


def _tree_source(table: str) -> str:
    """Return the promise tree, the narrow route, unwrapped."""
    return underload(table, 1).replace("\n", "")


def test_setters_are_equal_width_and_embedded_once() -> None:
    # The tree is the narrow route; "0011" takes the drop list at default width.
    assert_analysis_complement("Underload", "SubtreeDiagram", "0" * 31 + "1", width=1)
    assert_analysis_complement("Underload", "input_weights")
    assert len(LIST_PAIR[0]) == len(LIST_PAIR[1]) == 4
    for n in range(1, 8):
        for table in ("01" * (1 << (n - 1)), "0" * ((1 << n) - 1) + "1"):
            template = underload(table)
            width = len(underload_setters(template, n)[0][0])
            assert template.count(TEMPLATE_CHAR) == width * n
            assert template.startswith(TEMPLATE_CHAR * width * n)


@pytest.mark.medium
def test_repeated_subtrees_are_carried_and_no_table_grows() -> None:
    """The reduced, carrying tree cuts both totals and lengthens no table."""
    assert _tree_source("01101001")[33:] == (
        "((((0))~((1))~^^)~(~(^)~(!((1))~((0))~^^)~^^)~(~(!((1))~((0))~^^)~(^)~^^)~^^)^S"
    )
    _check_terminal_drops()
    three = [format(value, "08b") for value in range(256)]
    for tables, before, after in (
        (three, 25318, 21818),
        (five_input_sample(), 66582, 51559),
    ):
        plain = [len(underload_plain(table)) for table in tables]
        shared = [len(_tree_source(table)) for table in tables]
        assert (sum(plain), sum(shared)) == (before, after)
        assert all(s <= p for s, p in zip(shared, plain, strict=True))
    for table in five_input_sample()[::10]:
        _check_rows(_tree_source(table), table, range(32))
    for n in (4, 6):
        for value in (0x6996, 0x1234ABCD5678EF01):
            table = format(value % 2**2**n, f"0{2**n}b")
            assert verify_generated("Underload", table), table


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
        if width < 5:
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
    assert len(template) == 115
    # Constants fill the narrow pair (one pair a mode): 40,572 -> 40,592.
    assert sum(len(underload(format(value, "08b"), 1)) for value in range(256)) == 40592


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
def test_short_selectors_execute_larger_carried_trees(n: int) -> None:
    for table in [format(0x6996 % 2 ** (2**n), f"0{2**n}b"), "0110" * 2 ** (n - 2)]:
        for width in [1, 4]:
            _check_rows(underload(table, width), table, (0, 1, 2**n // 3, 2**n - 1))


def underload_plain(truth_table: str) -> str:
    """Return the unshared promise tree, each leaf printing its own bit."""
    from esolangs._bindings import TEMPLATE_CHAR
    from esolangs.generation.projection import reflected_table
    from esolangs.languages.underload.generator import _PREFIX

    n = _validate_truth_table(truth_table)
    reflected = reflected_table(truth_table, n)
    constant = constant_span_test(reflected)

    def tree(level: int, lo: int, hi: int) -> str:
        if constant(lo, hi):
            return "!" * (n - level) + f"({reflected[lo]})S"
        mid = (lo + hi) // 2
        return f"({tree(level + 1, lo, mid)})~({tree(level + 1, mid, hi)})~^^"

    selectors = ("()(~)" + TEMPLATE_CHAR + "(!)*") * n
    return _PREFIX + selectors + f"({tree(0, 0, len(reflected))})^"


def _check_terminal_drops() -> None:
    from esolangs.languages.underload.generator import _terminal_family
    from esolangs.languages.underload.tests.ablations import ablate

    totals = [0, 0]
    for value in range(256):
        table = f"{value:08b}"
        assert ablate(table, "default") == _tree_source(table)
        totals[0] += len(ablate(table, "terminal_drops"))
        totals[1] += len(_tree_source(table))
    assert totals == [21838, 21818]
    for n in (4, 7, 8):
        for threshold in (1, 2, n - 1, n):
            table = "".join(
                str(int(row.bit_count() >= threshold)) for row in range(1 << n)
            )
            for candidate in (table, table.translate(str.maketrans("01", "10"))):
                assert _terminal_family(candidate, n)
                for width in (None, 1, 4, 7):
                    template = underload(candidate, width)
                    pairs = underload_setters(template, n)
                    assert len(set(pairs)) == 1
                    for row in (0, 1, (1 << n) - 1):
                        assert (
                            run_filled(run, template, pairs, row, n) == candidate[row]
                        )
    table = "0" * 127 + "1"
    mutant = "1" + table[1:]
    assert not _terminal_family(mutant, 7)


def test_each_entry_code_leaves_its_four_answers() -> None:
    """The first answer is on top, so ``k`` drops print answer ``k``."""
    for value in range(16):
        entry = _PREPARE + _CODES[value] + _UNPACK
        printed = "".join(
            str(esolangs.run("Underload", entry + "!" * k + "S").observation.output)
            for k in range(4)
        )
        assert printed == f"{value:04b}", value


def test_parts_are_looked_up_one_after_the_other() -> None:
    """One table of six inputs xor another: 4,128 chars as one lookup."""
    assert_two_halves("Underload", 537)
    # Three tables of four inputs xored: 441 chars as two lookups.
    assert_three_parts("Underload", 294)
    _check_walks()


def _check_walks() -> None:
    """One step's string is repeated an input; ignored ones split the runs."""
    for rule, sizes in (
        (lambda row: row & row >> 1 > 0, (126, 144)),
        (lambda row: (row & ~(row >> 1)).bit_count() % 3 == 1, (233, 251)),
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
                slots = "".join(LIST_PAIR[int(bit)] for bit in bits)
                answer = core[int("".join(bits[i] for i in kept), 2)]
                assert execute("Underload", slots + body).unwrap().output == answer


def test_two_numbers_are_read_in_step() -> None:
    assert_halves_in_step("Underload", 247)
