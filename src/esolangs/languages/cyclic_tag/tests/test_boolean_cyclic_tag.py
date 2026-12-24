"""Cyclic tag constant roots consume the input queue without indexed productions."""

from math import sqrt

import pytest

import esolangs
from esolangs.languages.cyclic_tag.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO
from scripts.docs.evidence import construction_boundaries
from tests.proofs._locality import worst_commands
from tests.support.evaluation import _evaluate
from tests.support.generator_support import (
    assert_saved_rows,
    constant_artifacts,
)


@pytest.mark.medium
@pytest.mark.parametrize("n", [1, 3, 8])
@pytest.mark.parametrize("bit", ["0", "1"])
def test_constant_uses_one_empty_production_and_deletes_each_embedded_input(
    n, bit
) -> None:
    if n == 1 and bit == "0":
        _check_constants()
    if n == 3 and bit == "0":
        _check_diagram_terms()
    if n == 8 and bit == "0":
        _check_diagram_at_n14()
    table = bit * (1 << n)
    template = esolangs.generate("Cyclic tag", table)
    assert template.source == "," + "$" * n + bit
    assert len(template.source) == n + 2
    for options in ({}, {"width": 1}, {"width": 8}, {"width": 40}, {"balance": True}):
        program = esolangs.generate("Cyclic tag", table, **options)
        assert _evaluate("Cyclic tag", program, inputs=n) == table
    for row in range(1 << n):
        bits = [(row >> (n - 1 - i)) & 1 for i in range(n)]
        filled = esolangs.Language("Cyclic tag").instantiate(template, bits)
        io = ScriptedIO("")
        machine = _Machine(filled.source, io)
        assert machine.program == ("",)
        for _ in range(n + 1):
            assert not machine.halted
            machine.step()
        assert machine.halted
        assert machine.read == n + 1
        assert machine.live == ""
        assert machine.answer == bit
        machine.step()
        assert io.getvalue() == bit


def _check_constants() -> None:

    language = esolangs.Language("Cyclic tag")
    for witness in construction_boundaries(language.name)["endpoint_and_marker_cutoff"]:
        table = witness.table()
        artifact = language.generate(table)
        rules = artifact.source.partition(",")[0].split(";")
        # AND counts set inputs: its n + 1 answers take the marker from n=5.
        assert rules[witness.arity] == ("1" if witness.arity == 4 else "10")
        assert_saved_rows(language, artifact, table, range(len(table)))

    for n, bit, _options, template in constant_artifacts("Cyclic tag", range(1, 13)):
        assert template.source.count("$") == n
        for bits in ([0] * n, [1] * n):
            program = esolangs.Language("Cyclic tag").instantiate(template, bits)
            io = ScriptedIO("7")
            machine = _Machine(program.source, io)
            assert machine.live == "".join(map(str, bits)) + bit
            for count in range(n + 1):
                assert machine.read == count
                machine.step()
                assert not io.getvalue()
            assert machine.halted
            assert machine.read == n + 1
            machine.step()
            assert io.getvalue() == bit
            assert io.reads == 0
            assert io.input_char() == ord("7")


@pytest.mark.medium
def test_minority_marker_keeps_answer_after_padding(monkeypatch) -> None:
    """The final one must stop past its queued zero, without wrapping to input0."""
    for n in (2, 3, 5):
        size = 1 << n
        for table in ("0" * (size - 1) + "1", "1" + "0" * (size - 1)):
            for options in ({}, {"width": 1}, {"balance": True}):
                template = esolangs.generate("Cyclic tag", table, **options)
                assert template.source.count("$") == n
                assert _evaluate("Cyclic tag", template, inputs=n) == table
    for table in ("00000101", "10100000"):
        assert (
            _evaluate("Cyclic tag", esolangs.generate("Cyclic tag", table), inputs=3)
            == table
        )
    totals = [
        sum(
            len(esolangs.generate("Cyclic tag", f"{table:0{1 << n}b}").source)
            for table in range(1 << (1 << n))
        )
        for n in (2, 3)
    ]
    assert totals == [197, 5726]
    from esolangs.generation import tag_sums
    from esolangs.languages.cyclic_tag import generator

    assert not hasattr(generator, "_program")
    canonical = tag_sums.input_weights

    def wrong_weights(table, n):
        lookup = canonical(table, n)
        return type(lookup)(lookup.weights[::-1], lookup.table)

    with monkeypatch.context() as patch:
        patch.setattr(tag_sums, "input_weights", wrong_weights)
        # Asymmetric: a projection such as 0011 now counts its one input.
        mutant = esolangs.generate("Cyclic tag", "0010")
        with pytest.raises(AssertionError):
            assert _evaluate("Cyclic tag", mutant, inputs=2) == "0010"


