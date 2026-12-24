"""Covers :mod:`esolangs.languages.laserfuck.generator`."""

import importlib
import random
import re
from unittest.mock import patch

import pytest

import esolangs
from esolangs.generation.grid import grid_area
from esolangs.generation.lookup import constant_output
from esolangs.generation.wrap import balance_score
from esolangs.languages.laserfuck import generator as boolean
from esolangs.languages.laserfuck.generator import MARGIN
from esolangs.languages.laserfuck.tests.runners import run_laserfuck
from esolangs.runtime.io import ScriptedIO
from scripts.docs.evidence import construction_boundaries
from tests.support.evaluation import _evaluate
from tests.support.generator_support import (
    assert_saved_rows,
    measure_run,
    three_input_corpus_size,
)
from tests.support.witness_tables import row_bits, witnesses


class TestLaserFuck:
    def test_compact_layout_compares_straight_and_hanging_trees(self) -> None:
        """Explicit widths retain the old straight and hanging layouts."""
        table = "01101001" * 32
        natural = boolean.laserfuck(table, width=10_000)
        hanging = boolean.laserfuck(table, width=1)
        assert len(hanging) < len(natural)

    @pytest.mark.medium
    def test_sparse_tables_race_the_tree(self) -> None:
        """Sparse tables take the smaller tree; the row gate never skips it."""

        language = esolangs.Language("LaserFuck")
        for witness in construction_boundaries(language.name)["sparse_tree_race"]:
            n, table = witness.arity, witness.table()
            artifact = language.generate(table)
            assert artifact.source == boolean._laserfuck_pool(table, None)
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
            snaked = module._laserfuck_snaked(table)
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
                program = module._laserfuck_weighted(table)
                for combo in range(size):
                    bits = [str((combo >> (n - 1 - i)) & 1) for i in range(n)]
                    for heading in range(4):
                        assert run_laserfuck(program, bits, heading) == table[combo]

        from esolangs.languages.laserfuck.interpreter import _Machine
        from esolangs.languages.laserfuck.proof_formulas import workspace
        from esolangs.runtime.randomness import FirstDraw

        # The default sends these sparse tables to the smaller tree.
        for n, table in ((7, "0" * 127 + "1"), (8, "1" + "0" * 255)):
            program = module._laserfuck_weighted(table)
            assert boolean.laserfuck(table) != program
            for heading in range(4):
                stream = ScriptedIO("1" * n + "Q")
                machine = _Machine(program.splitlines(), stream, FirstDraw(heading))
                commands, written = measure_run(machine)
                assert commands == 4 * (1 << n) + 53 * n + 6 + 2 * (heading in (1, 2))
                machine.step()
                written.sample(machine.workspace_snapshot())
                assert written.bits <= workspace(n, program)
                assert stream.getvalue() == table[-1]
                assert stream.reads == n
                assert stream.input_char() == ord("Q")

    @pytest.mark.medium
    def test_an_ignored_input_crosses_no_arm(self) -> None:
        """The weighted lookup reads an ignored input but indexes the rest."""
        # Seven inputs, the middle one ignored: rows pair up across bit 3.
        base = "0110100110010110100110011001011001101001100101100110100110010110"
        table = "".join(base[(r >> 4) << 3 | r & 7] for r in range(128))
        program = boolean.laserfuck(table)
        # Five arms, and the last read's drop and first two zero tests.
        arms = sum(line.count("#v)-  ") for line in program.split("\n"))
        assert arms == 5
        for combo in range(128):
            bits = [str((combo >> (6 - i)) & 1) for i in range(7)]
            assert run_laserfuck(program, bits, 0) == table[combo]

    @pytest.mark.medium
    @pytest.mark.parametrize("used", [(0, 1), (0, 2, 3), (1, 2, 4, 5)])
    def test_paired_answers_at_every_row_and_heading(self, used) -> None:
        """Each cell holds two answers; ignored reads may follow the last."""
        rng = random.Random(len(used))
        small = (
            "0110" if len(used) == 2 else "".join(rng.choices("01", k=1 << len(used)))
        )
        n = used[-1] + 3
        table = "".join(
            small[int("".join(f"{row:0{n}b}"[i] for i in used), 2)]
            for row in range(1 << n)
        )
        for square in (False, True):
            program = boolean._laserfuck_snaked(table, square=square)
            for row in range(1 << n):
                got = run_laserfuck(program, list(f"{row:0{n}b}"), row % 4)
                assert got == table[row]

    @pytest.mark.medium
    @pytest.mark.parametrize("ignored", [(), (0,), (3,), (4, 8), (9,)])
    def test_a_chunk_a_row_at_every_heading(self, ignored) -> None:
        """Both splits answer within their bounds, ignored reads included."""
        from esolangs.languages.laserfuck import _chunks, proof_formulas
        from esolangs.languages.laserfuck.interpreter import _Machine
        from esolangs.runtime.randomness import FirstDraw

        used = [i for i in range(10) if i not in ignored]
        inner = f"{random.Random(5).getrandbits(1 << len(used)):0{1 << len(used)}b}"
        table = "".join(
            inner[int("".join(f"{row:010b}"[i] for i in used), 2)]
            for row in range(1 << 10)
        )
        for split in _chunks.chunk_splits(len(used)):
            program = _chunks.laserfuck_chunks(table, 10, split)
            assert program.startswith(proof_formulas._CHUNKED)
            for row in range(0, 1 << 10, 73):
                for heading in range(4):
                    machine = _Machine(
                        program.split("\n"),
                        ScriptedIO(f"{row:010b}"),
                        FirstDraw(heading),
                    )
                    _, written = measure_run(
                        machine, limit=proof_formulas.execution(10, program) + 2
                    )
                    machine.step()
                    assert machine.io.getvalue() == table[row]
                    assert written.bits <= proof_formulas.workspace(10, program)

    @pytest.mark.parametrize(("n", "split"), [(8, 2), (9, 3), (10, 4)])
    def test_chunks_one_answer_apart_clear_the_west_lane(self, n, split) -> None:
        """The ring needs a column more than one-step moves do (hung in 2.9.0)."""
        from esolangs.languages.laserfuck._chunks import laserfuck_chunks

        size = 1 << (n - split)
        chunk = random.Random(9).getrandbits(size)
        table = "".join(
            f"{chunk ^ ((1 << at) - 1):0{size}b}" for at in range(1 << split)
        )
        program = laserfuck_chunks(table, n, split)
        for row in (0, 77, (1 << n) - 1):
            result = esolangs.run(
                "LaserFuck",
                program,
                stdin=f"{row:0{n}b}",
                seed=2,
                limits=esolangs.ExecutionLimits(max_steps=30_000),
            )
            assert result.unwrap().output == table[row]

    def test_a_chunk_a_row_ships_from_nine_inputs(self) -> None:
        table = f"{random.Random(1847).getrandbits(1 << 10):0{1 << 10}b}"
        assert grid_area(boolean.laserfuck(table)) == 3040

    @pytest.mark.medium
    def test_a_snaked_arm_near_the_east_edge_starts_a_fresh_row(self) -> None:
        """A snake arm starting past width - 8 drops to a fresh row first."""
        # The weekly deadcode scan found this arm unreached (run
        # 49643099800).  Random 1847 over eight of ten inputs, 3 and 4
        # ignored, reaches it.
        base = format(random.Random(1847).getrandbits(256), "0256b")
        table = "".join(base[(r >> 7) << 5 | r & 31] for r in range(1 << 10))
        program = boolean._laserfuck_snaked(table)
        for row in range(0, 1 << 10, 7):
            bits = [str((row >> (9 - i)) & 1) for i in range(10)]
            assert run_laserfuck(program, bits, 0) == table[row]

    def test_input_reordering_folds_a_scattered_table(self) -> None:
        """The tree splits in whichever order folds most, not input order."""
        scattered = len(boolean.laserfuck("10101010"))
        aligned = len(boolean.laserfuck("11110000"))
        parity = len(boolean.laserfuck("01101001"))
        assert scattered == aligned
        assert aligned < parity

    def test_input_reordering_never_grows_a_program(self) -> None:
        """The identity order is built first and ties keep it."""
        assert ",>,>," in boolean._laserfuck_pool("01101001", None)

    def test_only_the_identity_order_is_built(self) -> None:
        """Each table costs one order, one natural layout."""

        # The package re-exports the generator under the submodule's own
        # name, so import the module explicitly rather than by attribute.
        module = importlib.import_module("esolangs.languages.laserfuck.generator")
        real = module._laserfuck_build

        for n, table, orders in ((3, "01011010", 1),):
            built = 0

            def counted(*args: object, _build: object = real, **kwargs: object) -> str:
                nonlocal built
                built += 1
                return _build(*args, **kwargs)

            with pytest.MonkeyPatch.context() as patch:
                patch.setattr(module, "_laserfuck_build", counted)
                boolean.laserfuck(table)
            assert built == orders, f"n={n} built {built} candidates"

    @pytest.mark.parametrize(
        "table",
        ["10101010", "11001100", "01011010", "00111100", "10010110"],
    )
    def test_reordered_programs_compute_the_table(self, table: str) -> None:
        """A reordered program still computes its function, at every heading."""
        program = boolean.laserfuck(table)
        for combo in range(8):
            bits = [(combo >> (2 - i)) & 1 for i in range(3)]
            for heading in range(4):
                got = run_laserfuck(program, [str(b) for b in bits], heading)
                assert got == table[combo], f"{table} inputs {bits} heading {heading}"

    def test_reordering_keeps_the_reads_in_stream_order(self) -> None:
        """Reordering moves where a bit is stored, never when it is read."""
        for table in ("10101010", "11110000", "01101001"):
            assert boolean.laserfuck(table).count(",") == 3

    def test_decimal_output_mode(self) -> None:
        """No ``\\xff`` marker, so the tape dumps as numbers, not bytes."""
        program = boolean.laserfuck("10")
        assert program.splitlines()[0][0] != "\u00ff"
        assert "\u00ff" not in program

    def test_prints_only_the_answer(self) -> None:
        """The dump is exactly the result: no input cells, no separators."""
        program = boolean.laserfuck("0001")  # AND2
        for bits, want in (([0, 1], "0"), ([1, 1], "1")):
            got = run_laserfuck(program, [str(b) for b in bits], 3)
            assert got == want, f"inputs {bits}"

    def test_loop_free_tree(self) -> None:
        """The decision tree branches with #, ) and a turning mirror."""
        program = boolean.laserfuck("0110")
        assert "#" in program
        assert ")" in program
        # the tree is mirrored, so a one-branch turns on '/' rather than '\\'
        assert "/" in program

    @pytest.mark.parametrize(
        ("table", "n", "width"),
        [
            # The tree is never folded and grows six columns per node, so the
            # narrowest width a table can honour rises with its input count:
            # roughly 19, 34, and 63 columns for one, two, and three inputs.
            ("01", 1, 20),
            ("01", 1, 40),
            ("10", 1, 80),
            ("0110", 2, 34),
            ("0110", 2, 80),
            ("1000", 2, 120),
            ("01101001", 3, 63),
            ("01101001", 3, 80),
            ("11111110", 3, 120),
        ],
    )
    def test_honours_a_width(self, table: str, n: int, width: int) -> None:
        """``width`` bounds the columns and the table still computes."""
        program = boolean.laserfuck(table, width)
        assert max(len(line) for line in program.split("\n")) <= width
        for combo in range(2**n):
            bits = row_bits(combo, n)
            for heading in range(4):
                got = run_laserfuck(program, [str(b) for b in bits], heading)
                assert got == str(int(table[combo])), f"{bits} heading {heading}"

    def test_a_width_stands_the_reader_on_end(self) -> None:
        """A width too narrow for the reader rotates it rather than failing."""
        table = "01101001"  # XOR3
        natural = max(len(ln) for ln in boolean.laserfuck(table, 10_000).split("\n"))
        assert natural > 30
        narrow = boolean.laserfuck(table, 30).split("\n")
        assert max(len(ln) for ln in narrow) <= 30
        assert len(narrow) > len(boolean.laserfuck(table, 10_000).split("\n"))

    def test_folded_readers_are_rings(self) -> None:
        """The folded reader loops rather than writing 48 '-' per input."""
        rows = boolean.laserfuck("0110", 80).split("\n")
        # columns 0..2 are the funnel; the reader starts at the margin
        head = rows[0][MARGIN:]
        legs = rows[1][MARGIN:]
        assert head.count("}") == 3, "the reader's own '}' plus one per ring"
        assert head.count("#/)") == 2, "each ring tests its counter"
        assert legs.count("^") == 2, "each ring returns to its own '}'"
        # no 48-'-' run survives anywhere in the program
        assert "-" * 10 not in "\n".join(rows)

    def test_ringed_leaves_sit_on_their_own_descent_rows(self) -> None:
        """A leaf needs no corridor: the beam already arrives moving right."""
        # width 50 forces the mirrored form, where the tree hangs below
        rows = boolean.laserfuck("0110", 50).split("\n")
        # 'x' only ever ends a leaf, so the leaf rows are exactly these
        leaves = [line for line in rows if "x" in line]
        assert len(leaves) == 4, "one leaf per input combination"
        # the all-zero leaf rides the row the tree starts on, so only the
        # mirrored, a one-branch's leaf hangs under a '/' and its code runs
        # leftward, so the 'x' comes *before* the turn.  The all-zero leaf
        # shares the tree's first row, which carries the entry mirror too.
        first = min(index for index, line in enumerate(rows) if "x" in line)
        turned = [
            line for index, line in enumerate(rows) if "x" in line and index > first
        ]
        assert len(turned) == 3
        for line in turned:
            assert line.index("x") < line.index("/")
        # nothing below the leaves: no bands, no drop corridors.  Mirrored,
        # a leaf's row ends at its turn rather than at its 'x'.
        assert rows[-1].rstrip()[-1] in "x/"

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

    def test_a_wide_grid_runs_the_tree_on_the_reader_s_rows(self) -> None:
        """Given the width, the tree needs no rows of its own at all."""
        wide = boolean.laserfuck("0110", 80).split("\n")
        narrow = boolean.laserfuck("0110", 50).split("\n")
        assert len(wide) < len(narrow), "sharing rows should cost fewer rows"
        assert max(len(line) for line in wide) > max(len(line) for line in narrow)
        # the reader's own first row carries tree code too
        assert "#/)" in wide[0], "the reader's last ring is on row 0"
        assert ">#v)" in wide[0], "and the tree's first node follows it there"

    def test_widths_resolve_to_coarse_bands(self) -> None:
        """Width requests resolve to a small set of coarse bands."""
        # Least-area selection buys area with banding: it cut n=3 width-pair
        # area 13.8%, and in exchange one upright build serves every request
        # from 18 to 30.  Balance-score selection kept finer bands but cost
        # 12-21% more area, so the coarse bands are the accepted trade.
        widths = [
            max(len(line) for line in boolean.laserfuck("0110", w).split("\n"))
            for w in (45, 40, 30, 25, 18)
        ]
        assert widths == [43, 34, 10, 10, 10]
        # asking for more never yields less, across the whole range, and
        # every result is one of the five bands
        scanned = [
            max(len(line) for line in boolean.laserfuck("0110", w).split("\n"))
            for w in range(8, 61)
        ]
        assert scanned == sorted(scanned)
        assert set(scanned) == {7, 10, 34, 43, 56}

    @pytest.mark.parametrize(
        ("table", "rows", "columns"),
        [
            ("01", 3, 44),
            ("0001", 3, 56),
            ("0110", 4, 56),
            ("11111110", 4, 68),
            ("01101001", 34, 12),  # the snaked lookup
        ],
    )
    def test_the_grid_has_exact_dimensions(
        self, table: str, rows: int, columns: int
    ) -> None:
        """The drawing's extents, pinned."""
        grid = boolean.laserfuck(table).split("\n")
        assert len(grid) == rows
        assert max(len(line) for line in grid) == columns

    @pytest.mark.parametrize(
        ("width", "rows", "columns"),
        [
            (18, 58, 10),
            (19, 58, 10),
            (27, 58, 10),
            (28, 58, 10),
            (35, 17, 34),
            (44, 6, 43),
        ],
    )
    def test_the_width_steps_land_where_they_should(
        self, width: int, rows: int, columns: int
    ) -> None:
        """XOR's layout at each probed width, pinned."""
        grid = boolean.laserfuck("0110", width).split("\n")
        assert len(grid) == rows
        assert max(len(line) for line in grid) == columns

    @pytest.mark.parametrize(
        ("table", "flip", "narrow", "wide"),
        [
            ("11111110", 69, (6, 49), (4, 68)),
            ("01101001", 69, (10, 49), (8, 68)),
        ],
    )
    def test_the_straight_layout_starts_at_its_exact_width(
        self,
        table: str,
        flip: int,
        narrow: tuple[int, int],
        wide: tuple[int, int],
    ) -> None:
        """One comparison chooses between the two whole layouts."""
        below = boolean.laserfuck(table, flip - 1).split("\n")
        assert (len(below), max(len(line) for line in below)) == narrow

        at = boolean.laserfuck(table, flip).split("\n")
        assert (len(at), max(len(line) for line in at)) == wide

        # The compact build is allowed to choose either named placement.
        free = boolean.laserfuck(table).split("\n")
        assert len("\n".join(free)) <= len("\n".join(at))

    def test_the_grid_uses_only_laserfuck_characters(self) -> None:
        """Nothing but the language's own glyphs and layout space."""
        allowed = set(" #)+,-/<>\\^_ovx{|}\n")
        for table in ("01", "0110", "0001", "01101001", "11111110"):
            assert set(boolean.laserfuck(table)) <= allowed, table

    def test_no_row_carries_trailing_space(self) -> None:
        """Rows are trimmed, so the grid's width is its content's width."""
        for table in ("01", "0110", "01101001"):
            for row in boolean.laserfuck(table).split("\n"):
                assert row == row.rstrip(), (table, repr(row))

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

    def test_ringed_leaves_leave_a_zero_answer_alone(self) -> None:
        """Cell 0 is the counter *and* the answer, so zero costs nothing."""
        zero = boolean.laserfuck("0000", 80)
        ones = boolean.laserfuck("1111", 80)
        assert ones.count("+") == zero.count("+") + 1, "a one costs exactly one '+'"

    def test_constant_subtrees_fold(self) -> None:
        """A constant slice becomes one leaf instead of branching further."""
        assert boolean.laserfuck("11111111").count("x") == 1
        assert boolean.laserfuck("11110000").count("x") == 2
        # Parity ships the snaked lookup; the tree is the race's other entry.
        assert boolean._laserfuck_pool("10010110", None).count("x") == 8

    def test_a_table_that_folds_nothing_sizes_each_leaf_to_its_path(self) -> None:
        """Parity's leaves retire cell ``k`` with ``-`` x (its bit + 1)."""
        program = boolean._laserfuck_pool("10010110", None)
        leaves = program.split("x")[:-1]
        assert len(leaves) == 8
        tails = set()
        for leaf in leaves:
            tail = re.search(r"(-{1,2}<){3}\+?$", leaf)
            assert tail, f"a leaf retires with a sized run: {leaf!r}"
            tails.add(tail.group().removesuffix("+"))
        assert len(tails) == 8, "each path's bits give its own run"

    def test_without_a_width_is_unchanged(self) -> None:
        """The default stays exactly what the generator always produced."""
        for table in ("01", "10", "0110", "01101001"):
            assert boolean.laserfuck(table) == boolean.laserfuck(table, None)

    def test_too_narrow_a_width_is_ignored(self) -> None:
        """A width the tree cannot fit in is ignored rather than raising."""
        program = boolean.laserfuck("01101001", 8)
        assert run_laserfuck(program, ["0", "0", "0"], 3) == "0"


