"""Covers :mod:`esolangs.languages.circuit_diagram.generator` and its layout guards."""

import hashlib
import importlib
import random
from unittest.mock import patch

import pytest

import esolangs
from esolangs import run as execute
from esolangs.generation.wrap import balance_score
from esolangs.languages.circuit_diagram import generator as boolean
from esolangs.languages.circuit_diagram.generator.hlayout import _LATTICE, _h_size
from esolangs.runtime._vm_adapter import _capture_workspace
from esolangs.runtime.io import ScriptedIO
from scripts.benchmark import WrittenState
from scripts.docs.evidence import construction_boundaries
from tests.support.evaluation import _evaluate
from tests.support.event_io import ReadFirstIO
from tests.support.generator_support import assert_saved_rows, three_input_corpus_size
from tests.support.witness_tables import row_bits, witnesses


# 6.2s over 99 tests: builds and runs banded drawings.
@pytest.mark.medium
class TestCircuitDiagramLayoutGuards:
    """The layout's collision checks, reached by constructing the state."""

    @staticmethod
    def _layout() -> object:

        return boolean._Layout()

    def test_two_signals_may_not_run_the_same_way_through_a_cell(self) -> None:
        layout = self._layout()
        layout.run_horizontal(2, 5, 4, 7)
        with pytest.raises(AssertionError) as caught:
            layout.run_horizontal(2, 5, 4, 9)
        assert str(caught.value) == "two signals run horizontal through (3, 4)"
        layout = self._layout()
        layout.run_vertical(3, 2, 6, 1)
        with pytest.raises(AssertionError) as caught:
            layout.run_vertical(3, 2, 6, 2)
        assert str(caught.value) == "two signals run vertical through (3, 3)"

    def test_partly_overlapping_runs_clash_at_the_first_shared_cell(self) -> None:
        """Runs are intervals now, so overlap is not only exact re-tracing."""
        layout = self._layout()
        layout.run_horizontal(2, 6, 4, 7)
        with pytest.raises(AssertionError) as caught:
            layout.run_horizontal(4, 8, 4, 9)
        assert str(caught.value) == "two signals run horizontal through (5, 4)"

    def test_one_signal_may_reclaim_its_own_cells(self) -> None:
        """A repeated claim by the same signal is the ordinary case."""
        layout = self._layout()
        layout.run_horizontal(2, 5, 4, 7)
        layout.run_horizontal(2, 5, 4, 7)
        assert layout.render().split("\n")[4] == "   --"

    def test_two_signals_may_cross_at_right_angles(self) -> None:
        """The clash is per direction: crossing wires share the cell as ``=``."""
        layout = self._layout()
        layout.run_horizontal(2, 5, 4, 1)
        layout.run_vertical(3, 2, 6, 2)
        rows = layout.render().split("\n")
        assert rows[3] == "   |"
        assert rows[4] == "   =-"
        assert rows[5] == "   |"

    @pytest.mark.parametrize(
        ("run", "args"),
        [("run_horizontal", (2, 5, 4, 1)), ("run_vertical", (3, 2, 6, 1))],
    )
    def test_a_wire_may_not_cross_a_glyph(
        self, run: str, args: tuple[int, ...]
    ) -> None:
        """Both run directions consult the glyphs along their line."""
        layout = self._layout()
        layout.glyph(3, 4, "&")
        with pytest.raises(AssertionError) as caught:
            getattr(layout, run)(*args)
        assert str(caught.value) == "wire crosses glyph at (3, 4)"

    def test_a_glyph_may_not_land_on_a_glyph(self) -> None:
        layout = self._layout()
        layout.glyphs[(1, 1)] = "&"
        with pytest.raises(AssertionError) as caught:
            layout._check_free(1, 1)
        assert str(caught.value) == "two glyphs at (1, 1)"

    @pytest.mark.parametrize("axis", ["horizontal", "vertical"])
    def test_a_glyph_may_not_land_on_a_wire(self, axis: str) -> None:
        """Both wire tables are consulted, not just the first."""
        layout = self._layout()
        if axis == "horizontal":
            layout.run_horizontal(0, 2, 1, 1)
        else:
            layout.run_vertical(1, 0, 2, 1)
        with pytest.raises(AssertionError) as caught:
            layout._check_free(1, 1)
        assert str(caught.value) == "glyph at (1, 1) lands on a wire"

    def test_a_free_cell_takes_a_glyph(self) -> None:
        self._layout()._check_free(1, 1)

    def test_a_run_between_touching_junctions_records_nothing(self) -> None:
        """The span is exclusive, so neighbours leave no cell to claim."""
        layout = self._layout()
        layout.run_vertical(3, 4, 4, 1)
        layout.run_vertical(3, 4, 5, 1)
        assert layout.render() == ""
        # A real span through the same cells still records, so the guard
        # above rejected the empty interval rather than the coordinates.
        layout.run_vertical(3, 2, 6, 1)
        assert layout.render() != ""

    def test_the_clash_scan_keeps_looking_after_its_first_hit(self) -> None:
        """The reported cell is the earliest, not the first one found."""

        late_is_earlier = boolean._Layout._clash([(6, 9, 1), (2, 4, 2)], None, 0, 10, 9)
        assert late_is_earlier == (2, True)
        early_stays = boolean._Layout._clash([(2, 4, 1), (6, 9, 2)], None, 0, 10, 9)
        assert early_stays == (2, True)

    def test_interval_primitives_keep_order_and_the_earliest_clash(self) -> None:
        """Guard-only insertion and a later glyph preserve the first hit."""

        runs = [(6, 9, 2)]
        boolean._Layout._record(runs, (2, 4, 1))
        assert runs == [(2, 4, 1), (6, 9, 2)]
        assert boolean._Layout._clash(runs, [7], 0, 10, 9) == (2, True)

    @pytest.mark.parametrize(
        ("dx", "dy"),
        [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if (dx, dy) != (0, 0)],
    )
    def test_adjacent_junctions_of_different_signals_are_rejected(
        self, dx: int, dy: int
    ) -> None:
        """All eight neighbours, diagonals included, merge and so are refused."""
        layout = self._layout()
        layout.junctions[(5, 5)] = 1
        layout.junctions[(5 + dx, 5 + dy)] = 2
        with pytest.raises(AssertionError) as caught:
            layout._check_junction_spacing()
        assert str(caught.value) in (
            f"junctions of different signals touch at (5, 5) and ({5 + dx}, {5 + dy})",
            f"junctions of different signals touch at ({5 + dx}, {5 + dy}) and (5, 5)",
        )

    def test_junctions_of_the_same_signal_may_touch(self) -> None:
        """One signal's own junctions are a single wiring already."""
        layout = self._layout()
        layout.junctions[(5, 5)] = 1
        layout.junctions[(6, 6)] = 1
        layout._check_junction_spacing()

    def test_junctions_one_clear_of_each_other_are_accepted(self) -> None:
        """Distance 2 is what every real layout keeps, and it is legal."""
        layout = self._layout()
        layout.junctions[(5, 5)] = 1
        layout.junctions[(7, 5)] = 2
        layout._check_junction_spacing()

    def test_the_online_fold_keeps_the_width_logarithmic(self) -> None:
        """Each extra input doubles the cofactors and costs a bounded step."""
        widths = {}
        for n in (3, 4, 5, 6):
            table = "".join(str((i).bit_count() % 2) for i in range(2**n))
            drawing = boolean.circuit_diagram(table)
            widths[n] = max(len(row) for row in drawing.splitlines())
        assert widths == dict.fromkeys((3, 4, 5, 6), 4)
        # Full parity uses a constant-width native XOR ladder.
        steps = [widths[n + 2] - widths[n] for n in (3, 4)]
        assert max(steps) <= 64, steps

    @pytest.mark.slow
    def test_emitted_size_is_linear_in_the_table(self) -> None:
        """Dense output stays below the constructive linear H-layout bound."""
        from esolangs.languages.circuit_diagram.generator.hlayout import _h_term_layout
        from esolangs.languages.circuit_diagram.generator.source_size import (
            layout_source_size,
        )
        from esolangs.languages.circuit_diagram.tests import (
            test_boolean_circuit_diagram_pool as pool,
        )

        for n in (8, 9):
            digest = hashlib.sha256(f"dense:{n}".encode()).digest()
            bits = []
            block = 0
            while len(bits) < 2**n:
                digest = hashlib.sha256(digest + bytes([block & 255])).digest()
                bits.extend(str(byte & 1) for byte in digest)
                block += 1
            table = "".join(bits[: 2**n])
            code = boolean.circuit_diagram(table)
            fallback = _h_term_layout(table)
            assert len(code) <= layout_source_size(fallback)
            assert pool._execute(table, code, range(len(table))) <= 2 * n + 2

    def test_h_layout_reserves_linear_area(self) -> None:
        """Two input levels quarter recursively without overlapping leaves."""
        from esolangs.languages.circuit_diagram.generator.hlayout import (
            _LATTICE,
            _h_blocks,
            _h_minterm_sites,
            _h_sites,
            _h_size,
        )

        for n in range(1, 12):
            blocks = _h_blocks(n)
            leaf_depth = n if n % 2 == 0 else n - 1
            leaves = [
                block
                for prefix, block in blocks.items()
                if prefix.bit_length() - 1 == leaf_depth
            ]
            assert len(leaves) == 2**leaf_depth
            assert len({(block.x, block.y) for block in leaves}) == len(leaves)
            assert all(
                x % _LATTICE == 0 and y % _LATTICE == 0
                for x, y in _h_minterm_sites(n).values()
            )
            sites = _h_sites(n)
            assert len(sites) == 2**n - 1
            assert len(set(sites.values())) == len(sites)
            assert _h_size(n) ** 2 <= 10_000 * 2**n

        from esolangs.languages.circuit_diagram.generator.hlayout import _h_term_layout
        from esolangs.languages.circuit_diagram.tests import (
            test_boolean_circuit_diagram_pool as pool,
        )
        from tests.support.witness_tables import dense

        for n in (3, 5, 7):
            table = dense(n)
            pool._execute(table, _h_term_layout(table).render(), (0, 1, len(table) - 1))

    def test_h_depth_buckets_bound_literal_anchor_visits(self) -> None:
        from esolangs.languages.circuit_diagram.generator.hlayout import _h_term_plan

        for n in range(2, 13):
            plan = _h_term_plan("01" * (1 << (n - 1)))
            assert len(plan.levels) == n + 1
            assert sum(map(len, plan.levels)) == len(plan.sites) == 2 ** (n + 1) - 1
            for depth, nodes in enumerate(plan.levels):
                assert len(nodes) == 1 << depth
                assert set(nodes) == set(range(1 << depth, 1 << (depth + 1)))
            visits = 2 * sum(
                (n - depth) * len(nodes) for depth, nodes in enumerate(plan.levels)
            )
            assert visits == 4 * (1 << n) - 2 * n - 4

    @pytest.mark.slow
    def test_h_layout_executes_every_two_input_table(self) -> None:
        """The routed minterm and reduction trees compute all small functions."""
        from esolangs.languages.circuit_diagram.generator.hlayout import _h_term_layout
        from esolangs.languages.circuit_diagram.interpreter import run

        for value in range(1, 15):
            table = format(value, "04b")
            program = _h_term_layout(table).render().splitlines()
            output = []
            for index in range(4):
                bits = format(index, "02b")
                io = ScriptedIO("".join(f"{bit}" for bit in bits))
                run(program, io)
                output.append(io.getvalue())
            assert "".join(output) == table

    def test_layout_index_stops_past_the_probe(self) -> None:
        """The interval guard stops once later wires and glyphs are reached."""

        assert boolean._Layout._clash([(10, 12, 1)], [10], 0, 5, 0) is None

    def test_invert_can_start_a_new_band(self) -> None:
        """A complement honors a width already exhausted by its input."""
        _check_complemented_projection_inverts_a_bare_input_rail()

        builder = boolean._Builder()
        source = builder.input_bus()
        builder.limit = 0
        builder.band_start = builder.next_column
        assert builder.invert(source) != source

    def test_real_layouts_never_come_within_one_cell(self) -> None:
        """The generator's spacing keeps every table clear of the guard."""

        closest = []
        original = boolean._Layout._check_junction_spacing

        def record(layout: object) -> None:
            items = list(layout.junctions.items())
            for index, ((x1, y1), first) in enumerate(items):
                for (x2, y2), second in items[index + 1 :]:
                    if first != second:
                        closest.append(max(abs(x1 - x2), abs(y1 - y2)))
            original(layout)

        with pytest.MonkeyPatch.context() as patch:
            patch.setattr(boolean._Layout, "_check_junction_spacing", record)
            for table_int in range(16):
                boolean.circuit_diagram(format(table_int, "04b"))
        assert closest, "no layout carried two signals' junctions"
        assert min(closest) >= 2

    @staticmethod
    def _run_at(table: str, width: int | None) -> str:
        """The banded program's output for every input, in table order."""
        from esolangs.languages.circuit_diagram.interpreter import run

        n = len(table).bit_length() - 1
        program = boolean.circuit_diagram(table, width).split("\n")
        results = []
        for index in range(len(table)):
            stdin = "".join(f"{bit}" for bit in format(index, f"0{n}b"))
            io = ScriptedIO(stdin)
            run(program, io)
            results.append(io.getvalue())
        return "".join(results)

    @pytest.mark.slow
    def test_a_width_bands_the_drawing_and_it_still_computes(self) -> None:
        """Banding carries the live signals left; the circuit is unchanged."""

        # ``00101111`` at 30 is the case that bands on the final ``~``: a
        # dense table is drawn from its zero rows and inverted, and that one
        # gate sits past the whole network, where it used to run over the
        # width because only ``gate`` checked.
        for table in ("01101001", "0110100110010110", "00010111", "00101111"):
            flat = boolean.circuit_diagram(table)
            wide = max(len(row) for row in flat.splitlines())
            floor = max(
                len(row) for row in boolean.circuit_diagram(table, 1).splitlines()
            )
            for width in (1, 30, 50, 60, 80, wide):
                narrow = boolean.circuit_diagram(table, width)
                columns = max(len(row) for row in narrow.splitlines())
                assert columns <= max(width, floor), (table, width, columns)
                assert self._run_at(table, width) == table, (table, width)

    def test_narrow_gate_groups_preserve_every_small_table(self) -> None:
        """Compact groups and native XOR gates preserve every small table."""

        language = esolangs.Language("Circuit Diagram")
        records = construction_boundaries(language.name)
        for witness in records["narrow_output_margin_retry"]:
            table = witness.table()
            for width, routes in ((4, [None, 4]), (5, [None, 5, 3])):
                with patch.object(
                    boolean, "_circuit_diagram_at", wraps=boolean._circuit_diagram_at
                ) as layout:
                    artifact = language.generate(table, width=width)
                assert [call.args[1] for call in layout.call_args_list] == routes
                assert_saved_rows(language, artifact, table, range(len(table)))

        program = boolean.circuit_diagram("0110", 1)
        assert max(map(len, program.splitlines())) == 4
        for n in range(1, 4):
            for table in witnesses(n):
                assert self._run_at(table, 1) == table

    def test_affine_floor_uses_native_xor_in_public_programs(self) -> None:
        """The output returns beneath the native XOR gate."""

        program = esolangs.generate("Circuit Diagram", "0110", width=1).source
        assert max(map(len, program.splitlines())) == 4
        assert "x" in program
        # The old six-column gate already fits this request.
        assert "x.-:" in str(
            esolangs.generate("Circuit Diagram", "0110", width=6).source
        )
        for table in ("0110", "1001"):
            for width in (1, 4, 5, 6, 9, 11, 19):
                assert self._run_at(table, width) == table

    def test_native_affine_chains_verify_constants_and_complements(self) -> None:
        from esolangs.languages.circuit_diagram.generator.balance import (
            affine_circuit,
        )
        from esolangs.languages.circuit_diagram.interpreter import run

        for n in range(1, 4):
            for table in witnesses(n):
                program = affine_circuit(table, 1)
                if program is None:
                    continue
                for row, expected in enumerate(table):
                    io = ScriptedIO(format(row, f"0{n}b"))
                    run(program.splitlines(), io)
                    assert io.getvalue() == expected
                    assert io.reads == n
        table = "0011110011000011"  # XOR of three inputs, with a fourth discarded.
        program = affine_circuit(table, 1)
        assert program is not None
        for row, expected in enumerate(table):
            io = ScriptedIO(f"{row:04b}Q")
            run(program.splitlines(), io)
            assert io.getvalue() == expected
            assert io.input_char() == ord("Q")

    def test_output_columns_fit_the_affine_and_mux_boundary(self) -> None:

        for table in ("00000001", "01101001", "0110100110010110"):
            floor = max(map(len, boolean.circuit_diagram(table, 1).splitlines()))
            for width in range(1, 25):
                program = boolean.circuit_diagram(table, width)
                assert max(map(len, program.splitlines())) <= max(width, floor)
                assert self._run_at(table, width) == table

        builder = boolean._Builder()
        assert boolean._mux(builder, [None, None], "0", "0") == "0"
        assert boolean._mux(builder, [7, None], "0", "1") == 7
        assert builder.next_signal == 0

    def test_banding_brings_every_arity_inside_eighty(self) -> None:
        """Dense folds exceed eighty columns while their bands still fit."""
        from tests.support.witness_tables import dense

        for n in (6, 7, 8):
            table = dense(n)
            flat = boolean.circuit_diagram(table)
            banded = boolean.circuit_diagram(table, 80)
            assert max(len(row) for row in flat.splitlines()) > 80, n
            assert max(len(row) for row in banded.splitlines()) <= 80, n
            # Compact groups can fit without a band; actual bands add rows.
            assert len(banded.splitlines()) >= len(flat.splitlines()), n
            assert self._run_at(table, 80) == table

    @pytest.mark.slow
    def test_a_band_must_re_carry_what_an_earlier_one_moved(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Forgetting a carried signal hands its column away while it is live."""

        from tests.support.witness_tables import dense

        module = importlib.import_module("esolangs.languages.circuit_diagram.generator")
        original = boolean._Builder._band

        def forgetful(self: boolean._Builder) -> None:
            original(self)
            self.live.clear()

        # Full parity now takes the XOR ladder and never enters a band.
        table = dense(6)
        monkeypatch.setattr(boolean._Builder, "_band", forgetful)
        with pytest.raises(AssertionError, match="two signals run vertical"):
            module.circuit_diagram(table, 40)
        monkeypatch.undo()
        # and with the carry kept, the same drawing builds and computes
        assert self._run_at(table, 40) == table


class TestCircuitDiagram:
    """The Circuit Diagram generator (a real gate network, input-reading)."""

    @staticmethod
    def run_table(table: str) -> str:
        """Return the generated program's output for every input, in order."""
        from esolangs.languages.circuit_diagram.interpreter import run

        n = len(table).bit_length() - 1
        program = boolean.circuit_diagram(table).split("\n")
        results = []
        for index in range(len(table)):
            bits = format(index, f"0{n}b")
            stdin = "".join(f"{bit}" for bit in bits)
            io = ScriptedIO(stdin)
            run(program, io)
            results.append(io.getvalue())
        return "".join(results)

    @pytest.mark.parametrize(
        ("table", "tildes"),
        [
            ("0001", 0),  # AND: ``0/x`` and ``0/1`` read plain rails only
            ("01", 0),  # identity: likewise
            ("10", 1),  # NOT is the complemented selector
            ("0110", 0),  # Native XOR needs no complemented selector
        ],
    )
    def test_only_needed_complements_are_built(self, table: str, tildes: int) -> None:
        """A ``~`` is drawn only when a mux rule needs the inverse selector."""

        assert boolean.circuit_diagram(table).count("~") == tildes

    def test_complementary_sparse_tables_have_comparable_drawings(self) -> None:
        """Shannon folding handles a function and its complement symmetrically."""

        dense = boolean.circuit_diagram("11111110")  # NAND3: seven ones
        sparse = boolean.circuit_diagram("00000001")  # its complement: one
        assert [dense.count(glyph) for glyph in "ao~"] == [0, 2, 3]
        assert [sparse.count(glyph) for glyph in "ao~"] == [2, 0, 0]
        # both compute their own table, whichever way they were drawn
        assert self.run_table("11111110") == "11111110"
        assert self.run_table("00000001") == "00000001"

    def test_a_constant_table_is_never_complemented(self) -> None:
        """It is already one gate, so complementing only swaps the glyph."""
        assert self.run_table("1111") == "1111"
        assert self.run_table("0000") == "0000"

    @pytest.mark.parametrize("table", ["0000111100010001", "0000111101110111"])
    def test_equal_cofactors_from_different_gates_still_get_a_complement(
        self, table: str
    ) -> None:
        """The fold compares signals, not functions, so ``0001|0001`` muxes."""
        assert self.run_table(table) == table

    def test_four_input_primality(self) -> None:
        """The same function the wiki's own worked example computes."""
        primes = {n for n in range(2, 16) if all(n % d for d in range(2, n))}
        table = "".join("1" if n in primes else "0" for n in range(16))
        assert self.run_table(table) == table

    @pytest.mark.slow  # 256 builds, eight rows each
    def test_every_three_input_table_executes(self) -> None:
        """Every three-input table computes itself."""
        for table in witnesses(3):
            assert self.run_table(table) == table

    def test_each_run_prints_exactly_one_bit(self) -> None:
        """The output wire is live for exactly one generation."""
        from esolangs.languages.circuit_diagram.interpreter import run

        for table in ("0001", "0110", "00010111"):
            n = len(table).bit_length() - 1
            program = boolean.circuit_diagram(table).split("\n")
            for index in range(len(table)):
                stdin = "".join(f"{b}\n" for b in format(index, f"0{n}b"))
                io = ScriptedIO(stdin)
                run(program, io)
                assert len(io.getvalue()) == 1

    def test_input_lines_start_with_a_dash(self) -> None:
        """Each bit arrives on its own line, which the spec makes an input."""

        rows = boolean.circuit_diagram("00010111").rsplit("\n}\n", 1)[-1].split("\n")
        starts = [row for row in rows if row.startswith("-")]
        assert len(starts) == 3

    def test_a_route_may_cross_a_hold_but_not_corner_beside_it(self) -> None:
        """A held cell keeps corners out of its neighbourhood, not wires."""
        from esolangs.languages.circuit_diagram.generator.hlayout import (
            _h_reserve_terms,
            _h_term_layout,
            _h_term_plan,
        )
        from esolangs.languages.circuit_diagram.generator.layout import (
            _HOLD,
            _RoutingLayout,
        )
        from tests.support.witness_tables import dense

        table = dense(3)
        held = _RoutingLayout()
        _h_reserve_terms(held, _h_term_plan(table))
        model = _h_term_layout(table)
        joins = [(x, y) for (x, y), glyph in model.glyphs.items() if glyph == "o"]
        assert joins
        # Both left-side inputs of every future result OR must be protected.
        for x, y in joins:
            assert held._reserved[x - 1, y - 1] == _HOLD
            assert held._reserved[x - 1, y + 1] == _HOLD

        layout = _RoutingLayout()
        layout.reserve((1, 10), _HOLD)  # beside the ``down`` corner
        with pytest.raises(AssertionError, match=r"down route .* collides"):
            layout.route((0, 0), (20, 10), 5, "down")
        layout.route((0, 0), (20, 10), 5, "across")  # crosses column 1
        assert (20, 0) in layout.junctions
        layout.route((0, 12), (20, 22), 6, "under")
        assert (0, 24) in layout.junctions
        assert (20, 24) in layout.junctions
        layout.release(_HOLD)
        assert not layout._reserved

    @pytest.mark.parametrize("collision", ["endpoint", "neighbour", "interior"])
    def test_a_route_refuses_each_kind_of_claimed_cell(self, collision: str) -> None:
        """Endpoints, their neighbours and run interiors are all guarded."""
        from esolangs.languages.circuit_diagram.generator.layout import _RoutingLayout

        layout = _RoutingLayout()
        if collision == "endpoint":
            layout.glyphs[(0, 0)] = "x"
        elif collision == "neighbour":
            layout.junctions[(1, 1)] = 2
        else:
            layout.run_horizontal(0, 2, 0, 2)  # another signal covers (1, 0)
        assert not layout._route_is_free([(0, 0), (2, 0)], 1)

    @pytest.mark.slow  # ~6s: three n=4 builds, sixteen interpreted rows each
    def test_h_layout_lanes_execute_at_four_inputs(self) -> None:
        """Fixed lanes lay a correct circuit where every wire class meets."""

        from esolangs.languages.circuit_diagram.generator.hlayout import _h_term_layout
        from esolangs.languages.circuit_diagram.interpreter import run

        rng = random.Random(4)
        for _ in range(3):
            table = "".join(rng.choice("01") for _ in range(16))
            if "1" not in table:
                continue
            program = _h_term_layout(table).render().splitlines()
            for index in range(16):
                io = ScriptedIO("".join(f"{bit}" for bit in format(index, "04b")))
                run(program, io)
                assert io.getvalue() == table[index], (table, index)


def test_a_repeated_subtree_is_drawn_once_and_still_computes() -> None:

    def gates(t):
        return sum(
            map(str(boolean.circuit_diagram(t)).rsplit("\n}\n", 1)[-1].count, "aoxM")
        )

    tiled, distinct = "0110111010010011" * 2, "01101110100100110011101011000101"
    assert gates(tiled) < gates(distinct)
    assert (
        _evaluate("Circuit Diagram", str(boolean.circuit_diagram(tiled, 40)), inputs=5)
        == tiled
    )


@pytest.mark.slow
@pytest.mark.parametrize("inputs", [6, 8])
@pytest.mark.parametrize("affine", [False, True])
def test_circuit_gate_column_and_band_fit_transitions(inputs, affine) -> None:

    language = "Circuit Diagram"
    rng = random.Random(1022 + inputs)
    table = (
        "".join(str(row.bit_count() % 2) for row in range(1 << inputs))
        if affine
        else "".join(rng.choice("01") for _ in range(1 << inputs))
    )
    default = esolangs.generate(language, table).source
    balanced = esolangs.generate(language, table, balance=True).source
    # Once the flat drawing fits, all larger widths repeat it.
    widest = max(map(len, boolean._circuit_diagram_at(table, None).split("\n")))
    layouts = [default] + [
        esolangs.generate(language, table, width=width).source
        for width in range(1, widest + 1)
    ]
    if inputs >= 8 and "1" in table:
        from esolangs.languages.circuit_diagram.generator.hlayout import _h_term_layout

        layouts.append(_h_term_layout(table).render())
    assert balanced in layouts
    assert balance_score(balanced) == min(map(balance_score, layouts))
    for row in (0, 1, len(table) // 2, len(table) - 1):
        bits = tuple(map(int, format(row, f"0{inputs}b")))
        output = (
            execute(language, balanced, stdin=esolangs.encode_inputs(language, bits))
            .unwrap()
            .output
        )
        assert esolangs.read_answer(language, output) == table[row]


@pytest.mark.medium
@pytest.mark.parametrize("bit", ["0", "1"])
def test_wide_constant_uses_native_sources_after_all_ports(bit) -> None:

    table = bit * 256
    program = boolean.circuit_diagram(table)
    assert program == "-\n" * 8 + ("(" if bit == "0" else ")") + "-:"
    assert len(program) < len(boolean._circuit_diagram_at(table, None))
    assert _evaluate("Circuit Diagram", program, inputs=8) == table


@pytest.mark.medium
def test_wide_constant_balance_keeps_the_old_square_candidate() -> None:
    from esolangs.languages.circuit_diagram.generator.hlayout import _h_term_layout

    table = "1" * 256
    legacy = _h_term_layout(table).render()
    program = esolangs.generate("Circuit Diagram", table, balance=True).source
    assert balance_score(program) <= balance_score(legacy)
    assert len(program) <= len(legacy)
    assert _evaluate("Circuit Diagram", program, inputs=8) == table


@pytest.mark.medium
@pytest.mark.parametrize("inputs", [8, 9])
def test_wide_repeated_cofactors_use_the_bounded_shared_circuit(inputs) -> None:
    from esolangs.languages.circuit_diagram.generator.hlayout import _h_term_layout

    table = "".join(str(row.bit_count() % 2) for row in range(1 << inputs))
    models: list = []
    boolean._linear_shared_layout(table, inputs, models)
    model = min(models, key=lambda m: m.bounds()[0] * m.bounds()[1])
    program = boolean.circuit_diagram(table)
    lines = program.splitlines()
    assert len(lines) * max(map(len, lines)) <= model.bounds()[0] * model.bounds()[1]
    legacy = _h_term_layout(table)
    assert model.bounds()[0] * model.bounds()[1] < (
        legacy.bounds()[0] * legacy.bounds()[1]
    )
    assert sum(map(program.count, "aoxX~")) <= 7 * inputs
    assert _evaluate("Circuit Diagram", program, inputs=inputs) == table


@pytest.mark.medium
def test_complete_wide_projection_retains_nonadjacent_ports() -> None:
    from esolangs.languages.circuit_diagram.generator.hlayout import _h_term_layout
    from esolangs.languages.circuit_diagram.generator.hpool import _large_pool_layout

    rng = random.Random(841)
    residual = "".join(rng.choice("01") for _ in range(128))
    # Input six is ignored; the last input keeps its original eighth port.
    table = "".join(residual[((row >> 2) << 1) | (row & 1)] for row in range(256))
    model = _large_pool_layout(
        residual, input_order=[0, 1, 2, 3, 4, 5, 7], port_inputs=8
    )
    program = boolean.circuit_diagram(table)
    height, width = model.bounds()
    lines = program.splitlines()
    assert len(lines) * max(map(len, lines)) <= height * width
    legacy = _h_term_layout(table)
    assert model.bounds()[0] * model.bounds()[1] < (
        legacy.bounds()[0] * legacy.bounds()[1]
    )
    assert _evaluate("Circuit Diagram", program, inputs=8) == table


@pytest.mark.medium
@pytest.mark.parametrize("kind", ["shared", "projected", "minterms"])
def test_wide_layouts_preserve_execution_and_written_state_bounds(kind) -> None:
    from esolangs.debugger import make_vm

    rng = random.Random(841)
    if kind == "shared":
        table = "".join(str(row.bit_count() % 2) for row in range(256))
    elif kind == "projected":
        residual = "".join(rng.choice("01") for _ in range(128))
        table = "".join(residual[((row >> 2) << 1) | (row & 1)] for row in range(256))
    else:
        table = "".join(rng.choice("01") for _ in range(256))
    program = boolean.circuit_diagram(table)
    for row in (0, 1, 128, 255):
        stdin = esolangs.encode_inputs("Circuit Diagram", list(map(int, f"{row:08b}")))
        vm = make_vm("Circuit Diagram", program, stdin=stdin)
        state = WrittenState(_capture_workspace(vm))
        commands = 0
        while not vm.halted and commands < 18:
            vm.step()
            state.sample(_capture_workspace(vm))
            commands += 1
        assert vm.halted
        assert vm.output == table[row]
        assert state.bits <= 7 * 256 + 2 * 8 - 9


def test_h_side_closed_form() -> None:
    for k in range(64):
        assert _h_size(2 * k) == _LATTICE * (12 * 2**k - 4 * k - 10)
        assert _h_size(2 * k + 1) == _LATTICE * (14 * 2**k - 4 * k - 12)
        assert _h_size(2 * k) ** 2 < 144 * _LATTICE**2 * 2 ** (2 * k)
        assert _h_size(2 * k + 1) ** 2 < 144 * _LATTICE**2 * 2 ** (2 * k + 1)


def _check_layout_admission() -> None:
    from esolangs.languages.circuit_diagram.generator import balance

    language = esolangs.Language("Circuit Diagram")
    cases = construction_boundaries(language.name)
    for witness in cases["default_model_race_cutoff"]:
        table = witness.table()
        with patch.object(
            boolean, "_competing_model_circuit", wraps=boolean._competing_model_circuit
        ) as race:
            artifact = language.generate(table)
        assert race.call_count == int(witness.arity == 4)
        _check_saved_layout(language, artifact, table)

    for witness in cases["balanced_h_and_pool_admission"]:
        table = witness.table()
        with (
            patch.object(balance, "_h_term_layout", wraps=balance._h_term_layout) as h,
            patch.object(
                balance, "_compact_pool_layout", wraps=balance._compact_pool_layout
            ) as pool,
        ):
            artifact = language.generate(table, balance=True)
        assert h.call_count == int(witness.arity >= 8)
        assert pool.call_count == int(witness.arity == 9)
        _check_saved_layout(language, artifact, table)


def _check_saved_layout(language, artifact, table: str) -> None:
    restored = language.from_json(language.to_json(artifact))
    prepared = language.prepare(restored)
    n = len(table).bit_length() - 1
    for row in (0, 1, len(table) // 2, len(table) - 1):
        result = prepared.evaluate(row_bits(row, n))
        assert result.answer == table[row]
        assert result.observation.input_reads == n


@pytest.mark.medium
def test_balance_matches_the_every_width_sweep() -> None:
    """Per table, 2..4 inputs: no width in 1..flat span beats the balanced drawing.

    The retired balance visited the widths where a decision flips; this
    visits every width (``_drawn_at`` per width).
    """
    from esolangs.generation.grid import grid_width
    from esolangs.languages.circuit_diagram.generator.balance import _drawn_at

    _check_layout_admission()
    rng = random.Random(2)
    for n in (2, 3, 4):
        for _ in range(8):
            table = format(rng.getrandbits(1 << n), f"0{1 << n}b")
            flat = boolean._circuit_diagram_at(table, None)
            best = min(
                (_drawn_at(table, flat, w) for w in range(1, grid_width(flat))),
                key=balance_score,
                default=flat,
            )
            balanced = esolangs.generate("Circuit Diagram", table, balance=True).source
            assert balance_score(balanced) <= min(
                balance_score(best), balance_score(flat)
            ), table


@pytest.mark.parametrize(("inputs", "column", "negated"), [(8, 0, 0), (9, 8, 1)])
def test_a_single_input_table_past_the_competing_floor_builds(
    inputs: int, column: int, negated: int
) -> None:
    """One essential input has no H term to wire; the pool draws it."""

    table = "".join(
        str((row >> (inputs - 1 - column) & 1) ^ negated) for row in range(1 << inputs)
    )
    program = esolangs.generate("Circuit Diagram", table).source
    assert _evaluate("Circuit Diagram", program, inputs=inputs) == table


@pytest.mark.parametrize("n", [1, 3, 4, 6, 7, 8, 12])
def test_constants_read_first_and_leave_the_next_record(n) -> None:
    from esolangs.languages.circuit_diagram.interpreter import run

    rows = range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1)
    for bit in "01":
        for options in ({}, {"width": 1}, {"balance": True}):
            program = esolangs.generate(
                "Circuit Diagram", bit * (1 << n), **options
            ).source
            if not options:
                assert len(program) == 2 * n + 3
            for row in rows:
                io = ReadFirstIO(format(row, f"0{n}b") + "Q", expected=n)
                run(program.splitlines(), io)
                assert io.getvalue() == bit
                assert io.reads == n
                assert io.input_char() == ord("Q")


def test_three_input_corpus_size() -> None:
    assert three_input_corpus_size("Circuit Diagram") == 144382


def _check_complemented_projection_inverts_a_bare_input_rail() -> None:
    from esolangs.languages.circuit_diagram.tests import (
        test_boolean_circuit_diagram_pool as pool,
    )

    model = boolean._circuit_diagram_model("01", None, invert=True)
    pool._execute("10", model.render(), (0, 1))


def test_complemented_constant_fold() -> None:

    for bit in "01":
        for limit in (None, 1):
            table = bit * 8
            program = boolean._circuit_diagram_model(table, limit, invert=True).render()
            assert (
                _evaluate("Circuit Diagram", program, inputs=3)
                == ("1" if bit == "0" else "0") * 8
            )


def test_canonical_classifiers_drive_native_output(monkeypatch) -> None:
    from esolangs.generation.algebraic import parity_bias
    from esolangs.generation.lookup import constant_output
    from esolangs.languages.circuit_diagram.generator import balance

    for owner, name, table, query in (
        (boolean, "constant_output", "00", constant_output),
        (balance, "parity_bias", "0110", parity_bias),
    ):
        assert getattr(owner, name) is query

        def broken(table, query=query):
            value = query(table)
            assert value is not None
            return str(1 - int(value)) if isinstance(value, str) else 1 - value

        with monkeypatch.context() as fault:
            fault.setattr(owner, name, broken)
            program = esolangs.generate("Circuit Diagram", table)
        n = len(table).bit_length() - 1
        result = esolangs.run(
            "Circuit Diagram",
            program,
            stdin="0" * n,
            limits=esolangs.ExecutionLimits(max_steps=100),
        ).unwrap()
        assert (result.output, result.input_position, result.input_past_end) == (
            "1",
            n,
            0,
        )
        assert result.output != table[0]

    # At equal area the shared layout is never the longer on the ties found
    # (41, n=4..8), so price the shared layout out to run the other side.
    from esolangs.languages.circuit_diagram.generator import source_size

    table = "0101010111110100"
    shipped = esolangs.generate("Circuit Diagram", table)
    with monkeypatch.context() as priced:
        priced.setattr(source_size, "layout_source_size", lambda _: 10**9)
        other = esolangs.generate("Circuit Diagram", table)
    assert (len(shipped.source), len(other.source)) == (867, 1020)
    assert _evaluate("Circuit Diagram", other, inputs=4) == table
