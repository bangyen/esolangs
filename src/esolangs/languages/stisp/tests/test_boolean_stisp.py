"""Tests for the Stisp Boolean generator."""

import esolangs
from esolangs.languages.stisp import generator as boolean
from esolangs.languages.stisp.generator import stisp
from esolangs.languages.stisp.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO
from scripts.benchmark import WrittenState
from scripts.docs.evidence import construction_boundaries
from tests.support.execution import run_observed as run
from tests.support.generator_support import (
    assert_saved_rows,
    constant_artifacts,
    three_input_corpus_size,
)

#: Every one- and two-input table; a diagram's folding bugs show here first.
from tests.support.witness_tables import SMALL_TABLES as TABLES


def test_every_row_results_in_its_answer() -> None:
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
            # Row equations take one frame, a walk one more than the inputs.
            assert steps == (1 if program.source.endswith("->s[]") else n + 1)
            before_dump = written.bits
            machine.step()
            written.sample(machine.workspace_snapshot())
            assert written.bits == before_dump + 1
            assert io.getvalue() == table[row]
            assert io.reads == 0
            assert io.input_char() == ord("7")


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


def _check_constants() -> None:
    assert three_input_corpus_size("Stisp") == 19321
    for n, bit, options, template in constant_artifacts("Stisp", range(1, 13)):
        assert template.source.count("$") == n
        if not options:
            # The 1's one row is a variable an input.
            row = sum(len(f" v{i}") for i in range(n)) + 9 - 2 * (n == 1)
            rows = row * (bit == "1")
            assert len(template.source) == (15 if n == 1 else 2 * n + 15) + rows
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


def test_packed_address_wraps_between_input_bits() -> None:
    from esolangs.languages.stisp.tests.resource_witnesses import resource_tables

    lang = esolangs.Language("Stisp")
    (table,) = resource_tables(6)
    template = lang.generate(table, width=3)
    for row, answer in enumerate(table):
        program = lang.instantiate(template, [int(bit) for bit in f"{row:06b}"])
        assert run("Stisp", program, timeout=5).output == answer


def test_the_lookup_and_the_walk_answer_every_row() -> None:
    """Even and odd arities; the last table ignores its first and last inputs."""
    language = esolangs.Language("Stisp")
    inner = "0010110100111010"
    for table in ("0111", "01101001", inner, "".join(bit * 2 for bit in inner) * 2):
        n = len(table).bit_length() - 1
        for layout in (boolean._lookup(table, n), boolean._walk(table, n)):
            assert layout is not None
            for row, answer in enumerate(table):
                program = layout.source
                for bit in f"{row:0{n}b}":
                    program = program.replace("$", bit, 1)
                assert language.run(program).unwrap().output == answer, (table, row)
