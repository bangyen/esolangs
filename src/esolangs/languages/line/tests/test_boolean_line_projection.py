"""Native raster controls for compact Line input storage."""

import random

import pytest

from esolangs.generation.helpers import permute_truth_table
from esolangs.generation.requests import TruthTable, project_inputs
from esolangs.languages.line.generator import (
    _BOOLEAN_UNIT,
    _projected_booleans,
    _raster,
    _smallest_tree,
    line,
)
from esolangs.languages.line.generator.layout import Node
from esolangs.languages.line.interpreter import _Machine
from esolangs.raster import Raster
from esolangs.runtime.io import ScriptedIO
from tests.support.generator_support import measure_run


def projected_boolean(truth_table: str, *, reverse: bool = False) -> Node | None:
    """Store only essential inputs, overwriting the next kept slot for ignores."""
    return next(
        _projected_booleans(project_inputs(TruthTable(truth_table)), (reverse,)), None
    )


def tree_line(table: str) -> Raster:
    """The smallest tree or fold, whether or not the lookup beats it."""
    return _raster(*_smallest_tree(TruthTable(table), _BOOLEAN_UNIT))


def _lift(core, n, kept):
    return "".join(
        core[
            sum(
                ((row >> (n - 1 - at)) & 1) << (len(kept) - 1 - i)
                for i, at in enumerate(kept)
            )
        ]
        for row in range(1 << n)
    )


def _execute(table, image, rows, trace=None):
    n = len(table).bit_length() - 1
    bound = n + 1 + (3 * n - 2).bit_length() + (n - 1).bit_length()
    bound += (2 * n - 1).bit_length() + sum(
        max(1, c.bit_length()) + 1 for c in range(n)
    )
    vm = _Machine(image, ScriptedIO(""))
    peak = 0
    for row in rows:
        vm.cursor = (0, 0, 0)
        vm.tape.clear()
        vm.io = ScriptedIO(" ".join(f"{row:0{n}b}"))
        commands, written = measure_run(vm, limit=5 * n)
        assert vm.halted
        assert vm.io.getvalue() == table[row]
        if trace is not None:
            trace.append(vm.io.getvalue())
        assert vm.io.progress() == 2 * n - 1
        assert commands <= 5 * n
        assert written.bits <= bound
        peak = max(peak, commands)
    return peak


@pytest.mark.medium
@pytest.mark.parametrize("kept", [(0, 1, 2), (1, 2, 3), (3, 4, 5), (0, 2, 5)])
@pytest.mark.parametrize("balanced", [False, True])
def test_every_row_with_leading_middle_trailing_and_scattered_ignores(
    kept, balanced
) -> None:
    table = _lift("00010111", 6, kept)
    from esolangs.languages.line.tests.inline_support import (
        _native,
        check_inline_readers,
    )

    if balanced:
        # The lookup wins some of these, past the trees' command bound.
        _native(table, balanced=True)
    else:
        _execute(table, tree_line(table), range(64))
    if kept == (0, 1, 2):
        check_inline_readers(balanced=balanced)


@pytest.mark.medium
@pytest.mark.parametrize("value", ["0", "1"])
def test_constant_loader_keeps_a_fresh_output_cell(value) -> None:
    table = value * 64
    _execute(table, line(table), range(64))


@pytest.mark.medium
@pytest.mark.parametrize("kept", [(6, 7, 8, 9), (12, 13, 14, 15), (0, 5, 10, 15)])
@pytest.mark.parametrize("seed", [73041, 73042, 73043])
def test_cap_projection_covers_every_kept_row_and_both_ignored_fills(
    seed, kept
) -> None:
    rng = random.Random(seed)
    core = "".join(str(rng.randrange(2)) for _ in range(16))
    table = _lift(core, 16, kept)
    rows = []
    ignored_mask = sum(1 << (15 - at) for at in range(16) if at not in kept)
    for row in range(16):
        mapped = sum(((row >> (3 - i)) & 1) << (15 - at) for i, at in enumerate(kept))
        rows.extend((mapped, mapped | ignored_mask))
    _execute(table, tree_line(table), rows)


def test_projection_leaves_fully_essential_trees_to_existing_constructors() -> None:
    assert projected_boolean("0110") is None


@pytest.mark.medium
def test_compact_loader_admits_a_shared_return_within_the_original_input_budget() -> (
    None
):
    from esolangs.languages.line.generator.forward import streaming_canvas
    from esolangs.languages.line.generator.layout import _has_goto

    rng = random.Random(73041)
    residual = "".join(str(rng.randrange(2)) for _ in range(64))
    core = residual * 3 + "0" * 64
    table = _lift(core, 16, tuple(range(8, 16)))
    fold = streaming_canvas(table, 1720 * 10240 + 1)
    assert fold is not None
    node, plan = fold
    assert _has_goto(node)
    width, height = line(table).dimensions
    assert width * height < plan.area
    _execute(
        table,
        _raster(node, plan),
        [row | fill for row in range(256) for fill in (0, 255 << 8)],
    )


@pytest.mark.medium
def test_stem_drains_preserve_the_ignored_final_read() -> None:
    from tests.support.witness_tables import dense

    table = "".join(bit * 2 for bit in dense(7))
    image = tree_line(table)
    width, height = image.dimensions
    assert width * height == 2218 * 1686
    _execute(table, image, range(256))


@pytest.mark.medium
def test_multiple_returns_reduce_mixed_residual_area() -> None:
    from esolangs.languages.line.generator.forward import streaming_canvas

    rng = random.Random(15)
    a = "".join(rng.choice("01") for _ in range(64))
    b, c = ["".join(rng.choice("01") for _ in range(16)) * 4 for _ in range(2)]
    core = permute_truth_table(a * 4 + a + b + a + c, (1, 0, *range(2, 9)))
    table = _lift(core, 16, tuple(range(7, 16)))
    fold = streaming_canvas(table, 47454400)
    assert fold is not None
    node, plan = fold
    image = _raster(node, plan)

    def returns(node):
        if node is None:
            return 0
        if node.goto is not None:
            return 1
        if node.op == "?":
            return returns(node.zero) + returns(node.nonzero)
        return returns(node.next)

    assert returns(node) == 35
    assert len(image.rows) * len(image.rows[0]) == 23496000 < 47454400 < 4031899200
    rows = [row | fill for row in range(512) for fill in (0, 127 << 9)]
    assert _execute(table, image, rows) == 32
    # The packed inline tree is smaller here: 8,128,155 pixels.
    width, height = tree_line(table).dimensions
    assert width * height == 2985 * 2713


def test_constants_read_every_input_before_printing(subtests: pytest.Subtests) -> None:
    for bit in "01":
        for n in [1, 3, 6, 12]:
            with subtests.test(bit=bit, n=n):
                image = line(bit * (1 << n))
                if n == 8:
                    assert len(image.rows) * len(image.rows[0]) == (
                        97_600 if bit == "0" else 132_000
                    )
                image = Raster.from_png(image.to_png())
                for row in sorted({0, (1 << n) // 3, (1 << n) - 1}):
                    io = ScriptedIO(" ".join(f"{row:0{n}b}") + " 9")
                    machine = _Machine(image, io)
                    commands = 0
                    while not machine.halted and commands < 5 * n:
                        machine.step()
                        commands += 1
                    assert machine.halted
                    assert io.getvalue() == bit
                    assert io.input_token() == "9"
                    assert commands == n + 3 + int(bit)
