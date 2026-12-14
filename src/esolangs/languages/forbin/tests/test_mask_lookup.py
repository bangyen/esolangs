"""Certificate cutoffs, native suffix selection and the register's size price."""

import pytest

from esolangs.generation.projection import input_weights
from esolangs.languages.forbin.generator import _mask_program, forbin, mask_inputs
from esolangs.languages.forbin.interpreter import _Machine, _prepare_source
from esolangs.languages.forbin.proof_formulas import name_sum, workspace_terms
from esolangs.languages.forbin.tests.formulas import packed_price
from esolangs.languages.forbin.tests.resource_witnesses import resource_tables, tag_cut
from tests.support.event_io import ReadFirstIO
from tests.support.generator_support import measure_run


def test_literal_competitors_at_finite_tag_cuts() -> None:
    for n in range(16, 129):
        k = mask_inputs(n)
        height, pairs, tag, regions = tag_cut(n, k)
        count, alphabet, pieces = 1 << pairs, 1 << tag, 1 << regions
        kept = count - count // pieces
        charged = (
            90 * kept
            - 14 * (pieces - 1)
            + 3 * name_sum(kept)
            + 2 * (count // alphabet) * name_sum((pieces - 1) * alphabet // pieces)
        )
        target = packed_price(n, k)
        assert charged >= target
        if height <= 7:
            assert 2 * (1 << height) * kept >= target


@pytest.mark.medium
@pytest.mark.parametrize("n", [6, 8, 10, 16])
def test_mask_maximum_runs(n: int) -> None:
    table, _ = resource_tables(n)
    program = forbin(table)
    assert len(program) == packed_price(n, mask_inputs(n))
    k = mask_inputs(n)
    high = (n - k) // 2
    rows = (
        [(1 << k) - 1]
        + [(1 << (n - high + i)) + (1 << k) - 1 for i in range(high)]
        + [0, table.index("1"), len(table) - 1]
    )
    image = _prepare_source(program)
    peak = commands = 0
    for row in rows:
        io = ReadFirstIO(f"{row:0{n}b}!", expected=n)
        machine = _Machine(image, io)
        steps, written = measure_run(machine, limit=3 * n)
        assert machine.halted
        assert io.getvalue() == table[row]
        assert io.input_char() == ord("!")
        peak = max(peak, written.bits)
        commands = max(commands, steps)
    assert peak == workspace_terms(n, program)["W"]
    assert commands == 3 + 5 * (k - 1) + 2 * high


@pytest.mark.parametrize("k", [3, 4, 5, 6])
def test_sparse_wide_masks_execute(k: int) -> None:
    n = 10
    table = "".join(str((i * (i + 17)).bit_count() & 1) for i in range(1 << n))
    weights, projected = input_weights(table, n)
    program = _mask_program(weights, projected, k)
    image = _prepare_source(program)
    for row in (0, table.index("1"), 341, 682, 1023):
        io = ReadFirstIO(f"{row:010b}!", expected=n)
        vm = _Machine(image, io)
        while not vm.halted:
            vm.step()
        assert io.getvalue() == table[row]
        assert io.input_char() == ord("!")