@pytest.mark.medium
@pytest.mark.parametrize("heading", range(4))
def test_overhead_funnel_executes_the_witness_tables(heading: int) -> None:
    for n in range(1, 4):
        for table in witnesses(n):
            program = boolean.laserfuck(table, 1)
            for row in range(2**n):
                assert (
                    run_laserfuck(program, list(format(row, f"0{n}b")), heading)
                    == table[row]
                )


@pytest.mark.medium
def test_overhead_funnel_floor_and_corpus_size() -> None:
    _check_shared_route()
    assert max(map(len, boolean.laserfuck("0110", 1).splitlines())) == 4
    assert len(boolean.laserfuck("0110", 1)) == 569
    assert sum(len(boolean.laserfuck(format(v, "04b"), 1)) for v in range(16)) == 9104
    assert (
        sum(len(boolean.laserfuck(format(v, "08b"), 1)) for v in range(256)) == 101511
    )


def _check_shared_route() -> None:
    """The shared route answers at every heading, its bounds are exact."""
    from esolangs.languages.laserfuck.shared import shared_bounds, shared_laserfuck
    from tests.proofs.measurement import measure
    from tests.support.witness_tables import mod3_narrow

    # The lookups ship mod3_narrow below n = 12 (n=6: 854 cells to 3,273),
    # so n = 6 checks the route itself and n = 12 that it ships.
    table = mod3_narrow(6)
    program = shared_laserfuck(table)
    assert program is not None
    for row in range(64):
        bits = list(format(row, "06b"))
        for heading in range(4):
            assert run_laserfuck(program, bits, heading) == table[row]
    assert shared_bounds(program, 6) == measure(
        "LaserFuck", table, written=True, program=program
    )
    wide = mod3_narrow(12)
    assert esolangs.generate("LaserFuck", wide).source == shared_laserfuck(wide)
    assert len(esolangs.generate("LaserFuck", mod3_narrow(16)).source) == 6360
    # Positive control: drop the answer's final increment, ones read zero.
    at = program.rindex("+-x")
    cut = program[:at] + "-" + program[at + 1 :]
    assert any(
        run_laserfuck(cut, list(format(row, "06b")), 0) != table[row]
        for row in range(64)
    )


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
        assert source == legacy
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


