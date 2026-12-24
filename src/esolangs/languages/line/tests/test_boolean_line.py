"""Tests for the Line Boolean generator: render -> extract -> simulate round-trips."""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from pathlib import Path

import pytest

import esolangs
from esolangs import run
from esolangs.languages.line.generator import _raster, line_boolean
from esolangs.languages.line.generator.layout import Node
from esolangs.languages.line.generator.render import _UNIT, Canvas, render
from esolangs.languages.line.generator.small_tree import small_tree_plan
from esolangs.languages.line.generator.tree_layout import tree_extents
from esolangs.languages.line.generator.walk import walk_plans
from esolangs.languages.line.interpreter.extract import extract
from esolangs.languages.line.interpreter.simulate import (
    IO,
    compile_program,
    run_compiled,
)
from esolangs.raster import Raster, png
from tests.support.evaluation import _evaluate
from tests.support.witness_tables import row_bits


def _forks(node: Node | None) -> int:
    """Count the ``?`` tests in a generated (loop-free) tree."""
    if node is None:
        return 0
    if node.op == "?":
        return 1 + _forks(node.zero) + _forks(node.nonzero)
    return _forks(node.next)


def _io(inputs: list[int]) -> tuple[IO, list[int]]:
    outputs: list[int] = []
    values: Iterator[int] = iter(inputs)
    return IO(read=values.__next__, write=outputs.append), outputs


def small_tree_canvas(
    root: Node, *, compact: bool = True, tight: bool = True, unit: int = _UNIT
) -> Canvas:
    """Draw a compact tree at its measured dimensions."""
    return small_tree_plan(root, compact=compact, tight=tight, unit=unit)()


def _check_truth_table(
    truth_table: str, n: int, tmp_path: Path, rows: Iterable[int] | None = None
) -> None:
    path = str(tmp_path / "bool.png")
    render(line_boolean(truth_table), acyclic=True).save(path)
    program = compile_program(extract(path))
    for combo in range(2**n) if rows is None else rows:
        bits = row_bits(combo, n)
        io, outputs = _io(bits)
        run_compiled(program, io=io)
        assert outputs == [int(truth_table[combo])], (
            f"inputs={bits} expected {truth_table[combo]} got {outputs}"
        )


def _complement(table: str) -> str:
    """The table with every output flipped -- the same tree, other leaves."""
    return table.translate(str.maketrans("01", "10"))


def _topology(node: Node | None) -> str:
    """The fork skeleton of a pruned tree, with straight runs collapsed."""
    if node is None:
        return "."
    if node.op == "?":
        return f"?({_topology(node.zero)},{_topology(node.nonzero)})"
    return _topology(node.next) if node.next is not None else "L"


def _topology_representatives(n: int) -> list[str]:
    """One table per distinct fork topology over all ``2**2**n`` tables."""
    seen: dict[str, str] = {}
    for encoded in range(1 << (1 << n)):
        table = format(encoded, f"0{1 << n}b")
        seen.setdefault(_topology(line_boolean(table)), table)
    return list(seen.values())


