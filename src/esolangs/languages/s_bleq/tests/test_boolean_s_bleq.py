"""S*bleq generator tests."""

import pytest

import esolangs
from esolangs.generation.bit_lookup import bit_lookup, pair_lookup
from esolangs.languages.s_bleq import generator as boolean
from esolangs.languages.s_bleq.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO
from tests.generators.boolean_runners import _runner
from tests.generators.generator_sections import named_table
from tests.proofs._packed_subtract import bit_witness, numbered_table
from tests.support import event_io
from tests.support.analysis_support import assert_analysis_complement
from tests.support.generator_support import assert_parity_at_most_doubles

run_sbleq = _runner("s_bleq")


@pytest.mark.parametrize("n", [1, 3, 8])
@pytest.mark.parametrize("bit", ["0", "1"])
def test_constant_reads_once_and_falls_off_after_output(n: int, bit: str) -> None:
    if n == 1 and bit == "0":
        event_io.assert_oisc_constants("S*bleq", relaxed=True)
    table = bit * (1 << n)
    program = boolean.s_bleq(table)
    for row in range(1 << n):
        event_io.assert_falloff(_Machine, program, n, bit, row, n + 1)


@pytest.mark.parametrize("n", [3, 8])
@pytest.mark.parametrize("bit", ["0", "1"])
def test_balanced_constants_read_every_input(n: int, bit: str) -> None:
    program = esolangs.generate("S*bleq", bit * (1 << n), balance=True).source
    for row in range(1 << n):
        event_io.assert_falloff(_Machine, str(program), n, bit, row, n + 3, early=True)


@pytest.mark.medium
def test_parity_source_at_most_doubles_per_input() -> None:
    assert_parity_at_most_doubles(boolean.s_bleq, range(11, 15))


@pytest.mark.parametrize("build", [bit_lookup, pair_lookup])
def test_answer_routes_jump_to_loaded_instructions(build) -> None:
    table = "00110110"
    source = build((4, 2, 1), table, direct=False)
    for row, expected in enumerate(table):
        io = ScriptedIO(f"{row:03b}")
        machine = _Machine(source, io)
        while not machine.halted:
            cursor = machine.ip
            machine.step()
            if machine.ip != cursor + 3:
                assert 0 <= machine.ip <= len(machine.mem) - 3
        assert machine.ip == len(machine.mem)
        assert io.getvalue() == expected
        assert io.reads == 3


def test_the_analyses_decide_every_answer() -> None:
    """Complementing a route's table complements each answer it prints."""
    table = named_table(10, "random 1847")
    assert_analysis_complement("S*bleq", "input_weights", table, rows=(0, 1, 1023))


def test_numbered_blocks_answer() -> None:
    table = numbered_table(16)
    program = boolean.s_bleq(table)
    for row in (0, 16):
        assert run_sbleq(program, list(f"{row:016b}")) == table[row]


@pytest.mark.medium
@pytest.mark.parametrize("n", range(1, 11))
def test_square_popcount_bit_lookup(n: int) -> None:
    table = bit_witness(n)
    program = boolean.s_bleq(table)
    for row, bit in enumerate(table):
        io = ScriptedIO(f"{row:0{n}b}")
        event_io.count_steps(_Machine(program, io), 1_000_000)
        assert io.getvalue() == bit
        assert io.position() == n


@pytest.mark.parametrize(
    ("name", "chars"),
    # Weighed against each other, before two ignored inputs, by residues; the
    # last is the class tree's.
    [("less", 150), ("ones", 96), ("trailing", 104), ("fifth", 152), ("classes", 144)],
)
def test_inputs_weigh_against_each_other(name: str, chars: int) -> None:
    answer = {
        "less": lambda row: row >> 3 < row & 7,
        "ones": lambda row: (row >> 3).bit_count() > (row & 7).bit_count(),
        "trailing": lambda row: (row >> 4).bit_count() > (row >> 2 & 3).bit_count(),
        "fifth": lambda row: row % 5 == 0,
        "classes": lambda row: (
            (row >> 3).bit_count() % 2 == 0 and (row & 7).bit_count() % 2 == 0
        ),
    }[name]
    table = "".join(str(int(answer(row))) for row in range(64))
    program = boolean.s_bleq(table)
    assert len(program) == chars
    for row, bit in enumerate(table):
        io = ScriptedIO(f"{row:06b}" + "Q")
        event_io.count_steps(_Machine(program, io), 1000)
        assert (io.getvalue(), io.reads) == (bit, 6)
