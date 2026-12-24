"""The gate tree: its drawing, sharing, checks, and the widths beside lookups."""

import random

import pytest

import esolangs
from esolangs.generation.grid import grid_area, grid_width
from esolangs.generation.wrap import balance_score
from esolangs.languages.circuit_diagram.generator import (
    _essential_table,
    circuit_diagram,
)
from esolangs.languages.circuit_diagram.generator import tree as module
from esolangs.languages.circuit_diagram.generator.tree import gate_tree, gates
from esolangs.languages.circuit_diagram.tests.execution import execute
from tests.support.witness_tables import dense, witnesses


def _tree(table: str) -> str:
    n = len(table).bit_length() - 1
    used, projected = _essential_table(table, n)
    drawn = gate_tree(projected, used, n)
    assert drawn is not None
    return drawn


def _random(n: int, seed: int) -> str:
    return f"{random.Random(seed).getrandbits(1 << n):0{1 << n}b}"


def _margulis_cofactors(log_side):
    """Encode Margulis neighbors as pairs of distinct, essential cofactors."""
    # Hoory--Linial--Wigderson, Construction 8.1:
    # https://www.math.ias.edu/~avi/PUBLICATIONS/MYPAPERS/HLW06/hlw06.pdf
    side = 1 << log_side
    bits = 2 * log_side
    tail = (2 * bits + 1).bit_length()
    width = 1 << tail
    labels = [
        f"{vertex:0{bits}b}" + "0" * (width - bits - 1) + "1"
        for vertex in range(side * side)
    ]
    chunks = []
    for x in range(side):
        for y in range(side):
            neighbors = (
                ((x + 2 * y) % side, y),
                ((x - 2 * y) % side, y),
                ((x + 2 * y + 1) % side, y),
                ((x - 2 * y - 1) % side, y),
                (x, (y + 2 * x) % side),
                (x, (y - 2 * x) % side),
                (x, (y + 2 * x + 1) % side),
                (x, (y - 2 * x - 1) % side),
            )
            chunks.extend(
                labels[x * side + y] + labels[a * side + b] for a, b in neighbors
            )
    return "".join(chunks)


@pytest.mark.medium
def test_every_small_table_runs() -> None:
    for n in (1, 2, 3):
        for table in witnesses(n):
            execute(table, _tree(table))


@pytest.mark.parametrize(
    ("table", "kinds"),
    [
        # A constant arm, or a half's opposite, leaves one gate.
        ("0001", "a"),
        ("0111", "o"),
        ("0110", "x"),
        ("1001", "X"),
        ("10", "~"),
        ("0010", "~a"),
        ("00011011", "~~aoaao"),
        ("01101001", "xx"),
        ("0001111011101110", "~~~axoaao"),
    ],
)
def test_a_choice_takes_no_needless_gate(table: str, kinds: str) -> None:
    n = len(table).bit_length() - 1
    found, _ = gates(table, range(n), n)
    assert sorted(gate.kind for gate in found) == sorted(kinds)


def test_two_inputs_read_straight_across() -> None:
    assert circuit_diagram("0001") == "-.\n  a-:\n-."


def test_a_repeated_subtree_is_drawn_once() -> None:
    """Four copies of a table over five inputs cost no more gates than one."""
    core = _random(5, 1)
    mixed = "".join(core if bit == "1" else "0" * 32 for bit in "1101")
    alone, _ = gates(core, range(5), 5)
    found, _ = gates(mixed, range(7), 7)
    assert len(found) <= len(alone) + 5
    execute(mixed, _tree(mixed), range(0, 128, 5))


@pytest.mark.medium
@pytest.mark.parametrize("n", [4, 5, 6, 7])
def test_random_tables_run(n: int) -> None:
    for table in (dense(n), _random(n, 2), _random(n - 1, 3) * 2):
        execute(table, _tree(table), range(0, 1 << n, 1 + (1 << n) // 24))


@pytest.mark.medium
@pytest.mark.parametrize("log_side", [1, 2])
def test_an_expander_routes_without_joining_wires(log_side: int) -> None:
    table = _margulis_cofactors(log_side)
    execute(table, _tree(table), {i * (len(table) - 1) // 16 for i in range(17)})


def test_a_tree_past_the_ceiling_is_not_drawn() -> None:
    table = _random(6, 1)
    assert gate_tree(table, range(6), 6, ceiling=1000) is None


def test_a_misdrawn_tree_raises() -> None:
    """The positive control: wires joined, crossed over or left out."""
    table = "00011011"
    text = _tree(table)
    planned, root = gates(table, range(3), 3)
    parsed = module._Parser(module._Grid(text.split("\n"))).gates
    # Gates are placed left to right.
    cells = sorted((g.col, g.row) for g in parsed if g.kind != ":")
    at = {(row, col): out for out, (col, row) in enumerate(cells, 3)}
    module._check(text, planned, root, 3, at)
    caught = 0
    lines = text.split("\n")
    for row, line in enumerate(lines):
        for col, char in enumerate(line):
            for other in "-|=. ":
                if other == char or char in "~ao:" or char == " ":
                    continue
                broken = [*lines]
                broken[row] = line[:col] + other + line[col + 1 :]
                try:
                    module._check("\n".join(broken), planned, root, 3, at)
                except (AssertionError, ValueError):
                    caught += 1
                else:
                    execute(table, "\n".join(broken))
    assert caught > 40


@pytest.mark.medium
@pytest.mark.parametrize("n", [2, 3, 5, 8])
def test_a_width_takes_the_least_area_that_fits(n: int) -> None:
    """Else the narrowest drawing; every lookup folds inside 16 columns to n=10."""
    for table in (_random(n, 7), "0" * ((1 << n) - 1) + "1", _random(n - 1, 8) * 2):
        if len({*table}) == 1:
            continue
        default = circuit_diagram(table)
        floor = grid_width(circuit_diagram(table, 1))
        assert floor <= 16
        for width in range(1, grid_width(default) + 2):
            code = circuit_diagram(table, width)
            assert grid_width(code) <= max(width, floor)
            assert grid_area(code) >= grid_area(default)
            execute(table, code, (0, 1, (1 << n) - 1))
        assert circuit_diagram(table, grid_width(default)) == default


@pytest.mark.medium
def test_balance_is_no_worse_than_any_width() -> None:
    for n in (2, 3, 4, 6, 8, 10):
        for seed in range(4):
            table = _random(n, seed)
            if len({*table}) == 1:
                continue
            code = esolangs.generate("Circuit Diagram", table, balance=True).source
            widths = [circuit_diagram(table, width) for width in range(1, 60)]
            assert balance_score(code) <= min(map(balance_score, widths))
            execute(table, code, (0, 1, (1 << n) - 1))
