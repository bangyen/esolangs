"""The counter drawing: every count, ignored ports, its price and where it wins."""

import random

import pytest

from esolangs.generation.grid import grid_width
from esolangs.generation.projection import InputProjection, SignedSum, counted_lookup
from esolangs.languages.circuit_diagram.generator import circuit_diagram
from esolangs.languages.circuit_diagram.generator.counted import CountedTable
from esolangs.languages.circuit_diagram.generator.summed import SummedTable
from esolangs.languages.circuit_diagram.tests.execution import execute


def _table(ports: int, kept: list[int], outputs: str) -> str:
    return "".join(
        outputs[sum(row >> (ports - 1 - i) & 1 for i in kept)]
        for row in range(1 << ports)
    )


def _counter(outputs: str, kept: list[int], ports: int) -> SummedTable:
    """One class is a sum of ones."""
    return SummedTable(SignedSum((1,) * len(kept), 0, outputs), kept, ports)


def _area(code: str) -> int:
    return (code.count("\n") + 1) * grid_width(code)


@pytest.mark.parametrize("n", [2, 3, 4, 5])
def test_every_symmetric_table_counts_right(n: int) -> None:
    """One and two count bits, and four with the top bit used or not."""
    kept = list(range(n))
    for value in range(1, (1 << (n + 1)) - 1):
        outputs = f"{value:0{n + 1}b}"
        drawing = _counter(outputs, kept, n)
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
    code = _counter(outputs, kept, ports).render()
    execute(table, code, range(0, 1 << ports, 3))
    # Each port keeps its row, in order, under the definitions.
    assert sum(line.startswith("-") for line in code.rsplit("}", 1)[1].split()) == ports


@pytest.mark.medium
def test_ports_ignored_after_the_last_count_keep_bare_rows() -> None:
    """80a8845be put the answer on the last port's row: ``'k' takes 1 input(s),
    found 0`` on mod-3 of eleven inputs with a twelfth ignored."""
    kept = list(range(11))
    table = _table(13, kept, "100100100100")
    code = circuit_diagram(table)
    assert ">-:" in code
    assert code.endswith(":\n-\n-")
    execute(table, code, range(0, 1 << 13, 61))


def test_a_wrong_carry_is_caught() -> None:
    """The positive control: a carry that fires without the low bit."""
    outputs = "000111"
    table = _table(5, list(range(5)), outputs)
    code = _counter(outputs, list(range(5)), 5).render()
    broken = code.replace(".--a", ".--o", 1)
    assert broken != code
    with pytest.raises(AssertionError):
        execute(table, broken)


@pytest.mark.medium
def test_counter_replaces_the_lookup_from_six_inputs() -> None:
    """Majority at n=12 was 4,794 cells and 3,425 characters."""
    five = circuit_diagram(_table(5, list(range(5)), "000111"))
    assert ">" not in five
    assert _area(five) == 689
    for n, cells, chars in ((6, 405, 244), (7, 420, 254), (12, 1035, 603)):
        outputs = "".join("01"[2 * count > n] for count in range(n + 1))
        table = _table(n, list(range(n)), outputs)
        code = circuit_diagram(table)
        assert (_area(code), len(code)) == (cells, chars)
        execute(table, code, range(0, 1 << n, 1 + (1 << n) // 97))


@pytest.mark.medium
def test_sixteen_inputs_count_in_eight_bits() -> None:
    outputs = "01101001100101101"
    code = _counter(outputs, list(range(16)), 16).render()
    table = _table(16, list(range(16)), outputs)
    execute(table, code, [0, 1, 255, 256, 43690, 65534, 65535, 4660, 61680])
    assert code.count(">-:") == 3


def _classes(owner: list[int], seed: int) -> str:
    """A random function of how many of each class's inputs are set."""
    rng = random.Random(seed)
    n = len(owner)
    answers: dict[tuple[int, ...], str] = {}
    return "".join(
        answers.setdefault(
            tuple(
                sum(row >> (n - 1 - i) & 1 for i in range(n) if owner[i] == c)
                for c in sorted(set(owner))
            ),
            rng.choice("01"),
        )
        for row in range(1 << n)
    )


@pytest.mark.medium
@pytest.mark.parametrize(
    ("owner", "functions"),
    [
        # Two fields: one function steers to each half.
        ([0, 0, 0, 1, 1], 2),
        ([1, 0, 1, 0, 0], 2),
        # Three fields pad to four, two levels deep; the narrow ones leave
        # their field's top bit unread.
        ([0, 0, 0, 1, 1, 2, 2], 5),
        ([2, 0, 1, 0, 2, 1, 0], 5),
    ],
)
def test_each_class_counts_in_its_own_field(owner: list[int], functions: int) -> None:
    n = len(owner)
    drawn = 0
    for seed in range(4):
        table = _classes(owner, seed)
        counted = counted_lookup(InputProjection(n, tuple(range(n)), table).weighted())
        if counted is None or len(set(counted.weights)) != len(set(owner)):
            continue
        drawn += 1
        code = CountedTable(counted.table, counted.weights, range(n), n).render()
        execute(table, code)
        # A steering function joins the wire's halves with no carry.
        joins = code.count(">-:")
        assert joins - sum("a" in line for line in code.split("\n")) == functions
    assert drawn >= 2


@pytest.mark.medium
def test_two_classes_of_six_halve_the_lookup() -> None:
    """Random tables of two counts at n=12 were 4,862 cells and 3,729 characters."""
    table = _classes([0] * 6 + [1] * 6, 112)
    code = circuit_diagram(table)
    assert (_area(code), len(code)) == (1920, 1129)
    execute(table, code, range(0, 4096, 37))


@pytest.mark.medium
def test_three_classes_of_four_leave_the_lookup() -> None:
    """The answer's staircase was 23 columns: 4,876 cells to the lookup's 4,862."""
    table = _classes([0] * 4 + [1] * 4 + [2] * 4, 112)
    code = circuit_diagram(table)
    assert (_area(code), len(code)) == (3553, 2076)
    execute(table, code, range(0, 4096, 61))


def test_the_answer_staircase_stays_narrow() -> None:
    """Straight steps drew eight count bits 29 columns wide."""
    for n, width in ((7, 16), (15, 16), (16, 21)):
        # Parity of the count's bits, so the answer reads them all.
        outputs = "".join("01"[at.bit_count() % 2] for at in range(n + 1))
        code = _counter(outputs, list(range(n)), n).render()
        assert grid_width(code) == width
