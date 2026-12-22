"""Native witnesses for the public layout race."""

from random import Random

import pytest

from esolangs.languages.nandypants._banks import bank_shape
from esolangs.languages.nandypants.generator import nandypants
from esolangs.languages.nandypants.interpreter import _Machine, _parse
from esolangs.languages.nandypants.tests.resource_witnesses import resource_tables
from esolangs.runtime.io import ScriptedIO


@pytest.mark.medium
@pytest.mark.parametrize("n", [5, 6, 7, 8, 10, 14, 16])
def test_public_witnesses_answer(n: int) -> None:
    selector, _, suffix = bank_shape(n)
    last = (1 << n) - 1
    slow_row = (1 << n) - (1 << (n - selector)) + (1 << suffix) - 1
    for table, row in zip(resource_tables(n), (0, slow_row, last), strict=True):
        source = nandypants(table)
        stream = ScriptedIO(f"{row:0{n}b}")
        machine = _Machine(source, stream)
        while not machine.halted:
            machine.step()
        assert stream.getvalue() == table[row]
        assert stream.progress() == n


def test_pruned_word_labels() -> None:
    rng = Random(1847)
    table = "".join(f"{rng.randrange(12):04b}" for _ in range(64))
    source = nandypants(table)
    assert "}" in source
    image = (source, _parse(source))
    for row, bit in enumerate(table):
        stream = ScriptedIO(f"{row:08b}")
        machine = _Machine(image, stream)
        while not machine.halted:
            machine.step()
        assert stream.getvalue() == bit
        assert stream.progress() == 8


def test_projected_banks_consume_ignored_bytes_in_order() -> None:
    inner = resource_tables(5)[0]
    # Drop a leading, an interior and a trailing byte in one program.
    table = "".join(
        inner[int(bits[1:3] + bits[4:7], 2)]
        for bits in (f"{i:08b}" for i in range(256))
    )
    source = nandypants(table)
    assert len(source) == len(nandypants(inner)) + 24
    image = (source, _parse(source))
    for row, bit in enumerate(table):
        stream = ScriptedIO(f"{row:08b}" + "Q")
        machine = _Machine(image, stream)
        while not machine.halted:
            machine.step()
        assert stream.getvalue() == bit
        assert stream.input_char() == ord("Q")
