"""Cyclic tag constant roots consume the input queue without indexed productions."""

import random
from math import sqrt

import pytest

import esolangs
from esolangs.languages.cyclic_tag import generator
from esolangs.languages.cyclic_tag.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO
from tests.proofs._locality import measure, worst_commands
from tests.support.evaluation import _evaluate
from tests.support.generator_support import constant_artifacts


@pytest.mark.medium
@pytest.mark.parametrize("n", [1, 3, 8])
@pytest.mark.parametrize("bit", ["0", "1"])
def test_constant_uses_one_empty_production_and_deletes_each_embedded_input(
    n, bit
) -> None:
    if n == 1 and bit == "0":
        _check_constants()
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
@pytest.mark.parametrize("n", [4, 8])
def test_worst_sampled_table_meets_the_locality_floor(n: int) -> None:
    """Some table needs it: its run appends only short early productions."""
    t = 1 << n
    assert worst_commands("Cyclic tag", n) >= sqrt(t) - 1


def _by_sum(weights: tuple[int, ...], answer) -> str:
    n = len(weights)
    return "".join(
        "01"[answer(sum(w for i, w in enumerate(weights) if row >> (n - 1 - i) & 1))]
        for row in range(1 << n)
    )


@pytest.mark.medium
def test_every_small_program_answers(monkeypatch) -> None:
    """All tables through three inputs, and a weight on the wrong input."""
    totals = []
    for n in (1, 2, 3):
        sizes = 0
        for value in range(1 << (1 << n)):
            table = f"{value:0{1 << n}b}"
            program = esolangs.generate("Cyclic tag", table)
            sizes += len(program.source)
            assert _evaluate("Cyclic tag", program, inputs=n) == table
        totals.append(sizes)
    assert totals == [24, 197, 5727]
    summed = generator._summed

    def reversed_weights(n, used, weights, low, table):
        return summed(n, used, weights[::-1], low, table)

    with monkeypatch.context() as patch:
        patch.setattr(generator, "_summed", reversed_weights)
        mutant = esolangs.generate("Cyclic tag", "0010")
        with pytest.raises(AssertionError):
            assert _evaluate("Cyclic tag", mutant, inputs=2) == "0010"


@pytest.mark.medium
@pytest.mark.parametrize(
    ("weights", "answer", "size"),
    [
        ((1, 1, 2, 2, 3, 1, 2), lambda s: s > 5, 84),
        ((-4, -2, -1, 4, 2, 1), lambda s: s > 0, 111),
        # The first and last inputs are ignored.
        ((0, 3, -1, 2, -3, 1, 0), lambda s: s % 5 == 0, 52),
    ],
)
def test_weights_share_and_take_signs(weights, answer, size) -> None:
    table = _by_sum(weights, answer)
    program = esolangs.generate("Cyclic tag", table)
    assert len(program.source) == size
    assert _evaluate("Cyclic tag", program, inputs=len(weights)) == table


def test_a_sum_passes_a_production_an_answer() -> None:
    """Linear steps: four alike inputs leave 5T/16 random answers by sum."""
    n = 10
    bits = f"{random.Random(n).getrandbits(5 << n - 4):0{5 << n - 4}b}"
    table = "".join(
        bits[5 * (row >> 4) + (row & 15).bit_count()] for row in range(1 << n)
    )
    program = esolangs.generate("Cyclic tag", table)
    steps, _ = measure("Cyclic tag", table, program=program)
    assert len(bits) <= steps < len(bits) + 20
