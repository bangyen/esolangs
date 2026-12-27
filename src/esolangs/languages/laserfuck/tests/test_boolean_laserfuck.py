"""Covers :mod:`esolangs.languages.laserfuck.generator`."""

import importlib
import random
from unittest.mock import patch

import pytest

import esolangs
from esolangs.generation.grid import grid_area, grid_rank
from esolangs.generation.projection import essential_inputs
from esolangs.generation.wrap import balance_score
from esolangs.languages.laserfuck import generator as boolean
from esolangs.languages.laserfuck._accumulate import accumulated
from esolangs.languages.laserfuck.tests.runners import run_laserfuck
from scripts.docs.evidence import construction_boundaries
from tests.support.evaluation import _evaluate
from tests.support.generator_support import (
    assert_saved_rows,
)
from tests.support.witness_tables import row_bits


class TestLaserFuck:
    def test_compact_layout_compares_straight_and_hanging_trees(self) -> None:
        """Explicit widths retain the old straight and hanging layouts."""
        table = "01101001" * 32
        natural = boolean.laserfuck(table, width=10_000)
        hanging = boolean.laserfuck(table, width=1)
        assert len(hanging) < len(natural)

    @pytest.mark.medium
    def test_sparse_tables_race_the_tree(self) -> None:
        """Sparse tables take the tree over the lookups; the row gate never skips it.

        The accumulator lookup, raced after them, wins these tables outright.
        """

        language = esolangs.Language("LaserFuck")
        for witness in construction_boundaries(language.name)["sparse_tree_race"]:
            n, table = witness.arity, witness.table()
            artifact = language.generate(table)
            shipped = boolean._laserfuck_shipped(table, n)
            assert shipped == boolean._laserfuck_pool(table, None)
            assert artifact.source == min(
                shipped, accumulated(table, n) or shipped, key=grid_rank
            )
            assert_saved_rows(language, artifact, table, range(len(table)))
            # The gate's bound: every tree path ends in a 2n+1-cell leaf run.
            tree = boolean._laserfuck_pool(table, None)
            assert grid_area(tree) >= boolean._tree_rows(table, n) * (2 * n + 1)

    @pytest.mark.medium
    def test_weighted_table_executes_every_row(self) -> None:
        """The default route computes dense tables at every initial heading."""
        module = importlib.import_module("esolangs.languages.laserfuck.generator")
        language = esolangs.Language("LaserFuck")
        for witness in construction_boundaries("LaserFuck")["tree_to_weighted_lookup"]:
            n, table = witness.arity, witness.table()
            artifact = language.generate(table)
            snaked = module._laserfuck_lookup(table, essential_inputs(table, n), n)
            assert artifact.source == snaked
            restored = language.from_json(language.to_json(artifact))
            prepared = language.prepare(restored)
            for row in (0, 1, len(table) // 2, len(table) - 1):
                result = prepared.evaluate(row_bits(row, n))
                assert result.answer == table[row]
                assert result.observation.input_reads == n

        for n in (5, 6):
            size = 1 << n
            tables = (
                ("01101001" * (size // 8))[:size],
                "".join(str((i * 73 + i // 3) & 1) for i in range(size)),
            )
            for table in tables:
                program = module._laserfuck_lookup(table, essential_inputs(table, n), n)
                for combo in range(size):
                    bits = [str((combo >> (n - 1 - i)) & 1) for i in range(n)]
                    for heading in range(4):
                        assert run_laserfuck(program, bits, heading) == table[combo]

    @pytest.mark.parametrize("skipped", [(), (0,), (1, 4), (8,), (0, 2, 5)])
    def test_runs_answer_with_inputs_skipped(self, skipped: tuple[int, ...]) -> None:
        """Each stretch of read inputs draws a reader of its own."""
        from esolangs.languages.laserfuck._runs import laserfuck_runs

        n = 8 + len(skipped)
        used = [i for i in range(n) if i not in skipped]
        rng = random.Random(n)
        inner = f"{rng.getrandbits(256):0256b}"
        rows = [f"{row:0{n}b}" for row in range(1 << n)]
        table = "".join(inner[int("".join(row[i] for i in used), 2)] for row in rows)
        program = laserfuck_runs(table, used, n)
        for heading, row in enumerate(rng.sample(range(1 << n), 4)):
            assert run_laserfuck(program, list(rows[row]), heading) == table[row]

    def test_a_dropping_beam_crosses_no_other_row_s_code(self) -> None:
        """A one-branch drops through the rows above its own catcher."""
        for table in ("0110", "01101001", "0110100110010110"):
            rows = boolean.laserfuck(table, 200).split("\n")
            for index, line in enumerate(rows):
                for column, char in enumerate(line):
                    if char != "v" or index < 3:
                        continue  # the funnel and reader steer themselves
                    # find the '\' that catches this drop
                    below = [
                        (k, rows[k])
                        for k in range(index + 1, len(rows))
                        if column < len(rows[k])
                    ]
                    for k, lower in below:
                        cell = lower[column]
                        if cell in "\\/":
                            break  # caught, as intended
                        assert cell == " ", (
                            f"{table}: beam from row {index} column {column} "
                            f"runs {cell!r} on row {k}"
                        )

    def test_a_narrow_width_beats_the_old_floor(self) -> None:
        """Standing blocks on end reaches widths the flat reader cannot."""
        language = esolangs.Language("laserfuck")
        witnesses = construction_boundaries(language.name)[
            "four_column_fallback_cutoff"
        ]
        for witness in witnesses:
            table = witness.table()
            with patch.object(
                boolean,
                "_laserfuck_four_columns",
                wraps=boolean._laserfuck_four_columns,
            ) as route:
                artifact = language.generate(table, width=1)
            assert route.call_count == int(witness.arity == 2)
            assert_saved_rows(language, artifact, table, range(len(table)))

        for table, floor in (("0110", 18), ("01101001", 24)):
            program = boolean.laserfuck(table, floor).split("\n")
            assert max(len(line) for line in program) <= floor


@pytest.mark.medium
@pytest.mark.parametrize("n", [5, 7])
def test_overhead_funnel_larger_tables(n: int) -> None:
    rng = random.Random(20260930 + n)
    for table in (
        "".join(str(row.bit_count() & 1) for row in range(2**n)),
        format(rng.getrandbits(2**n), f"0{2**n}b"),
    ):
        program = boolean.laserfuck(table, 1)
        for row in rng.sample(range(2**n), 12):
            for heading in range(4):
                assert (
                    run_laserfuck(program, list(format(row, f"0{n}b")), heading)
                    == table[row]
                )


@pytest.mark.parametrize("width", [1, 7, 10, 15, 18, 40, 80])
def test_vertical_tree_preserves_fitting_public_layouts(width: int) -> None:

    table = "0110"
    legacy = boolean._laserfuck_build(table, width)
    if max(map(len, legacy.splitlines())) > width:
        legacy = boolean._laserfuck_raise_funnel(legacy)
    source = esolangs.generate("LaserFuck", table, width=width).source
    if max(map(len, legacy.splitlines())) <= width:
        # The accumulator lookup is the default program here, kept where it fits.
        default = boolean.laserfuck(table)
        fits = max(map(len, default.splitlines())) <= width
        assert source == (default if fits else legacy)
    for heading in range(4):
        for row, expected in enumerate(table):
            assert run_laserfuck(source, list(f"{row:02b}"), heading) == expected


@pytest.mark.parametrize(("table", "n"), [("0001", 2), ("10010110", 3)])
def test_vertical_tree_places_inputs_in_stream_order(table: str, n: int) -> None:
    """A direct vertical-tree build computes its table at every heading.

    This is what the old permuted-input version protected once the
    permutation itself is gone: the ``vertical_tree=True`` build at
    width 1, raised through the funnel, reads its inputs in stream
    order (input ``k`` in cell ``k + 1``) and computes every row.
    """

    source = boolean._laserfuck_build(table, 1, vertical_tree=True)
    source = boolean._laserfuck_raise_funnel(source)
    for row, expected in enumerate(table):
        for heading in range(4):
            assert run_laserfuck(source, list(f"{row:0{n}b}"), heading) == expected


@pytest.mark.parametrize("width", [1, 40])
def test_a_width_tree_tests_only_essential_inputs(width: int) -> None:
    """Ignored inputs cost a bare step, not a node: f(c, d) of four inputs."""
    table = "0110" * 4
    program = boolean.laserfuck(table, width)
    assert len(program) < len(boolean.laserfuck("0110100110010110", width))
    for row in range(16):
        assert run_laserfuck(program, list(format(row, "04b")), 0) == table[row]


@pytest.mark.medium
@pytest.mark.parametrize(("n", "side"), [(6, 58)])
def test_balance_squares_the_snake(n: int, side: int) -> None:
    """The balanced build sizes the snaked lookup for a square."""
    table = format(random.Random(n).getrandbits(1 << n), f"0{1 << n}b")
    balanced = esolangs.generate("LaserFuck", table, balance=True).source
    assert balance_score(balanced)[0] == side
    assert _evaluate("LaserFuck", balanced, 60, inputs=n, max_rows=None) == table
    wrong = table[:-1] + str(1 - int(table[-1]))
    assert _evaluate("LaserFuck", balanced, 60, inputs=n, max_rows=None) != wrong


@pytest.mark.parametrize(
    "table",
    [
        "0110100110010110" * 4,  # parity: a sum mod 2
        "".join("1" if r.bit_count() >= 4 else "0" for r in range(128)),
        "0001" * 16,  # AND of the last two inputs, four ignored
        "".join("1" if r % 3 == 0 else "0" for r in range(64)),  # divisible by 3
    ],
)
def test_the_accumulator_answers_every_row_and_heading(table: str) -> None:
    """Every row, at a random first heading, prints its answer alone."""
    n = len(table).bit_length() - 1
    program = accumulated(table, n)
    assert program is not None
    rng = random.Random(n)
    for row in range(len(table)):
        bits = list(format(row, f"0{n}b"))
        assert run_laserfuck(program, bits, rng.randrange(4)) == table[row]


def test_the_accumulator_stays_within_linear_walks() -> None:
    """Off by its switch the lookups ship; a row number past 4T sums is refused."""
    table = "0110100110010110" * 16
    with patch.object(boolean, "_ACCUMULATE", new=False):
        off = boolean.laserfuck(table)
    assert grid_rank(boolean.laserfuck(table)) < grid_rank(off)
    rng = random.Random(1847)
    dense = "".join(rng.choice("01") for _ in range(64))
    assert accumulated(dense, 6) is None
