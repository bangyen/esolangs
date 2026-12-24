"""Tests for the Stisp Boolean generator."""

from unittest.mock import patch

import pytest

import esolangs
from esolangs.languages.stisp import generator as boolean
from esolangs.languages.stisp.generator import stisp
from esolangs.languages.stisp.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO
from scripts.benchmark import WrittenState
from scripts.docs.evidence import construction_boundaries
from tests.support.analysis_support import assert_analysis_complement
from tests.support.execution import run_observed as run
from tests.support.generator_support import (
    assert_halves_in_step,
    assert_saved_rows,
    constant_artifacts,
    three_input_corpus_size,
)

#: Every one- and two-input table; a diagram's folding bugs show here first.
from tests.support.witness_tables import SMALL_TABLES as TABLES


def test_every_row_results_in_its_answer(monkeypatch: pytest.MonkeyPatch) -> None:
    # The state walk is shorter on some tables; this covers the other routes.
    monkeypatch.setattr(boolean, "_walk", lambda *_, **__: None)
    for table in (*TABLES, "00010111", "01101001", "11101000"):
        if table == "00":
            _check_constants()
        n = len(table).bit_length() - 1
        template = esolangs.generate("Stisp", table)
        for row in range(len(table)):
            bits = [(row >> (n - 1 - i)) & 1 for i in range(n)]
            program = esolangs.Language("Stisp").instantiate(template, bits)
            got = run("Stisp", program, timeout=5).output
            assert esolangs.read_answer("Stisp", got) == table[row], (table, row)
            io = ScriptedIO("7")
            machine = _Machine(program.source, io)
            written = WrittenState(machine.workspace_snapshot())
            steps = 0
            while not machine.halted:
                machine.step()
                written.sample(machine.workspace_snapshot())
                steps += 1
                assert io.getvalue() == ""
            # Constants and row equations take one frame, the diagram n,
            # the counted list one more for its last frame.
            frames = n + program.source.endswith("->e[]")
            assert steps == (1 if program.source.endswith("->s[]") else frames)
            before_dump = written.bits
            machine.step()
            written.sample(machine.workspace_snapshot())
            assert written.bits == before_dump + 1
            assert io.getvalue() == table[row]
            assert io.reads == 0
            assert io.input_char() == ord("7")


