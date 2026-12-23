"""The counter drawing: every count, ignored ports, its price and where it wins."""

import pytest

from esolangs.generation.grid import grid_width
from esolangs.languages.circuit_diagram.generator import circuit_diagram
from esolangs.languages.circuit_diagram.generator.counted import CountedTable
from esolangs.languages.circuit_diagram.tests.execution import execute


def _table(ports: int, kept: list[int], outputs: str) -> str:
    return "".join(
        outputs[sum(row >> (ports - 1 - i) & 1 for i in kept)]
        for row in range(1 << ports)
    )


def _area(code: str) -> int:
    return (code.count("\n") + 1) * grid_width(code)


@pytest.mark.parametrize("n", [2, 3, 4, 5])
def test_every_symmetric_table_counts_right(n: int) -> None:
    """One and two count bits, and four with the top bit used or not."""
    kept = list(range(n))
    for value in range(1 << (n + 1)):
        outputs = f"{value:0{n + 1}b}"
        drawing = CountedTable(outputs, kept, n)
        code = drawing.render()
        assert drawing.bounds() == (code.count("\n") + 1, grid_width(code))
        execute(_table(n, kept, outputs), code)


@pytest.mark.medium
@pytest.mark.parametrize(
    "kept", [[0, 1, 2, 3, 4, 5, 6, 7, 8], [1, 2, 3, 5, 6, 8], [0, 4, 5, 6, 7, 9]]
)
def test_ignored_ports_pass_the_count_down(kept: list[int]) -> None:
    ports = kept[-1] + 1
    outputs = "0110100110"[: len(kept) + 1]
    table = _table(ports, kept, outputs)
    code = CountedTable(outputs, kept, ports).render()
    execute(table, code, range(0, 1 << ports, 3))
    # Each port keeps its row, in order, under the definitions.
    assert sum(line.startswith("-") for line in code.rsplit("}", 1)[1].split()) == ports


def test_a_wrong_carry_is_caught() -> None:
    """The positive control: a carry that fires without the low bit."""
    outputs = "000111"
    table = _table(5, list(range(5)), outputs)
    code = CountedTable(outputs, range(5), 5).render()
    broken = code.replace(".--a", ".--o", 1)
    assert broken != code
    with pytest.raises(AssertionError):
        execute(table, broken)


@pytest.mark.medium
def test_counter_replaces_the_lookup_from_nine_inputs() -> None:
    """Majority at n=12 was 4,794 cells and 3,425 characters."""
    eight = circuit_diagram(_table(8, list(range(8)), "000001111"))
    assert ">" not in eight
    assert _area(eight) == 1500
    for n, cells, chars in ((9, 1533, 726), (12, 1596, 762)):
        outputs = "".join("01"[2 * count > n] for count in range(n + 1))
        table = _table(n, list(range(n)), outputs)
        code = circuit_diagram(table)
        assert (_area(code), len(code)) == (cells, chars)
        execute(table, code, range(0, 1 << n, 1 + (1 << n) // 97))


@pytest.mark.medium
def test_sixteen_inputs_count_in_eight_bits() -> None:
    outputs = "01101001100101101"
    code = CountedTable(outputs, range(16), 16).render()
    table = _table(16, list(range(16)), outputs)
    execute(table, code, [0, 1, 255, 256, 43690, 65534, 65535, 4660, 61680])
    assert code.count(">-:") == 3
