"""Tests for the Caballo Boolean generator."""

import esolangs
from tests.support.analysis_support import assert_analysis_complement
from tests.support.event_io import ReadFirstIO
from tests.support.generator_support import assert_every_row, constant_programs
from tests.support.witness_tables import SMALL_TABLES as TABLES


def test_every_row_prints_its_answer() -> None:
    """Each row's stdin is what the registry's BooleanContract encodes."""
    for table in (*TABLES, "00010111", "01101001", "11101000"):
        if table == "00":
            _check_constants()
            _check_shared_route()
        assert_every_row("Caballo", table)


def _check_constants() -> None:
    assert_analysis_complement("Caballo", "subtree_ids")
    from esolangs.languages.caballo.interpreter import run

    for n, bit, _options, program in constant_programs("Caballo", range(1, 13)):
        assert program.replace("\n", "") == "p" * n + ("i" if bit == "1" else "")
        for bits in ([0] * n, [1] * n):
            stdin = esolangs.encode_inputs("Caballo", bits)
            io = ReadFirstIO(stdin, expected=1)
            run(program, io)
            assert esolangs.read_answer("Caballo", io.getvalue()) == bit
            assert io.reads == 1
            assert io.position() == len(stdin)
            assert io.past_end == 0

    assert (
        sum(len(esolangs.generate("Caballo", f"{v:08b}").source) for v in range(256))
        == 10072
    )


def _check_shared_route() -> None:
    """The shared route answers, its bounds are exact, and each filter counts."""
    from esolangs.languages.caballo.shared import shared_bounds, shared_caballo
    from tests.proofs.measurement import measure
    from tests.support.witness_tables import mod3_narrow, parity

    for table in (mod3_narrow(7), parity(6)):
        assert esolangs.generate("Caballo", table).source == shared_caballo(table)
        assert_every_row("Caballo", table)
    program = shared_caballo(parity(6))
    assert program is not None
    assert shared_bounds(program, 6) == measure("Caballo", parity(6), written=True)
    assert len(esolangs.generate("Caballo", mod3_narrow(16)).source) == 1131
    # Positive control: the last level's index-1 filter tests index 0 instead.
    at = program.rindex("d(1+di-)")
    cut = program[:at] + program[at + 1 :]
    outputs = ""
    for row in range(64):
        bits = [row >> (5 - k) & 1 for k in range(6)]
        stdin = esolangs.encode_inputs("Caballo", bits)
        outputs += esolangs.run("Caballo", cut, stdin=stdin).unwrap().output + ","
    assert outputs != "".join(("[]", "[1]")[int(b)] + "," for b in parity(6))
