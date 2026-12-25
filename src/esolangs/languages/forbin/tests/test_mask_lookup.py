"""The suffix masks and the loop that counts down to one."""

import random

import pytest

from esolangs.generation.projection import input_weights
from esolangs.languages.forbin.generator import _mask_program, mask_inputs
from esolangs.languages.forbin.interpreter import _Machine, _prepare_source
from tests.support.event_io import ReadFirstIO
from tests.support.generator_support import measure_run


@pytest.mark.medium
@pytest.mark.parametrize("n", [3, 6, 8, 10, 12])
def test_random_rows_answer(n: int) -> None:
    table = f"{random.Random(n).getrandbits(1 << n):0{1 << n}b}"
    program = _mask_program(*input_weights(table, n), mask_inputs(n))
    rows = [0, table.index("1"), len(table) - 1, *(1 << at for at in range(n))]
    image = _prepare_source(program)
    for row in rows:
        io = ReadFirstIO(f"{row:0{n}b}!", expected=n)
        machine = _Machine(image, io)
        measure_run(machine, limit=(1 << n) + 10)
        assert machine.halted
        assert io.getvalue() == table[row]
        assert io.input_char() == ord("!")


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
