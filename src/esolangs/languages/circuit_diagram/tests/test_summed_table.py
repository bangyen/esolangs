"""The adder drawing: every adder, each kind of answer, and where it wins."""

from itertools import islice

import pytest

from esolangs.generation.grid import grid_width
from esolangs.generation.projection import SignedSum
from esolangs.languages.circuit_diagram.generator import circuit_diagram
from esolangs.languages.circuit_diagram.generator.folded_table import _names
from esolangs.languages.circuit_diagram.generator.summed import SummedTable, _Adders
from esolangs.languages.circuit_diagram.interpreter import _compile, _Machine
from esolangs.languages.circuit_diagram.tests.execution import execute
from esolangs.runtime.io import ScriptedIO


def _table(summed: SignedSum, kept: list[int], ports: int) -> str:
    return "".join(
        summed.outputs[
            sum(
                weight
                for weight, port in zip(summed.weights, kept, strict=True)
                if row >> (ports - 1 - port) & 1
            )
            - summed.low
        ]
        for row in range(1 << ports)
    )


def _area(code: str) -> int:
    return (code.count("\n") + 1) * grid_width(code)


@pytest.mark.parametrize("size", [2, 3, 4, 5])
def test_every_weight_adds_right(size: int) -> None:
    """Every position, so every carry function, and every sum of positions."""
    for weight in range(1, 1 << size):
        lines: list[str] = []
        name = _Adders(islice(_names(), 0, None), lines).weigh(size, weight)
        code = [*lines, f"-{size}--.", f"     {name}-:", "----."]
        topology = _compile(tuple(code))
        for value in range(1 << size):
            for bit in (0, 1):
                io = ScriptedIO(f"{value:0{size}b}{bit}")
                machine = _Machine(topology, io)
                while not machine.halted:
                    machine.step()
                total = (value + weight * bit) % (1 << size)
                assert io.getvalue() == f"{total:0{size}b}", (weight, value, bit)


@pytest.mark.medium
@pytest.mark.parametrize(
    ("weights", "outputs", "gate"),
    [
        # The top bit, both ways up, over a lone gate and over a lookup.
        ((-4, -2, -1, 4, 2, 1), "00000000" + "1111111", None),
        ((-4, -2, -1, 4, 2, 1), "11111111" + "0000000", None),
        ((-4, -2, -1, 4, 2, 1), "0000000" + "1" + "0000000", "a"),
        ((1, 1, 1, 1, 1, 1), "1000000", "O"),
        ((-2, 3, 1, -2, 3, 1), "0110100110010", None),
    ],
)
def test_each_answer_reads_the_sum(
    weights: tuple[int, ...], outputs: str, gate: str | None
) -> None:
    """Interleaved with ignored ports, first and last among them."""
    low = sum(weight for weight in weights if weight < 0)
    summed = SignedSum(weights, low, outputs)
    for kept, ports in (([0, 1, 2, 3, 4, 5], 6), ([1, 2, 4, 5, 6, 7], 9)):
        drawing = SummedTable(summed, kept, ports)
        code = drawing.render()
        assert drawing.bounds() == (code.count("\n") + 1, grid_width(code))
        table = _table(summed, kept, ports)
        execute(table, code, range(0, 1 << ports, 1 if ports == 6 else 5))
        if gate:
            assert f"{gate}-:" in code


def test_a_wrong_sign_is_caught() -> None:
    """The positive control: a NOT dropped from one negated port."""
    summed = SignedSum((-2, -1, 2, 1), -3, "0000111")
    kept = list(range(4))
    table = _table(summed, kept, 4)
    code = SummedTable(summed, kept, 4).render()
    execute(table, code)
    broken = code.replace("-~", "--", 1)
    assert broken != code
    with pytest.raises(AssertionError):
        execute(table, broken)


@pytest.mark.medium
def test_sums_replace_the_lookup_on_comparisons() -> None:
    """Six bits against six: less was 4,794 cells, equal 4,743, carry 3,876."""
    rows = [divmod(row, 64) for row in range(1 << 12)]
    for holds, cells, chars in (
        (lambda a, b: a < b, 2070, 1255),
        (lambda a, b: a == b, 1650, 990),
        (lambda a, b: a + b > 63, 2070, 1246),
        (lambda a, b: (64 * a + b) % 5 == 0, 1520, 857),
    ):
        table = "".join("01"[holds(a, b)] for a, b in rows)
        code = circuit_diagram(table)
        assert (_area(code), len(code)) == (cells, chars)
        execute(table, code, range(0, 1 << 12, 61))
