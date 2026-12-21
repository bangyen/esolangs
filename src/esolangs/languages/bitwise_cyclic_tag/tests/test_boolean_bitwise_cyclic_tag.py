"""bitwise_cyclic_tag generator tests."""

import pytest

import esolangs
from esolangs._bindings import TEMPLATE_CHAR, fill_runs
from esolangs.languages.bitwise_cyclic_tag import generator as boolean
from esolangs.languages.bitwise_cyclic_tag.descriptor import PAIR as BCT_PAIR
from esolangs.languages.bitwise_cyclic_tag.interpreter import _Machine
from esolangs.languages.bitwise_cyclic_tag.interpreter import (
    _Machine as BctMachine,
)
from esolangs.languages.bitwise_cyclic_tag.interpreter import run as run_bct
from esolangs.runtime.io import ScriptedIO
from tests.generators.reader_support import _TABLES
from tests.proofs._locality import worst_commands
from tests.support.evaluation import _evaluate
from tests.support.witness_tables import parity as _parity
from tests.support.witness_tables import row_bits as _bits


def _bct_program(table: str, row: int) -> str:
    """Return the instantiated BCT source for one row."""
    n = len(table).bit_length() - 1
    template = boolean.bitwise_cyclic_tag(table)
    return fill_runs(template, TEMPLATE_CHAR, [BCT_PAIR] * n, _bits(row, n))


def _bct_answer(table: str, row: int) -> str:
    """Return the bit the generated BCT program's last deletion consumed."""
    io = ScriptedIO("")
    run_bct(_bct_program(table, row), io)
    return io.getvalue()


def test_bitwise_cyclic_tag_answers_every_row(monkeypatch) -> None:
    """Every program's last deletion is its table's bit, and a 1 answer must
    not run on into the rows below it (no cascade)."""
    for table in _TABLES:
        n = len(table).bit_length() - 1
        for row in range(2**n):
            assert _bct_answer(table, row) == table[row], (table, row)
    assert _bct_answer("1000", 0) == "1"
    assert _bct_answer("1" + "0" * 15, 0) == "1"
    assert not hasattr(boolean, "_program")
    canonical = boolean.input_weights

    def wrong_weights(table, n):
        lookup = canonical(table, n)
        return type(lookup)(lookup.weights[::-1], lookup.table)

    with monkeypatch.context() as patch:
        patch.setattr(boolean, "input_weights", wrong_weights)
        mutant = esolangs.generate("Bitwise Cyclic Tag", "0011")
        with pytest.raises(AssertionError):
            assert _evaluate("Bitwise Cyclic Tag", mutant, inputs=2) == "0011"


@pytest.mark.medium
def test_bitwise_cyclic_tag_spells_the_table_at_a_fixed_rate() -> None:
    """Size is the blocks' from three inputs, the walk's below.

    A narrow table compiles the shared tag diagram instead from n=14.
    """
    _check_diagram_terms()
    _check_diagram_at_n14()
    for n in (1, 2, 3, 4, 8):
        rows = 2**n
        d, b = 1 << (n + 2) // 3, 1 << n - (n + 2) // 3
        size = 2 * rows + d * d + 6 * d + 4 * b + 2 * n + 6
        if n < 3:
            size = 13 * rows // 2 + 2 * n + 3
        # A zero second-last row leaves the table asymmetric from two inputs.
        table = "1" * (rows - 2) + "01"
        assert len(boolean.bitwise_cyclic_tag(table)) == size
        assert len(boolean.bitwise_cyclic_tag("0" * rows)) < size


def test_bitwise_cyclic_tag_walks_forward_in_a_fixed_number_of_steps() -> None:
    """Linear in the table, wrapping only to eat a 0 answer.

    Below three inputs a run ends on its row; the blocks end a delay after it.
    """
    for n in (1, 2, 3, 6):
        # Flipping row 1 keeps the positional lookup from two inputs.
        table = _parity(n)
        if n > 1:
            table = table[0] + str(1 - int(table[1])) + table[2:]
        rows, counts = 2**n, []
        for row in range(rows):
            machine = BctMachine(_bct_program(table, row), ScriptedIO(""))
            previous, steps = -1, 0
            while not machine.halted:
                # A 0 answer left in the queue is eaten by the first delete
                # after the wrap; a 1 never survives its cell.
                assert machine.head > previous or machine.live == "0", (n, row)
                previous = machine.head
                machine.step()
                steps += 1
            counts.append(steps)
        if n < 3:
            assert max(counts) <= 19 * rows // 4 + n + 2, (n, counts)
            assert counts == sorted(counts), (n, counts)
        else:
            d, b = 1 << (n + 2) // 3, 1 << n - (n + 2) // 3
            assert max(counts) == rows + d * (d + 1) // 2 + 3 * d + 3 * b + n + 3


