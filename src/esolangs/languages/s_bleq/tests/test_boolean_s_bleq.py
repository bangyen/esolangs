"""S*bleq shared-tree and packed-decoder tests."""

import random
from unittest.mock import patch

import pytest

import esolangs
from esolangs.generation import packed_decoder as packed_module
from esolangs.generation.branch_decoder import hoisted_tree
from esolangs.languages.s_bleq import generator as boolean
from esolangs.languages.s_bleq.generator import _compact_tree, _tree_min_chars
from esolangs.languages.s_bleq.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO
from scripts.docs.evidence import construction_boundaries
from tests.generators.boolean_runners import _runner
from tests.proofs._packed_subtract import bit_witness, numbered_table
from tests.proofs._witness_builders import _sbleq_worst
from tests.proofs.measurement import tables as _tables
from tests.support import event_io
from tests.support.analysis_support import assert_analysis_complement
from tests.support.generator_support import (
    assert_parity_at_most_doubles,
)
from tests.support.packed_decoder import packed_decoder

run_sbleq = _runner("s_bleq")


@pytest.fixture
def tree_only():
    """Parity ships the summed read; these tests pin the tree beneath it."""
    with (
        patch.object(boolean, "sbleq_summed", return_value=None),
        patch.object(boolean, "_walks", return_value=[]),
    ):
        yield


@pytest.mark.parametrize("n", [1, 3, 8])
@pytest.mark.parametrize("bit", ["0", "1"])
def test_constant_reads_once_and_falls_off_after_output(n: int, bit: str) -> None:
    if n == 1 and bit == "0":
        event_io.assert_oisc_constants("S*bleq", relaxed=True)
    table = bit * (1 << n)
    for program in (boolean.s_bleq(table), packed_decoder(table)):
        for row in range(1 << n):
            event_io.assert_falloff(_Machine, program, n, bit, row, n + 1)


@pytest.mark.parametrize("n", [3, 8])
@pytest.mark.parametrize("bit", ["0", "1"])
def test_balanced_constants_read_every_input(n: int, bit: str) -> None:
    program = esolangs.generate("S*bleq", bit * (1 << n), balance=True).source
    for row in range(1 << n):
        event_io.assert_falloff(_Machine, str(program), n, bit, row, n + 3, early=True)


class TestSbleq:
    def test_packed_decoder_executes_wide_rows(self) -> None:
        n = 6
        table = "".join(str(row.bit_count() & 1) for row in range(2**n))
        program = packed_decoder(table)
        for row in (0, 1, 5, 6, 7, 31, 32, 62, 63):
            assert run_sbleq(program, list(f"{row:0{n}b}")) == table[row]

    def test_a_repeated_subtree_is_jumped_to(self) -> None:
        """XOR's second test reaches the leaves already emitted for the first."""
        shared = boolean._tree("0110").split()
        # Four leaves, two distinct: each output is emitted once, then jumped to.
        assert shared[-3:-1] == ["3", "0"]
        assert shared.count("-3") == 2

    def test_shared_tree_executes_wide_rows(self) -> None:
        _check_compacted_trees()
        n = 7
        table = format(random.Random(7).getrandbits(2**n), f"0{2**n}b")
        program = boolean.s_bleq(table)
        assert len(program) < len(packed_decoder(table))
        for row in range(2**n):
            assert run_sbleq(program, list(f"{row:0{n}b}")) == table[row]


@pytest.mark.medium
def test_parity_source_at_most_doubles_per_input() -> None:
    assert_parity_at_most_doubles(boolean.s_bleq, range(11, 15))


@pytest.mark.parametrize("n", [5, 6, 7, 8])
def test_tree_min_chars_never_passes_the_tree_it_prices(n: int) -> None:
    """The race skip's bound is a floor on the tree, on every table tried."""
    seeded = format(random.Random(n).getrandbits(1 << n), f"0{1 << n}b")
    for table in (*_tables(n), seeded, _sbleq_worst(n)):
        for flip in (False, True):
            tree = _compact_tree(hoisted_tree(table, tuple(range(n)), flip=flip), n)
            assert _tree_min_chars(table, n) <= len(tree), (table, flip)


def test_the_scaling_witness_skips_the_tree() -> None:
    """At n = 12 the bound passes the packed length, so it ships unraced."""
    n = 12
    table = _sbleq_worst(n)
    packed = packed_decoder(table)
    assert _tree_min_chars(table, n) > len(packed)
    assert boolean.s_bleq(table) == packed


