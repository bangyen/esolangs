"""| generator tests."""

import random

from esolangs._bindings import TEMPLATE_CHAR, fill_runs
from esolangs.generation.grid import grid_area
from esolangs.generation.projection import signed_sum
from esolangs.languages.vertical_bar import generator
from esolangs.languages.vertical_bar.descriptor import PAIR
from esolangs.languages.vertical_bar.interpreter import run
from esolangs.runtime.io import ScriptedIO
from tests.support.witness_tables import parity, row_bits


def _source(table: str, row: int) -> str:
    n = len(table).bit_length() - 1
    return fill_runs(
        generator._layout(table).source, TEMPLATE_CHAR, [PAIR] * n, row_bits(row, n)
    )


def _answer(table: str, row: int) -> str:
    io = ScriptedIO()
    run(_source(table, row), io)
    out = io.getvalue()
    return out[out.index("[") + 1]


def test_every_small_table_is_right_on_every_row() -> None:
    for n in (1, 2, 3):
        for code in range(1 << (1 << n)):
            table = f"{code:0{1 << n}b}"
            for row in range(1 << n):
                assert _answer(table, row) == table[row], (table, row)


def test_larger_tables_on_sampled_rows() -> None:
    rng = random.Random(1847)
    for n in (6, 8):
        table = "".join(rng.choice("01") for _ in range(1 << n))
        for row in (0, 1, (1 << n) - 1, rng.randrange(1 << n)):
            assert _answer(table, row) == table[row]


def test_a_sum_costs_seven_characters_an_output() -> None:
    """Two rows: four characters an output written, and three to sweep it."""
    for n in (4, 7):
        summed = signed_sum(parity(n), n)
        assert summed is not None
        weights = sum(map(abs, summed.weights)), len(summed.outputs)
        assert weights == (n, n + 1)
        # A negative weight's move down also clears the cell over it: 4 more.
        negative = sum(weight < 0 for weight in summed.weights)
        area = 2 * (11 * n + 12 + 3 * (n + 1) + 5 + 4 * negative)
        assert grid_area(generator.vertical_bar(parity(n))) == area


def _tree_source(table: str, row: int) -> str:
    n = len(table).bit_length() - 1
    return fill_runs(
        generator._tree(table).source, TEMPLATE_CHAR, [PAIR] * n, row_bits(row, n)
    )


def test_the_balanced_tree_is_right_on_every_row() -> None:
    rng = random.Random(1222)
    for n in (1, 2, 3, 6):
        for code in range(1 << (1 << n)) if n < 3 else range(12):
            table = (
                f"{code:0{1 << n}b}"
                if n < 3
                else "".join(rng.choice("01") for _ in range(1 << n))
            )
            for row in range(1 << n):
                io = ScriptedIO()
                run(_tree_source(table, row), io)
                out = io.getvalue()
                assert out[out.index("[") + 1] == table[row], (table, row)


def test_few_states_ship_a_grid_walk() -> None:
    table = "".join(str(int(row & row >> 1 > 0)) for row in range(1 << 12))
    assert grid_area(generator.vertical_bar(table)) == 490
    for row in (0, 65, 2080, 4095):
        assert _answer(table, row) == table[row]


def test_banded_pages_pack_the_detours() -> None:
    """Random n=8: four pages, the six other detours and the sweep in bands."""
    table = format(random.Random(1847).getrandbits(256), "0256b")
    banded = generator._banded(table, list(range(8)), 8)
    assert banded is not None
    assert grid_area(banded.source) == 1500
    for row in (0, 1, 85, 170, 254, 255):
        assert _answer(table, row) == table[row]


def test_row_pages_climb_two_stems() -> None:
    """Random n=8: eight pages a row each, 70 wide, in 18 rows; every row answers."""
    table = format(random.Random(1847).getrandbits(256), "0256b")
    drawn = generator._rowpages(table, list(range(8)), 8)
    assert drawn is not None
    assert grid_area(drawn.source) == grid_area(generator.vertical_bar(table)) == 1260
    for row in range(256):
        io = ScriptedIO()
        run(fill_runs(drawn.source, TEMPLATE_CHAR, [PAIR] * 8, row_bits(row, 8)), io)
        out = io.getvalue()
        assert out[out.index("[") + 1] == table[row], row


def _dumps(layout: str, table: str) -> dict[str, set[str]]:
    n = len(table).bit_length() - 1
    seen: dict[str, set[str]] = {}
    for row in range(1 << n):
        io = ScriptedIO()
        run(fill_runs(layout, TEMPLATE_CHAR, [PAIR] * n, row_bits(row, n)), io)
        seen.setdefault(table[row], set()).add(io.getvalue())
    return seen


def test_every_route_clears_the_tape_but_the_answer() -> None:
    """Each route clears the tape but the answer, so a dump's tape is its answer's.

    The counter where the run enters its last loop varies by row: two dumps are
    impossible ([answer_shape] final_dumps), and the counter moves them apart.
    """
    small = [f"{code:08b}" for code in range(0, 256, 17)]
    table = format(random.Random(1847).getrandbits(256), "0256b")
    drawn = [generator._tree(t).source for t in small]
    tables = list(small)
    for t in small:
        if (summed := signed_sum(t, 3)) is None:
            continue
        for clear in (True, False):
            drawn.append(
                generator._drawn(summed.weights, summed.outputs, clear=clear).source
            )
            tables.append(t)
    for route in (generator._banded, generator._rowpages):
        for clear in (True, False):
            layout = route(table, list(range(8)), 8, clear=clear)
            assert layout is not None
            drawn.append(layout.source)
            tables.append(table)
    for layout, t in zip(drawn, tables, strict=True):
        seen = _dumps(layout, t)
        tapes = {a: {d.split("\n")[0] for d in dumps} for a, dumps in seen.items()}
        assert tapes == {answer: {f"Tape: [{answer}]"} for answer in seen}, t


def test_the_answer_is_written_one_cell_behind_the_counter() -> None:
    """The lemma of [answer_shape] final_dumps, on every row at n <= 3.

    The cell behind the printed counter writes the bit under the pointer, so a
    program whose dumps shared one counter and direction would answer a
    constant or one input.
    """
    steps = {"right": (0, 1), "down": (1, 0), "left": (0, -1), "up": (-1, 0)}
    for n in (1, 2, 3):
        for code in range(1 << (1 << n)):
            table = format(code, f"0{1 << n}b")
            for row in range(1 << n):
                source = _source(table, row)
                io = ScriptedIO()
                run(source, io)
                _, counter, direction = io.getvalue().split("\n")
                y, x = map(int, counter.removeprefix("Counter: ").split())
                dy, dx = steps[direction.removeprefix("Direction: ")]
                lines = source.split("\n")
                width = max(map(len, lines))
                behind = lines[(y - dy) % len(lines)].ljust(width)[(x - dx) % width]
                assert behind == table[row], (table, row)
