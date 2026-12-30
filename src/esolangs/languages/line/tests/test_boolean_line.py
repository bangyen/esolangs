"""Line's generated drawings, read back from their pixels."""

import random
from dataclasses import replace
from itertools import product
from unittest.mock import patch

import pytest

import esolangs
from esolangs.generation.projection import InputProjection, WeightedLookup
from esolangs.generation.requests import TruthTable, project_inputs
from esolangs.languages.line.generator import _smallest, line, tape, tape_lookups
from esolangs.languages.line.generator.layout import Node, chain
from esolangs.languages.line.generator.render import CanvasPlan
from esolangs.languages.line.generator.tape import (
    least_height,
    one_row,
    tape_graph,
    tape_plan,
)
from esolangs.languages.line.generator.tree import tree_graph, tree_plan
from esolangs.languages.line.generator.walk import state_walk
from esolangs.languages.line.interpreter.extract import extract_mask
from esolangs.languages.line.interpreter.mask import from_grey
from esolangs.languages.line.interpreter.simulate import (
    IO,
    _drive,
    _Frame,
    _freeze_node,
    _freeze_program,
    compile_program,
)
from esolangs.raster import Raster
from tests.support.evaluation import _evaluate
from tests.support.paths import ROOT

from .workspace_checks import check_accounting_line

type Frames = tuple[_Frame, ...]


def _read(plan: CanvasPlan, unit: int) -> Frames:
    """The program the interpreter takes from the drawing's pixels."""
    mask = from_grey(plan().pixels)
    return _freeze_program(compile_program(extract_mask(mask, scale=1, unit=unit)))


def _answer(frames: Frames, bits: str) -> str:
    """What one row prints, once every input is read."""
    inputs = iter(map(int, bits))
    out: list[int] = []
    _drive(frames, IO(read=lambda: next(inputs), write=out.append))
    assert next(inputs, None) is None
    return "".join(map(str, out))


def _check(plan: CanvasPlan, node: Node, table: str, unit: int = 20) -> None:
    """The pixels and the nodes behind them answer every row."""
    n = len(table).bit_length() - 1
    for frames in (_read(plan, unit), _freeze_node(node)):
        for row, right in enumerate(table):
            assert _answer(frames, f"{row:0{n}b}") == right, (table, row)


def _lift(core: str, n: int, kept: tuple[int, ...]) -> InputProjection:
    """``core`` over the ``kept`` inputs of ``n``."""
    return InputProjection(n, kept, core)


def _table(projection: InputProjection) -> str:
    n, kept, core = projection
    rows = (f"{row:0{n}b}" for row in range(1 << n))
    return "".join(core[int("0" + "".join(bits[i] for i in kept), 2)] for bits in rows)


def _random(seed: int, n: int) -> str:
    return format(random.Random(seed).getrandbits(1 << n), f"0{1 << n}b")


def test_the_example_is_the_tree_pixel_for_pixel() -> None:
    """The committed picture is the base drawing, which nothing here may move."""
    path = ROOT / "src/esolangs/languages/line/line.png"
    committed = Raster.from_png(path.read_bytes())
    projection = project_inputs(TruthTable("0001"))
    drawn = tree_plan(tree_graph(projection), 20)()
    assert committed.dimensions == (drawn.width, drawn.height) == (219, 167)
    rows = tuple(tuple((grey,) * 3 for grey in row) for row in drawn.pixels)
    for balance in (False, True):
        assert esolangs.generate("Line", "0001", balance=balance).source == committed
    assert committed == Raster(rows)


@pytest.mark.medium
@pytest.mark.parametrize("unit", [8, 20])
def test_the_tree_answers_every_row(unit: int) -> None:
    tables = ["".join(bits) for n in (1, 2) for bits in product("01", repeat=1 << n)]
    tables += [f"{at:08b}" for at in range(0, 256, 5)]
    tables += [_random(n, n) for n in (4, 5, 6)]
    for table in tables:
        projection = project_inputs(TruthTable(table))
        root = tree_graph(projection)
        _check(tree_plan(root, unit), root, table, unit)


@pytest.mark.medium
@pytest.mark.parametrize("kept", [(), (0, 1), (4, 5), (1, 3), (0, 2, 5)])
def test_every_drawing_reads_past_ignored_inputs(kept: tuple[int, ...]) -> None:
    core = {0: "1", 2: "0010", 3: "01101000"}[len(kept)]
    projection = _lift(core, 6, kept)
    table = _table(projection)
    root = tree_graph(projection)
    _check(tree_plan(root, 20), root, table)
    for lookup in tape_lookups(projection):
        plan = tape_plan(lookup, projection, least_height(20, gaps=lookup.gaps), 20)
        _check(plan, tape_graph(lookup, projection), table)
    if kept:
        for tall in (0, 5):
            walk = state_walk(projection, 20, 1 << 40, tall)
            assert walk is not None
            _check(*walk, table)