@pytest.mark.usefixtures("tree_only")
def test_packed_race_cutoff_and_parity_tree() -> None:
    """Parity's bound stays low: the race runs and the tree wins it."""
    language = esolangs.Language("S*bleq")
    for witness in construction_boundaries(language.name)["packed_decoder_race_cutoff"]:
        n, table = witness.arity, witness.table()
        with patch.object(
            packed_module, "_packed_image", wraps=packed_module._packed_image
        ) as packed:
            artifact = language.generate(table)
        assert packed.call_count == int(n == 11)
        restored = language.from_json(language.to_json(artifact))
        prepared = language.prepare(restored)
        for row in (0, 1, len(table) // 2, len(table) - 1):
            expected = table[row]
            result = prepared.evaluate([int(bit) for bit in f"{row:0{n}b}"])
            assert result.answer == expected
            assert result.observation.input_reads == n

    n = 12
    table = "".join(str(row.bit_count() & 1) for row in range(1 << n))
    assert _tree_min_chars(table, n) <= len(packed_decoder(table))
    assert boolean.s_bleq(table) == _compact_tree(
        hoisted_tree(table, tuple(range(n))), n
    )
    from tests.generators.generator_sections import named_table

    for query, rule in (
        ("_sbleq_hoisted", "parity"),
        ("_packed_nonconstant", "random 1847"),
    ):
        assert_analysis_complement(
            "S*bleq", query, named_table(10, rule), rows=(0, 1, 1023)
        )
    table = named_table(11, "parity")
    original = boolean.s_bleq(table)
    lookup = packed_module._packed_nonconstant(table, 11, direct=False, race_bits=True)
    with (
        patch.object(
            boolean, "_tree_min_chars", return_value=len(lookup) + 1
        ) as false_floor,
        patch.object(boolean, "_chained", return_value=()),
    ):
        assert boolean.s_bleq(table) == lookup
        assert false_floor.called
    assert len(original) < len(lookup) < len(packed_decoder(table))
    for row in (0, 1, 2047):
        bits = list(f"{row:011b}")
        assert run_sbleq(original, bits) == run_sbleq(lookup, bits) == table[row]


def test_flipped_tree_ends_the_and_relay_jumps() -> None:
    """AND's repeated zero half is a jump target when the test branches on 0."""
    n = 8
    table = "0" * (2**n - 1) + "1"
    nor = "1" + "0" * (2**n - 1)
    assert len(boolean.s_bleq(table)) < 0.9 * len(hoisted_tree(table, tuple(range(n))))
    assert len(boolean.s_bleq(table)) < 1.2 * len(boolean.s_bleq(nor))


def _check_compacted_trees() -> None:
    """Relocated targets stay disjoint from destructive inputs and code."""
    for table in ("0110", "00001100", "01101001", "1101001101101101"):
        n = len(table).bit_length() - 1

        for flip in (False, True):
            old = hoisted_tree(table, tuple(range(n)), flip=flip)
            program = _compact_tree(old, n)
            initial = list(map(int, program.split()))
            literals = [i for i, value in enumerate(initial) if value == -49]
            assert len(program) < len(old)
            for row in range(1 << n):
                io = event_io.ReadFirstIO(f"{row:0{n}b}!", expected=n)
                machine = _Machine(program, io)
                steps = 0
                while not machine.halted:
                    machine.step()
                    assert all(machine.mem[i] == -49 for i in literals)
                    steps += 1
                    assert steps <= 3 * n + 3
                assert io.getvalue() == table[row]
                assert io.past_end == 0
                assert io.input_char() == ord("!")


@pytest.mark.parametrize("build", [boolean._tree, packed_decoder])
def test_answer_routes_jump_to_loaded_instructions(build) -> None:
    table = "00110110"
    source = build(table)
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


@pytest.mark.medium
@pytest.mark.parametrize("n", [*range(1, 6), *range(7, 20)])
@pytest.mark.usefixtures("tree_only")
def test_parity_attains_tree_execution_bound(n: int) -> None:
    table = "".join(str(row.bit_count() % 2) for row in range(1 << n))
    program = boolean.s_bleq(table)
    # The root takes the non-fallthrough edge, then every shared fallthrough.
    longest = 0
    for first, rest in (("1", "0"), ("0", "1"), ("0", "0")):
        row = first + rest * (n - 1)
        io = ScriptedIO(row)
        machine = _Machine(program, io)
        steps = 0
        while not machine.halted:
            machine.step()
            steps += 1
            assert steps <= 3 * n + 3
        assert io.getvalue() == table[int(row, 2)]
        longest = max(longest, steps)
    assert longest == (2 * n + 3 if n <= 5 else 3 * n + 3)


def test_packed_decoder_answers_every_row() -> None:
    for n in (5, 6, 10):
        table = format(random.Random(1847).getrandbits(1 << n), f"0{1 << n}b")
        program = packed_decoder(table)
        rows = range(1 << n) if n <= 6 else (0, 1, 511, 512, 1023)
        for row in rows:
            io = ScriptedIO(f"{row:0{n}b}" + "Q")
            machine = _Machine(program, io)
            event_io.count_steps(machine, 1_000_000)
            assert io.getvalue() == table[row]
            assert io.reads == n
            assert io.input_char() == ord("Q")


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