class TestLineBoolean:
    """Generated decision trees, end to end through render -> extract -> simulate."""

    @pytest.mark.parametrize(
        ("table", "n"),
        [
            # Identity on one input: output follows the single bit.
            pytest.param("01", 1, id="identity_n1"),
            # NOT on one input: output is the inverted bit.
            pytest.param("10", 1, id="not_n1"),
            # AND over two inputs.
            pytest.param("0001", 2, id="and_n2"),
            # XOR over two inputs.
            pytest.param("0110", 2, id="xor_n2"),
            # The regression case: a 3-deep tree with an inward-turning arm.
            pytest.param("00010111", 3, id="majority_n3"),
        ],
    )
    def test_truth_table(self, tmp_path: Path, table: str, n: int) -> None:
        _check_truth_table(table, n, tmp_path)

    @pytest.mark.slow  # 5.2s: 32 input combinations through the renderer
    def test_parity_n5(self, tmp_path: Path) -> None:
        """5-input parity, past the ceiling this generator used to document."""
        _check_truth_table("01101001100101101001011001101001", 5, tmp_path)

    @pytest.mark.slow  # 7s: all 256 rendered-tree executions
    def test_parity_n8(self, tmp_path: Path) -> None:
        """8-input parity reaches every leaf through the real PNG round trip."""
        _check_truth_table(
            "".join(str(bits.bit_count() % 2) for bits in range(2**8)),
            8,
            tmp_path,
        )

    # n=9 is sampled, and n=10 is gone.  Both used to sweep every input
    # combination, at 13.4s and 29.0s; measured against the n<=8 set they
    # covered not one further line of render, extract, lattice, mask, png or
    # simulate -- the tree is one recursive shape and n=8 already reaches
    # every leaf of it, so a wider arity re-runs the same code on a bigger
    # drawing.  What a ninth input does add is a carry the eighth does not:
    # the rows below are the ones where the arm sizing can go wrong -- every
    # single-bit index, both extremes, and both sides of each power-of-two
    # boundary -- so a mis-sized arm still fails here rather than only
    # showing up as a larger picture.
    #
    # Sampling the rows is not what makes this cheap, and the row list is
    # not a speed measure: at n=9 the run is 11.6s of `extract` against
    # 0.6s of execution, so the drawing is the cost and it is paid once
    # whatever the rows.  Dropping n=10 is the saving (29.0s); the rows are
    # chosen so the remaining arity still fails loudly rather than merely
    # rendering.
    @pytest.mark.slow  # 13s: one n=9 drawing, extracted once, at its boundary rows
    def test_parity_n9_on_boundary_rows(self, tmp_path: Path) -> None:
        """9-input parity is checked where an arm's size can go wrong."""
        n = 9
        rows = {0, 2**n - 1}
        rows.update(1 << i for i in range(n))
        for edge in (2**i for i in range(1, n)):
            rows.update({edge - 1, edge, edge + 1} & set(range(2**n)))
        _check_truth_table(
            "".join(str(bits.bit_count() % 2) for bits in range(2**n)),
            n,
            tmp_path,
            rows=sorted(rows),
        )

    def test_constants_test_nothing(self, tmp_path: Path) -> None:
        """The positive control: a constant reads its inputs and prints."""
        for table in ("0" * 8, "1" * 8):
            assert _forks(line_boolean(table)) == 0
            _check_truth_table(table, 3, tmp_path)
        canvas = render(line_boolean("0" * 16))
        assert len(canvas.pixels) * len(canvas.pixels[0]) < 100_000

    def test_only_dependent_levels_are_tested(self, tmp_path: Path) -> None:
        """A level whose halves agree is read but never tested."""
        assert _forks(line_boolean("00001111")) == 1  # the first input alone
        assert _forks(line_boolean("01010101")) == 1  # the last input alone
        assert _forks(line_boolean("00010011")) == 4  # the full tree has 7
        _check_truth_table("00010011", 3, tmp_path)
        _check_truth_table("01010101", 3, tmp_path)

    @pytest.mark.slow  # ~8s: one drawing per fork topology, both polarities
    def test_every_pruned_shape_survives(self, tmp_path: Path) -> None:
        """Every pruned shape survives render -> extract -> simulate."""
        representatives = _topology_representatives(3)
        assert len(representatives) == 26, (
            f"expected 26 fork topologies at n=3, found {len(representatives)}"
        )
        for table in representatives:
            _check_truth_table(table, 3, tmp_path)
            _check_truth_table(_complement(table), 3, tmp_path)


def test_line_generator_entry_points() -> None:
    from esolangs.languages.line.generator import balance
    from esolangs.languages.line.generator import line as generate

    source = generate("01", scale=2)
    assert _evaluate("Line", source, inputs=1) == "01"
    balanced = balance("01", generate("01"))
    assert balanced.rows == esolangs.generate("Line", "01", balance=True).source.rows
    assert _evaluate("Line", balanced.to_png(), inputs=1) == "01"


@pytest.mark.medium
def test_six_inputs_keep_the_rendered_layout() -> None:
    """Past the small-tree cut-off both entry points draw through ``render``."""

    table = "0110100110010110" * 4
    for balanced in (False, True):
        program = esolangs.generate("Line", table, balance=balanced).source
        assert _evaluate("Line", program.to_png(), inputs=6) == table