def test_a_constant_reads_its_inputs_and_prints() -> None:
    for bit, n in product("01", (1, 3, 6)):
        root = tree_graph(project_inputs(TruthTable(bit * (1 << n))))
        assert root == chain(*"i" * n, ">", *"+" * int(bit), "o")
        assert _evaluate("Line", line(bit * (1 << n)), inputs=n) == bit * (1 << n)


def test_a_dense_lookup_answers_every_row() -> None:
    table = _random(5, 8)
    projection = project_inputs(TruthTable(table))
    # The rest go by signed sums, a cell each.
    lookups = list(tape_lookups(projection))[:2]
    assert [lookup.paired for lookup in lookups] == [False, True]
    # Each again with a run of its address counted by doubling.
    lookups += [twice for lookup in lookups if (twice := tape.doubling(lookup))]
    assert len(lookups) == 4
    for lookup in lookups:
        height = least_height(8, paired=lookup.paired, doubled=lookup.doubled)
        frames = _read(tape_plan(lookup, projection, height, 8), 8)
        assert "".join(_answer(frames, f"{row:08b}") for row in range(256)) == table
    # Positive control: one more in the table's strand, a wrong row.
    longest = max(range(len(frames)), key=lambda at: len(frames[at].ops))
    ops = list(frames[longest].ops)
    at = next(i for i, (op, _) in enumerate(ops) if op == "+")
    ops[at] = "+", ops[at][1] + 1
    broken = list(frames)
    broken[longest] = replace(frames[longest], ops=tuple(ops))
    assert any(
        _answer(tuple(broken), f"{row:08b}") != right for row, right in enumerate(table)
    )


def test_zero_runs_are_walked_by_one_count() -> None:
    table = _random(7, 6)
    projection = project_inputs(TruthTable(table))
    lookup = next(lookup for lookup in tape_lookups(projection) if lookup.gaps)
    # A unit a row, and one for the end.
    assert sum(lookup.cells) + len(lookup.cells) <= len(table) + 1
    height = tape.tall(lookup, 20)
    _check(
        tape_plan(lookup, projection, height, 20), tape_graph(lookup, projection), table
    )
    # Positive control: the runs written first to last, a wrong row.
    forward = "".join("+" * cell + "<" for cell in lookup.cells)
    with patch.object(tape, "_gap_cells", lambda _: forward):
        frames = _read(tape_plan(lookup, projection, height, 20), 20)
    assert any(_answer(frames, f"{row:06b}") != bit for row, bit in enumerate(table))
    # The walk's steps grow as the square of the rows: past the cap, no lookup.
    assert tape.gaps(WeightedLookup((1,), "01" * 2048)) is None


def test_the_step_gate_keeps_a_long_walk_out_of_the_race() -> None:
    """Past ``_STEPS`` the zero runs are neither raced nor picked."""
    # Eleven inputs, a one every third row up to 1,600: the walk takes 4,010,792 steps.
    table = "".join("1" if row % 3 == 0 and row < 1600 else "0" for row in range(2048))
    projection = project_inputs(TruthTable(table))
    assert len(projection.kept) == 11
    assert tape._walked(table) > tape._STEPS
    assert not any(lookup.gaps for lookup in tape_lookups(projection))
    assert not getattr(_smallest(projection, 20)[1], "gaps", False)
    # Positive controls: the gate lifted, the same table offers its zero runs ...
    with patch.object(tape, "_STEPS", tape._walked(table)):
        assert any(lookup.gaps for lookup in tape_lookups(projection))
    # ... and random n=8 1847, under it, is drawn as them.
    random_8 = project_inputs(TruthTable(_random(1847, 8)))
    assert getattr(_smallest(random_8, 20)[1], "gaps", False)