@pytest.mark.medium
@pytest.mark.parametrize("n", [4, 8])
def test_worst_sampled_table_meets_the_locality_floor(n: int) -> None:
    """Some table needs it: its run appends only short early productions."""
    t = 1 << n
    assert worst_commands("Cyclic tag", n) >= sqrt(t) - 1


def _diagram_runs(table: str):
    """Yield (source, steps, written bits) of a forced tag diagram, every row."""
    from esolangs.generation.projection import essential_inputs, read_at
    from esolangs.generation.tag_diagram import TagDiagram
    from esolangs.generation.template import layout_fragments
    from esolangs.languages.cyclic_tag.generator import _INPUT
    from esolangs.languages.cyclic_tag.interpreter import run
    from tests.support.generator_support import measure_run

    n = len(table).bit_length() - 1
    used = essential_inputs(table, n)
    plan = TagDiagram(n, used, read_at(table, used, n), _INPUT)
    layout = layout_fragments((";".join(plan.productions()) + ",", *plan.queue()))
    head, _, queue = layout.source.partition(",")
    for row in range(1 << n):
        bits = iter(f"{row:0{n}b}")
        program = head + "," + "".join(c if c in "01" else next(bits) for c in queue)
        steps, written = measure_run(_Machine(program, ScriptedIO()))
        io = ScriptedIO()
        run(program, io)
        assert io.getvalue() == table[row], (n, row)
        yield layout.source, steps, written.bits


def _check_diagram_terms() -> None:
    """Every row of a forced diagram answers.

    The second table ignores its last input, read at an empty phase.
    """
    from tests.support.witness_tables import mod3_narrow

    for table in (mod3_narrow(5), "".join(c + c for c in mod3_narrow(4))):
        assert len(list(_diagram_runs(table))) == len(table)


def _check_diagram_at_n14() -> None:
    """Size 3P(m-1) + (2P-1)N' + 2N'' + 3m + 2 + 2N beats the blocks."""
    from esolangs.generation.tag_blocks import tag_blocks
    from esolangs.generation.tag_diagram import TagDiagram
    from esolangs.languages.cyclic_tag import generator
    from esolangs.languages.cyclic_tag.interpreter import run
    from tests.support.witness_tables import narrow_automaton

    # No two of its inputs interchange; mod3_narrow's fall in two classes.
    n = 14
    table = narrow_automaton(n, 4, 1)
    plan = TagDiagram(n, list(range(n)), table, generator._INPUT)
    last = sum(depth == n - 1 for depth, _, _ in plan.halves)
    inner, period = len(plan.halves) - last, plan.period
    assert period == 3 * n + 2 + 2 * (inner + last)
    size = 3 * period * (n - 1) + (2 * period - 1) * inner + 2 * last
    size += 3 * n + 2 + 2 * (inner + last)
    template = esolangs.generate("Cyclic tag", table)
    assert len(template.source) == size
    rules, queue = tag_blocks(n, list(range(n)), table, generator._INPUT)
    assert size < sum(map(len, rules)) + len(rules) + len(queue)
    for row in (0, 1 << (n - 1), (1 << n) - 1):
        bits = [row >> (n - 1 - i) & 1 for i in range(n)]
        filled = esolangs.Language("Cyclic tag").instantiate(template, bits).source
        io = ScriptedIO()
        run(filled, io)
        assert io.getvalue() == table[row]


def test_the_place_in_the_cycle_holds_a_small_machines_state() -> None:
    """Two adjacent ones, an input between them ignored: 5,077 chars in blocks."""
    from esolangs.languages.cyclic_tag.interpreter import run

    def answer(row: int) -> str:
        read = row >> 7 << 6 | row & 63
        return str(int(read & read >> 1 != 0))

    template = esolangs.generate("Cyclic tag", "".join(map(answer, range(1 << 13))))
    assert len(template.source) == 3387
    for row in range(0, 1 << 13, 409):
        bits = [row >> (12 - i) & 1 for i in range(13)]
        io = ScriptedIO()
        run(esolangs.Language("Cyclic tag").instantiate(template, bits).source, io)
        assert io.getvalue() == answer(row)