@pytest.mark.medium
def test_a_short_run_tree_turns_after_draining_a_trailing_ignore() -> None:
    """Short runs turn the beam after a leaf drains its trailing ignored reads.

    No shipped table reached this turn in the weekly deadcode scan (run
    49643099800) or in 240 random n=6..9 tables with trailing ignores: the
    packed stem-drained tree wins.  The plan is rendered directly.
    """
    import random

    from esolangs.generation.requests import TruthTable, project_inputs
    from esolangs.languages.line.generator import _inline_boolean, _raster, _tree_plan

    base = format(random.Random(1847).getrandbits(32), "032b")
    table = "".join(base[r >> 1] for r in range(64))  # input 5 ignored
    tree = _inline_boolean(project_inputs(TruthTable(table)))
    plan = _tree_plan(tree, small=False, unit=_UNIT, short_runs=True)
    assert _evaluate("Line", _raster(tree, plan).to_png(), inputs=6) == table


def test_packed_layout_refuses_a_loop_or_a_bare_fork() -> None:
    """A ``goto``, or a fork with no opcode before it, raises."""
    from esolangs.languages.line.generator.packed import packed_layouts

    fork = Node("?", zero=Node("o"))
    fork.nonzero = Node("+", goto=fork)
    with pytest.raises(ValueError, match="acyclic"):
        packed_layouts(Node("i", next=fork), _UNIT)
    bare = Node(
        "?", zero=Node("o"), nonzero=Node("?", zero=Node("o"), nonzero=Node("o"))
    )
    with pytest.raises(ValueError, match="opcode before every fork"):
        packed_layouts(Node("i", next=bare), _UNIT)


def test_forward_entry_lanes_land_two_units_per_lane() -> None:
    """Forward entries sit at ``base + 4 + 2 * lane`` past the base column.

    A stride of ``2 + lane`` instead draws a canvas of the same size with
    the same ink count whose programs still compute their table, so only
    the exact raster pins the stride.  The hash covers the pixels, not the
    PNG: deflate output differs between zlib builds (macOS 1.2.12 vs CI).
    """
    import hashlib

    from esolangs.languages.line.generator import _raster
    from esolangs.languages.line.generator.forward import streaming_canvas

    table = "1100001100110000111111001111001100111111000000110000001100111111"
    fold = streaming_canvas(table, 920 * 4360 + 1)
    assert fold is not None
    program = _raster(*fold)
    assert (len(program.rows[0]), len(program.rows)) == (920, 4360)
    pixels = bytes(c for row in program.rows for pixel in row for c in pixel)
    assert hashlib.sha256(pixels).hexdigest() == (
        "64e9d9d570ddb134dce6d5f3275ff5893cc21b8625fcda8ff42bbe6bcd3f13b1"
    )
    assert _evaluate("Line", program.to_png(), inputs=6) == table


@pytest.mark.medium
def test_line_extent_fast_path_preserves_merged_runs_and_shared_arms() -> None:
    leaf = Node("+", next=Node("+", next=Node("o")))
    for root in (leaf, Node("?", zero=leaf, nonzero=leaf), Node("?", zero=leaf)):
        compact = render(root, acyclic=True)
        top, bottom, left, right = tree_extents(root)[id(root)]
        assert (compact.width, compact.height) == (
            (right - left + 2) * 20,
            (bottom - top + 2) * 20,
        )
        legacy = render(root)
        assert render(root, acyclic=True, compact=False).pixels == legacy.pixels
        assert compact.width * compact.height <= legacy.width * legacy.height
        for value in (0, 1):
            sources = [
                Raster.from_png(png.write_grey(canvas.pixels))
                for canvas in (compact, legacy)
            ]
            assert (
                run("Line", sources[0], stdin=str(value)).unwrap().output
                == run("Line", sources[1], stdin=str(value)).unwrap().output
            )
    assert (
        run(
            "Line",
            Raster.from_png(png.write_grey(render(leaf, acyclic=True).pixels)),
            stdin="",
        )
        .unwrap()
        .output
        == "2"
    )
    leaf.goto = Node("o")
    with pytest.raises(ValueError, match="goto"):
        tree_extents(leaf)

    from .workspace_checks import check_accounting_line

    check_accounting_line()


@pytest.mark.medium
def test_tighter_spacing_executes_every_small_function(tmp_path: Path) -> None:
    total = 0
    path = str(tmp_path / "shorter-stems.png")
    for inputs in range(1, 4):
        for encoded in range(2 ** (2**inputs)):
            table = f"{encoded:0{2**inputs}b}"
            node = line_boolean(table)
            previous = small_tree_canvas(node, tight=False)
            canvas = small_tree_canvas(node)
            assert canvas.width * canvas.height <= previous.width * previous.height
            canvas.save(path)
            program = compile_program(extract(path))
            for row in range(2**inputs):
                io, output = _io(list(map(int, f"{row:0{inputs}b}")))
                run_compiled(program, io=io)
                assert output == [int(table[row])]
            if inputs == 3:
                total += canvas.width * canvas.height
    assert total == 56_395_972


