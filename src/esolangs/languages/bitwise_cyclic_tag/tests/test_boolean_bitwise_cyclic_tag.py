"""bitwise_cyclic_tag generator tests."""

import random

import pytest

import esolangs
from esolangs import vm
from esolangs._bindings import TEMPLATE_CHAR, fill_runs
from esolangs.generation.projection import essential_inputs, read_at, signed_sum
from esolangs.languages.bitwise_cyclic_tag import generator as boolean
from esolangs.languages.bitwise_cyclic_tag.descriptor import PAIR as BCT_PAIR
from esolangs.languages.bitwise_cyclic_tag.interpreter import _Machine
from esolangs.languages.bitwise_cyclic_tag.interpreter import (
    _Machine as BctMachine,
)
from esolangs.runtime.io import ScriptedIO
from tests.generators.reader_support import _TABLES
from tests.support.evaluation import _evaluate
from tests.support.witness_tables import row_bits as _bits


def _bct_program(table: str, row: int) -> str:
    """Return the instantiated BCT source for one row."""
    n = len(table).bit_length() - 1
    template = boolean.bitwise_cyclic_tag(table)
    return fill_runs(template, TEMPLATE_CHAR, [BCT_PAIR] * n, _bits(row, n))


def _bct_answer(table: str, row: int) -> str:
    """Return ``0`` if the generated program halts, ``1`` if it repeats a state."""
    machine = vm.make_vm("Bitwise Cyclic Tag", _bct_program(table, row))
    return "0" if vm.run_until_halt_or_cycle(machine, limit=10**6) else "1"


def test_bitwise_cyclic_tag_answers_every_row(monkeypatch) -> None:
    """Every program halts on its table's 0s and repeats a state on its 1s."""
    for table in _TABLES:
        n = len(table).bit_length() - 1
        for row in range(2**n):
            assert _bct_answer(table, row) == table[row], (table, row)
    assert _bct_answer("1000", 0) == "1"
    assert _bct_answer("1" + "0" * 15, 0) == "1"
    summed = boolean._summed

    def reversed_weights(n, used, weights, table):
        return summed(n, used, weights[::-1], table)

    with monkeypatch.context() as patch:
        patch.setattr(boolean, "_summed", reversed_weights)
        mutant = esolangs.generate("Bitwise Cyclic Tag", "0010")
        with pytest.raises(AssertionError):
            assert _evaluate("Bitwise Cyclic Tag", mutant, inputs=2) == "0010"


# Slow: each row steps the VM to a halt or a repeated state, 55 s here and
# past the medium band's hard stop on CI (run 53148014097).
@pytest.mark.slow
def test_every_route_answers_sampled_rows_and_a_planted_row_fails() -> None:
    """Every row through n=6 and 64 sampled rows at n=9 and 11 of random, sparse
    and dense tables, each route forced; a flipped row's program is caught."""
    rng = random.Random(1847)
    for n, count in ((4, 3), (6, 2), (9, 1), (11, 1)):
        for density in (0.5, 1 / 64, 0.9):
            for _ in range(count):
                table = "".join("01"[rng.random() < density] for _ in range(1 << n))
                if len(set(table)) == 1:
                    continue
                used = essential_inputs(table, n)
                read = read_at(table, used, n)
                layouts = [boolean._layout(table), boolean._blocks(n, used, read)]
                if (shared := signed_sum(read, len(used), negative=False)) is not None:
                    weights, outputs = shared.weights, shared.outputs
                    layouts.append(boolean._summed(n, used, weights, outputs))
                    layouts.append(boolean._wrapped(n, used, weights, outputs))
                rows = range(1 << n) if n < 9 else rng.sample(range(1 << n), 64)
                for layout in filter(None, layouts):
                    for row in rows:
                        bits = _bits(row, n)
                        code = fill_runs(
                            layout.source, TEMPLATE_CHAR, [BCT_PAIR] * n, bits
                        )
                        machine = vm.make_vm("Bitwise Cyclic Tag", code)
                        halts = vm.run_until_halt_or_cycle(machine, limit=10**6)
                        assert halts == (table[row] == "0"), (table, row)
    table = format(random.Random(3).getrandbits(64), "064b")
    for row in (0, 17, 63):
        flipped = table[:row] + "10"[int(table[row])] + table[row + 1 :]
        program = fill_runs(
            boolean.bitwise_cyclic_tag(flipped),
            TEMPLATE_CHAR,
            [BCT_PAIR] * 6,
            _bits(row, 6),
        )
        machine = vm.make_vm("Bitwise Cyclic Tag", program)
        assert vm.run_until_halt_or_cycle(machine, limit=10**6) != (table[row] == "0")


@pytest.mark.medium
def _rigid(n: int) -> str:
    """Random 0's table: at n = 2, 3, 4, 6, 8 no two inputs interchange.

    A walk that counts ships any table with a class of them.
    """
    if n == 1:
        return "01"
    return format(random.Random(0).getrandbits(1 << n), f"0{1 << n}b")


def test_bitwise_cyclic_tag_spells_the_table_at_a_fixed_rate() -> None:
    """Size is the row sum's below three inputs and the blocks' from six."""
    for n in (1, 2, 3, 4, 5, 6, 8):
        rows = 2**n
        d = 1 << (n - 1) // 2
        # Two characters a row, and no block pads: 8D + 15B besides, the
        # fires' zeros, lane and hop included.
        blocks = 2 * rows + 8 * d + 15 * (rows // d) + 2 * n + 8
        table = _rigid(n)
        # The hops total one lap of productions.
        summed = 5 * rows + 4 * n + 5
        size = len(boolean.bitwise_cyclic_tag(table))
        if 3 <= n <= 5:
            # Shared weights beat both.
            assert size < min(blocks, summed)
        else:
            assert size == summed if n < 3 else 2 * rows < size <= blocks
        assert len(boolean.bitwise_cyclic_tag("0" * rows)) < size


def test_bitwise_cyclic_tag_decides_in_a_fixed_number_of_steps() -> None:
    """Linear in the table: a halt or a first repeat within two laps."""
    for n in (1, 2, 6):
        table = _rigid(n)
        size = len(boolean.bitwise_cyclic_tag(table))
        for row in range(2**n):
            machine = BctMachine(_bct_program(table, row), ScriptedIO(""))
            seen, steps = set(), 0
            while not machine.halted and machine.snapshot() not in seen:
                seen.add(machine.snapshot())
                machine.step()
                steps += 1
            assert machine.halted == (table[row] == "0"), (n, row)
            assert steps < 2 * size, (n, row, steps)


@pytest.mark.parametrize("n", [1, 3, 8])
@pytest.mark.parametrize("bit", ["0", "1"])
def test_constant_deletes_inputs_or_keeps_its_ones(n, bit) -> None:
    if n == 1 and bit == "0":
        _check_constants()
    table = bit * (1 << n)
    template = esolangs.generate("Bitwise Cyclic Tag", table)
    program = "0," if bit == "0" else "110,"
    assert template.source == program + "$" * n + bit
    for options in ({}, {"width": 1}, {"balance": True}):
        program = esolangs.generate("Bitwise Cyclic Tag", table, **options)
        assert _evaluate("Bitwise Cyclic Tag", program, inputs=n) == table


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
                    halts = vm.run_until_halt_or_cycle(machine, limit=10**4)
                    assert halts == (bit == "0")
                    assert not io.getvalue()
                    assert io.reads == 0
                    assert io.input_char() == ord("7")
