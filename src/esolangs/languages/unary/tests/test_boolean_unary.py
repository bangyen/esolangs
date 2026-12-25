"""Execute Unary's admitted sources and its uncapped tree construction."""

import itertools

import pytest

import esolangs
from esolangs.languages.brainfuck.interpreter import _Machine as BFMachine
from esolangs.languages.unary.generator import _emit, unary
from esolangs.languages.unary.interpreter import _Machine, decode
from esolangs.runtime.io import ScriptedIO
from scripts.docs.evidence import construction_boundaries


def _decoded(table: str) -> str:
    chunks = []
    _emit(table, len(table).bit_length() - 1, chunks.append)
    return "".join(chunks)


def _answer(machine: BFMachine | _Machine) -> tuple[str, int]:
    seen = set()
    for _ in range(10_000):
        if machine.halted:
            return "0", machine.input_position()
        state = machine.snapshot()
        if state in seen:
            return "1", machine.input_position()
        seen.add(state)
        machine.step()
    raise AssertionError("neither halt nor fixed cycle")


@pytest.mark.medium
def test_decoded_construction_exhaustive_through_three_inputs() -> None:
    for n in range(1, 4):
        for entries in itertools.product("01", repeat=1 << n):
            table = "".join(entries)
            code = _decoded(table)
            for row, expected in enumerate(table):
                stdin = f"{row:0{n}b}"
                assert _answer(BFMachine(code, ScriptedIO(stdin))) == (expected, n)


@pytest.mark.medium
def test_compressed_budget_admits_nine_reads_but_blocks_raw_export() -> None:
    admitted, refused = construction_boundaries("Unary")["unrolled_input_cap"]
    with pytest.raises(esolangs.GeneratorCapError, match="max-inputs=9"):
        unary(refused.table())
    source = unary(admitted.table())
    assert len(source) == 230_087_533
    assert len(source.to_gzip()) == 223_664
    assert decode(source) == "," * 9
    for bit in "01":
        assert _answer(_Machine(source, ScriptedIO(bit * 9))) == ("0", 9)
    with pytest.raises(esolangs.GeneratorCapError, match="raw text"):
        str(source)
