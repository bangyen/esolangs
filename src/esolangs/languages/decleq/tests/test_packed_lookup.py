"""Attainment across decimal address widths and projected input reads."""

import pytest

from esolangs.languages.decleq.generator import decleq
from esolangs.languages.decleq.interpreter import _Machine
from esolangs.languages.decleq.lookup import Lookup
from esolangs.languages.decleq.tests.resource_witnesses import _size_witness
from esolangs.runtime.io import ScriptedIO
from tests.support.generator_support import measure_run


@pytest.mark.medium
def test_ignored_input_in_packed_lookup() -> None:
    witness = _size_witness(8)
    table = "".join(witness[((i >> 4) << 3) + (i % 8)] for i in range(512))
    source = decleq(table)
    assert source.startswith(("0 0 50 0 0 ", "0 0 268 0 0 "))
    peak = 0
    for row in range(0, len(table), 8):
        io = ScriptedIO(f"{row:09b}Q")
        machine = _Machine(source, io)
        commands, written = measure_run(machine, limit=546)
        assert machine.halted
        assert commands <= 546
        assert io.getvalue() == table[row]
        assert io.input_char() == ord("Q")
        peak = max(peak, written.bits)

    # With one word, the first guard runs only after the fetch.
    n = 65
    table = "1111011111110111"
    source = Lookup(n, range(4)).emit(table)
    io = ScriptedIO("0" * n)
    machine = _Machine(source, io)
    _, written = measure_run(machine, limit=128)
    assert machine.halted
    assert io.getvalue() == table[0]