@pytest.mark.parametrize("unit", [8, 20])
@pytest.mark.parametrize("weights", [(1, 1, 1), (2, 1, 1), (2, -1, -1), (-1, 3, -2)])
def test_weights_of_either_sign_move_to_their_sum(
    weights: tuple[int, ...], unit: int
) -> None:
    """The cells run from the least sum to the greatest."""
    low = sum(weight for weight in weights if weight < 0)
    cells = "0110100110"[: sum(map(abs, weights)) + 1]
    lookup, kept = one_row(WeightedLookup(weights, cells)), (0, 2, 3)
    core = "".join(
        cells[sum(w * b for w, b in zip(weights, bits, strict=True)) - low]
        for bits in product((0, 1), repeat=3)
    )
    projection = _lift(core, 5, kept)
    plan = tape_plan(lookup, projection, least_height(unit), unit)
    _check(plan, tape_graph(lookup, projection), _table(projection), unit)


@pytest.mark.parametrize(
    ("core", "extra", "unit"),
    # A corner three columns from its neighbour's tip was read as a branch, and
    # three lines three rows apart carried a probe past the corner.
    [("1111", 25, 20), (_random(16, 8), 0, 8)],
)
def test_facing_corners_keep_clear(core: str, extra: int, unit: int) -> None:
    n = len(core).bit_length() - 1
    projection = _lift(core, n, tuple(range(n)))
    placed = next(iter(tape_lookups(projection)))
    assert _read(tape_plan(placed, projection, least_height(unit) + extra, unit), unit)


@pytest.mark.parametrize(
    "rule",
    [
        lambda row: row & row >> 1 > 0,
        lambda row: row.bit_count() > 6,
        lambda row: row.bit_count() & 1,
    ],
)
def test_twelve_inputs_answer_by_sum_or_by_state(rule) -> None:
    """The lookup by place value takes over 3,000,000 pixels."""
    table = "".join(str(int(rule(row))) for row in range(1 << 12))
    sides = []
    for balance in (False, True):
        artifact = esolangs.generate("Line", table, balance=balance)
        width, height = artifact.source.dimensions
        sides.append(max(width, height))
        assert balance or width * height < 230_000
        for row in (0, 5, 0b11, 0b101010101010, 0b111111000000, 4094, 4095):
            bits = [row >> (11 - i) & 1 for i in range(12)]
            assert artifact.evaluate(bits).answer == table[row]
    assert sides[1] < sides[0]


@pytest.mark.medium
def test_balance_is_never_longer_on_its_longer_side() -> None:
    for n in range(1, 7):
        for seed in range(6):
            table = _random(seed, n)
            square = line(table, balance=True)
            assert max(square.dimensions) <= max(line(table).dimensions)
            assert _evaluate("Line", Raster(square.rows), inputs=n) == table


@pytest.mark.medium
@pytest.mark.parametrize("unit", [8, 20])
@pytest.mark.parametrize("scale", [1, 2])
def test_a_generated_unit_survives_plain_png(unit: int, scale: int) -> None:
    table = "01000110"
    for balance in (False, True):
        image = line(table, unit=unit, scale=scale, balance=balance)
        grey = [
            [pixel[0] for pixel in row] for row in Raster.from_png(image.to_png()).rows
        ]
        mask = from_grey([bytearray(row) for row in grey])
        frames = _freeze_program(compile_program(extract_mask(mask, unit=unit)))
        assert "".join(_answer(frames, f"{row:03b}") for row in range(8)) == table


@pytest.mark.parametrize("unit", [6, 9, True, 8.0])
def test_an_unreadable_unit_is_refused(unit: int) -> None:
    with pytest.raises(ValueError, match="Line unit"):
        line("0110", unit=unit)


@pytest.mark.medium
def test_the_accounting_matches_the_oracle() -> None:
    check_accounting_line()


@pytest.mark.parametrize("seed", range(6))
def test_a_table_cut_anywhere_draws_the_same_program(seed: int) -> None:
    """The planner only picks among these cuts, so it cannot change an answer."""
    rng, table = random.Random(seed), _random(seed, 7)
    projection = project_inputs(TruthTable(table))

    def cuts(
        cells: str, height: int, unit: int, *, down: bool, **_limit: float
    ) -> list[tuple[str, int]]:
        most = (height - 2 * tape._straight(unit)) // unit
        strands, at = [], 0
        while at < len(cells) or down != (len(strands) % 2 == 1):
            length = rng.randint(1, most)
            free = height - 2 * tape._straight(unit) - length * unit
            strands.append((cells[at : at + length], rng.randint(0, free)))
            at += length
        return strands

    lookups = list(tape_lookups(projection))[:2]
    assert [lookup.paired for lookup in lookups] == [False, True]
    for lookup in lookups:
        height = least_height(20, paired=lookup.paired) + rng.randrange(20)
        with patch.object(tape, "_packed", cuts):
            plan = tape_plan(lookup, projection, height, 20)
        _check(plan, tape_graph(lookup, projection), table)