@pytest.mark.medium
@pytest.mark.parametrize(
    "table",
    [
        "10",
        "1101110110001001",
        "0011011110011000101000011000100001011000011001001001011001111110",
    ],
)
def test_tighter_spacing_preserves_path_clearance(table: str, tmp_path: Path) -> None:
    """Uniform one-cell gaps joined separate corners in these trees."""
    inputs = len(table).bit_length() - 1
    node = line_boolean(table)
    previous = render(node, acyclic=True, tight=False)
    canvas = render(node, acyclic=True)
    assert canvas.width * canvas.height <= previous.width * previous.height
    path = str(tmp_path / "clearance.png")
    canvas.save(path)
    program = compile_program(extract(path))
    for row in range(len(table)):
        io, output = _io(list(map(int, f"{row:0{inputs}b}")))
        run_compiled(program, io=io)
        assert output == [int(table[row])]


@pytest.mark.medium
@pytest.mark.parametrize("table", ["00010111", "00010101", "00100110", "01000101"])
def test_shorter_stems_balance_keeps_the_area_ceiling(table: str) -> None:
    previous = [
        small_tree_canvas(line_boolean(table, reverse=reverse), compact=False)
        for reverse in (False, True)
    ]
    old = min(previous, key=lambda c: (abs(c.width - c.height), c.width * c.height))
    image = esolangs.generate("Line", table, balance=True).source
    assert len(image.rows[0]) * len(image.rows) <= old.width * old.height
    assert _evaluate("Line", image.to_png(), inputs=3) == table

    if table == "00010111":
        witness = "00011100"
        image = esolangs.generate("Line", witness, balance=True).source
        assert len(image.rows) * len(image.rows[0]) == 336 * 319
        assert _evaluate("Line", image.to_png(), inputs=3) == witness


@pytest.mark.medium
def test_tighter_lattice_balance_keeps_the_area_ceiling() -> None:
    table = "1000111001101001101110010100100000111010110111001001011010001001"
    previous = [
        render(
            line_boolean(table, reverse=reverse),
            acyclic=True,
            compact=compact,
            tight=False,
            unit=20,
        )
        for reverse in (False, True)
        for compact in (False, True)
    ]
    ceiling = min(
        previous,
        key=lambda canvas: (
            abs(canvas.width - canvas.height),
            canvas.width * canvas.height,
            canvas.width,
        ),
    )
    assert ceiling.width * ceiling.height == 14_160_000
    image = esolangs.generate("Line", table, balance=True).source
    assert len(image.rows) * len(image.rows[0]) <= ceiling.width * ceiling.height
    assert _evaluate("Line", image.to_png(), inputs=6) == table


@pytest.mark.medium
@pytest.mark.parametrize(
    ("table", "size"),
    [
        (
            "1000011001001001101000011011100100110111011111110100011111011101",
            (887, 878),
        ),
        (
            "0010000000000001001000000000000100100000000000010010000000000001",
            (645, 319),
        ),
    ],
)
def test_balanced_choice_scores_the_drawn_extent(
    table: str, size: tuple[int, int]
) -> None:
    """A balanced non-small tree is picked on its true width by height."""
    image = esolangs.generate("Line", table, balance=True).source
    assert (len(image.rows[0]), len(image.rows)) == size
    for row in (0, 5, 33, 63):
        stdin = "\n".join(f"{row:06b}") + "\n"
        assert run("Line", image, stdin=stdin).unwrap().output == table[row]


@pytest.mark.medium
@pytest.mark.parametrize("unit", [8, 20])
@pytest.mark.parametrize("scale", [1, 2])
def test_generated_unit_survives_plain_png(unit: int, scale: int) -> None:
    from esolangs.languages.line.generator import balance, line
    from esolangs.languages.line.interpreter.extract import extract_mask
    from esolangs.languages.line.interpreter.mask import from_grey
    from esolangs.raster.png import read_grey

    table = "01000110"
    default = line(table, unit=unit)
    for image in (default, balance(table, default, unit=unit)):
        source = image.upscaled(scale).to_png()
        program = compile_program(extract_mask(from_grey(read_grey(source)), unit=unit))
        for row in range(len(table)):
            io, output = _io(list(map(int, f"{row:03b}")))
            run_compiled(program, io=io)
            assert output == [int(table[row])]