@pytest.mark.parametrize("n", [1, 8, 12])
@pytest.mark.parametrize("bit", ["0", "1"])
def test_constants_drain_before_dump_at_every_heading(n, bit) -> None:
    from esolangs.languages.laserfuck.interpreter import run
    from esolangs.runtime.randomness import FirstDraw

    program = boolean.laserfuck(bit * (1 << n))
    assert len(program) == 2 * n + 20 + int(bit)
    rows = range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1)
    for row in rows:
        for heading in range(4):
            io = ScriptedIO(format(row, f"0{n}b") + "Q")
            run(program.splitlines(), io, rng=FirstDraw(heading))
            assert io.getvalue() == bit
            assert io.reads == n
            assert io.input_char() == ord("Q")


def test_three_input_corpus_size() -> None:
    assert three_input_corpus_size("LaserFuck") == 80929


def test_constant_analysis_reaches_dump(monkeypatch) -> None:
    assert boolean.constant_output is constant_output
    baseline = boolean.laserfuck("0000")
    monkeypatch.setattr(boolean, "constant_output", lambda _: "1")
    mutant = boolean.laserfuck("0000")
    for heading in range(4):
        assert run_laserfuck(baseline, ["1", "0"], heading) == "0"
        assert run_laserfuck(mutant, ["1", "0"], heading) == "1"