@pytest.mark.parametrize("n", [1, 3, 8])
@pytest.mark.parametrize("bit", ["0", "1"])
def test_constant_deletes_inputs_and_literal_answer(n, bit) -> None:
    if n == 1 and bit == "0":
        _check_constants()
    table = bit * (1 << n)
    template = esolangs.generate("Bitwise Cyclic Tag", table)
    assert template.source == "0," + "$" * n + bit
    assert len(template.source) == n + 3
    for options in ({}, {"width": 1}, {"balance": True}):
        program = esolangs.generate("Bitwise Cyclic Tag", table, **options)
        assert _evaluate("Bitwise Cyclic Tag", program, inputs=n) == table
    for row in (0, (1 << n) - 1):
        io = ScriptedIO("")
        machine = BctMachine(_bct_program(table, row), io)
        for _ in range(n + 1):
            assert not machine.halted
            machine.step()
        assert machine.halted
        assert (machine.read, machine.answer, machine.program) == (n + 1, bit, "0")
        machine.step()
        assert io.getvalue() == bit


def _check_constants() -> None:
    for n in range(1, 13):
        for bit in "01":
            for options in ({}, {"width": 1}, {"balance": True}):
                template = esolangs.generate(
                    "Bitwise Cyclic Tag", bit * (1 << n), **options
                )
                assert template.source.count("$") == n
                for bits in ([0] * n, [1] * n):
                    program = esolangs.Language("Bitwise Cyclic Tag").instantiate(
                        template, bits
                    )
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


@pytest.mark.parametrize("n", [4, pytest.param(8, marks=pytest.mark.medium)])
def test_worst_sampled_table_meets_the_locality_floor(n: int) -> None:
    """Some table needs it: each command reads at most three bits."""
    t = 1 << n
    assert worst_commands("Bitwise Cyclic Tag", n) >= t / 3


def _check_diagram_at_n14() -> None:
    """Twice the tag productions plus one ``0`` each beats the blocks."""
    from esolangs.generation.tag_diagram import TagDiagram
    from esolangs.languages.bitwise_cyclic_tag.tests import formulas
    from tests.support.generator_support import measure_run
    from tests.support.witness_tables import mod3_narrow

    n = 14
    table = mod3_narrow(n)
    plan = TagDiagram(n, list(range(n)), table, boolean._INPUT)
    template = esolangs.generate("Bitwise Cyclic Tag", table)
    assert template.source == boolean._compiled(plan.productions(), plan.queue()).source
    k = formulas.execution_terms(n, template.source)["K"]
    for row in (0,):
        bits = [row >> (n - 1 - i) & 1 for i in range(n)]
        filled = esolangs.Language("Bitwise Cyclic Tag").instantiate(template, bits)
        steps, _ = measure_run(BctMachine(filled.source, ScriptedIO()))
        io = ScriptedIO()
        run_bct(filled.source, io)
        assert io.getvalue() == table[row]
        assert steps <= k


def _check_diagram_terms() -> None:
    """K and W bound every row; the second table ignores its last input."""
    from esolangs.generation.projection import essential_inputs, read_at
    from esolangs.generation.tag_diagram import TagDiagram
    from esolangs.languages.bitwise_cyclic_tag.tests import formulas
    from tests.support.generator_support import measure_run
    from tests.support.witness_tables import mod3_narrow

    for table in (mod3_narrow(4), "".join(c + c for c in mod3_narrow(3))):
        n = 4
        used = essential_inputs(table, n)
        plan = TagDiagram(n, used, read_at(table, used, n), boolean._INPUT)
        source = boolean._compiled(plan.productions(), plan.queue()).source
        head, _, queue = source.partition(",")
        worst = (0, 0)
        for row in range(1 << n):
            bits = iter(f"{row:0{n}b}")
            program = (
                head + "," + "".join(c if c in "01" else next(bits) for c in queue)
            )
            steps, written = measure_run(BctMachine(program, ScriptedIO()))
            io = ScriptedIO()
            run_bct(program, io)
            assert io.getvalue() == table[row], row
            worst = (max(worst[0], steps), max(worst[1], written.bits))
        assert worst[0] <= formulas.execution_terms(n, source)["K"]
        assert worst[1] <= formulas.workspace_terms(n, source)["W"]
    plain = esolangs.generate("Bitwise Cyclic Tag", "0110").source
    assert formulas.execution_terms(2, plain)["K"] == 0
    assert formulas.workspace_terms(2, plain)["W"] == 0