def test_line_fast_path_avoids_subtree_walks(monkeypatch: pytest.MonkeyPatch) -> None:
    """Raster balancing renders the tree without revisiting a subtree."""
    import importlib

    from esolangs.languages.line.generator import line_boolean
    from esolangs.languages.line.generator.render import render

    module = importlib.import_module("esolangs.languages.line.generator.layout")

    def reject(*_args: object) -> None:
        raise AssertionError("tree renderer revisited a subtree")

    monkeypatch.setattr(module, "_has_goto", reject)
    monkeypatch.setattr(module, "_returns_to", reject)
    render(line_boolean("10010110"), acyclic=True)


@pytest.mark.medium
def test_balance_retains_a_more_balanced_shared_raster() -> None:
    """A shared return can improve both area and the old orientation's shape."""
    from esolangs.languages.line.generator import _raster, _tree_plan, balance, line

    residual = "0010" * 16
    table = residual * 3 + "0" * len(residual)
    program = line(table)
    tree = line_boolean(table)
    plain = Raster(_raster(tree, _tree_plan(tree, small=False, unit=20)).rows)
    balanced = balance(table, program)
    previous = balance(table, plain)
    h, w = len(balanced.rows), len(balanced.rows[0])
    old_h, old_w = len(previous.rows), len(previous.rows[0])
    assert abs(w - h) <= abs(old_w - old_h)
    assert w * h <= old_w * old_h
    assert _evaluate("Line", Raster(balanced.rows), inputs=8) == table


@pytest.mark.medium
def test_balance_still_races_the_trees(monkeypatch: pytest.MonkeyPatch) -> None:
    """AND's tally, 878 wide, beats the flipped lookup's 1,589 and the tree's 1,880."""
    from esolangs.languages.line import generator

    # The walk (527 wide) would win; this pins the race among the drawn tables.
    monkeypatch.setattr(generator, "walk_plans", lambda *_: ())
    table = "0" * 255 + "1"
    balanced = esolangs.generate("Line", table, balance=True).source
    assert balanced.dimensions == (878, 319)
    assert _evaluate("Line", balanced, inputs=8) == table


def test_a_state_machine_is_walked_where_smaller() -> None:
    """Two adjacent ones among 12 inputs; then behind inputs that change nothing."""
    table = "".join(str(int(row & row >> 1 > 0)) for row in range(1 << 12))
    for balance in (False, True):
        drawn = esolangs.generate("Line", table, balance=balance).source
        assert drawn.dimensions == ((670, 370) if balance else (732, 270))
    for lead, trail in ((0, 0), (2, 0), (0, 2), (1, 1)):
        n = 5 + lead + trail
        table = "".join(
            str(int(inner & inner >> 1 > 0))
            for row in range(1 << n)
            for inner in [row >> trail & 31]
        )
        plans = list(walk_plans(table, n, 20, 10**7))
        assert len(plans) == 4  # from either end, stepping either way
        for plan, node in plans:
            assert _evaluate("Line", _raster(node, plan), inputs=n) == table
            read_back = Raster(_raster(node, plan).rows)
            assert _evaluate("Line", read_back, inputs=n) == table


def test_two_numbers_are_read_in_step() -> None:
    """A shared bit of two 6-bit numbers needs one number's bits held."""
    for lead, trail in ((0, 0), (2, 0), (0, 2), (1, 1)):
        n = 6 + lead + trail
        table = "".join(
            str(int((row >> trail + 3) & (row >> trail) & 7 > 0))
            for row in range(1 << n)
        )
        for plan, node in walk_plans(table, n, 20, 10**7):
            read_back = Raster(_raster(node, plan).rows)
            assert _evaluate("Line", read_back, inputs=n) == table
    table = "".join(str(int((row >> 6) & row & 63 > 0)) for row in range(1 << 12))
    for balance in (False, True):
        drawn = esolangs.generate("Line", table, balance=balance).source
        assert drawn.dimensions == ((901, 406) if balance else (945, 286))