@pytest.mark.parametrize("n", [2, 3, 8, 10, 15])
def test_workspace_witness_fills_the_selected_layout(
    n: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    from esolangs.languages.stisp.tests.resource_witnesses import workspace_witness

    # The diagram's workspace bound; the state walk is shorter on this witness.
    monkeypatch.setattr(boolean, "_walk", lambda *_, **__: None)

    table = workspace_witness(n)
    lang = esolangs.Language("Stisp")
    template = lang.generate(table)
    assert len(template.source) == (45 if n == 2 else 14 * n + 35)
    for bit in (0, 1):
        bits = [bit] + [1] * (n - 1)
        io = ScriptedIO()
        machine = _Machine(lang.instantiate(template, bits).source, io)
        written = WrittenState(machine.workspace_snapshot())
        while not machine.rendered:
            machine.step()
            written.sample(machine.workspace_snapshot())
        assert io.getvalue() == str(1 - bit)
        assert written.bits == (25 if n == 2 else 32 * n + 1)


def test_the_and_template_is_the_documented_one() -> None:
    assert stisp("0001") == esolangs.generate("Stisp", "0001").source
    assert esolangs.generate("Stisp", "0001").source == (
        "(1 1)->s[]=1;x->s[]=0;($ $)->s[]"
    )

    language = esolangs.Language("Stisp")
    records = construction_boundaries(language.name)
    for witness in records["constant_scalar_to_list_head"]:
        table = witness.table()
        artifact = language.generate(table)
        assert ("($ $)" in artifact.source) == (witness.arity == 2)
        assert_saved_rows(language, artifact, table, range(len(table)))


def test_an_ignored_input_still_selects_one_of_two_identical_children() -> None:
    # Five inputs take the diagram; three of them are ignored.
    # Their weighted sum is shorter, so it is switched off here.
    with patch.object(boolean, "signed_sums", return_value=[]):
        source = esolangs.generate("Stisp", "00110011" * 4).source
    assert source == (
        "(l h)->s[0]=l;(l h)->s[1]=h;4->s[x]=((0 1) (0 1));c->s[x]=c;"
        "(4 4)->s[$]->s[$]->s[$]->s[$]->s[$]"
    )


def _check_constants() -> None:
    # Row equations take every two-input table; witness the diagram at five.
    # No two inputs interchange, so no counted list (parity ships one).
    assert_analysis_complement(
        "Stisp", "decision_layers", "01010111010110001010100010100111"
    )
    assert three_input_corpus_size("Stisp") == 15562
    for n, bit, options, template in constant_artifacts("Stisp", range(1, 13)):
        assert template.source.count("$") == n
        if not options:
            assert len(template.source) == (15 if n == 1 else 2 * n + 15)
        peak = 0
        for row in range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1):
            bits = list(map(int, f"{row:0{n}b}"))
            program = template.fill(bits)
            io = ScriptedIO("7")
            machine = _Machine(program.source, io)
            head = machine.head
            values = [head] if n == 1 else []
            if n > 1:
                while head != ():
                    value, head = head
                    values.append(value)
            assert values == list(map(str, bits))
            written = WrittenState(machine.workspace_snapshot())
            machine.step()
            written.sample(machine.workspace_snapshot())
            assert machine.halted
            assert machine.head == bit
            assert io.getvalue() == ""
            assert written.bits <= 8 * n + 8
            peak = max(peak, written.bits)
            machine.step()
            written.sample(machine.workspace_snapshot())
            assert io.getvalue() == bit
            assert io.reads == io.past_end == 0
            assert io.input_num() == 7
            assert written.bits <= 8 * n + 9
        assert peak == 8 * n + 8


def test_packed_price_fits_the_private_tree_witness() -> None:
    from esolangs.languages.stisp._packed import NestedLookup

    for n in range(21, 1024):
        rows = 1
        while 2 * rows + rows.bit_length() <= n:
            rows *= 2
        total = 1 << n
        blocks = total // rows
        lower = 15 * total // 52 + 2 * blocks - 3
        if rows == 16:
            lower = max(lower, (5 * 65536 - 40000) * blocks // 65536 + 3 * (blocks - 1))
        assert NestedLookup.plan(n).size() <= lower


def test_packed_address_wraps_between_input_bits() -> None:
    from esolangs.languages.stisp.tests.resource_witnesses import resource_tables

    lang = esolangs.Language("Stisp")
    table = resource_tables(6)[-1]
    template = lang.generate(table, width=3)
    for row, answer in enumerate(table):
        program = lang.instantiate(template, [int(bit) for bit in f"{row:06b}"])
        assert run("Stisp", program, timeout=5).output == answer


def test_interchangeable_inputs_drop_answers_from_a_list() -> None:
    """Majority of 12 is 146 chars; a class of weight 5 drops five answers."""
    majority = "".join(str(int(2 * r.bit_count() > 12)) for r in range(1 << 12))
    assert len(esolangs.generate("Stisp", majority).source) == 146
    # Inputs 0, 2, 4, 6 and 1, 3, 5, 7 of 9, input 8 ignored: every row.
    answers = "0010110100111010001101011"
    table = "".join(
        answers[(r >> 1 & 0xAA).bit_count() * 5 + (r >> 1 & 0x55).bit_count()]
        for r in range(512)
    )
    artifact = esolangs.generate("Stisp", table)
    assert "(a0 . (a1 . (a2 . (a3 . (a4 . t)))))" in artifact.source
    assert "[y]=x;" in artifact.source
    for r in range(512):
        bits = [r >> (8 - j) & 1 for j in range(9)]
        assert artifact.evaluate(bits).answer == table[r]


def test_two_numbers_are_read_in_step() -> None:
    assert_halves_in_step("Stisp", 182)
