"""collatz_multiverse generator tests."""

import random
from collections.abc import Callable

import pytest

import esolangs
from esolangs.generation.machine import machine
from esolangs.generation.projection import SignedSum
from esolangs.generation.wrap import balance_score
from esolangs.languages.collatz_multiverse import generator as boolean
from esolangs.languages.collatz_multiverse._constants import _cm_chain, _cm_constants
from esolangs.languages.collatz_multiverse.generator import (
    _cm_constant_program,
    _cm_layout,
    _cm_table,
    _tables,
)
from esolangs.languages.collatz_multiverse.loops import looped_walk
from esolangs.runtime.io import ScriptedIO
from tests.generators.boolean_runners import _runner, assert_runner_rows
from tests.support.event_io import ReadFirstIO, count_steps
from tests.support.generator_support import (
    assert_parity_at_most_doubles,
    three_input_corpus_size,
)
from tests.support.witness_tables import row_bits, witnesses

run_collatz_multiverse = _runner("collatz_multiverse", newline=True)


class TestCollatzMultiverse:
    def test_reads_each_input_once_and_prints_once(self) -> None:
        """The program reads every input once and answers with one print."""
        program = boolean.collatz_multiverse("01101001")
        assert program.count("input") == 3
        assert program.count("DO PRINT.") == 1

    def test_constant_tables_collapse_but_still_read(self) -> None:
        """A constant table collapses to one output but still reads its inputs."""
        for table in ("0000", "1111"):
            program = boolean.collatz_multiverse(table)
            assert program.count("DO PRINT.") == 1
            assert program.count("input") == 2  # n == 2, read once each

    @pytest.mark.parametrize("n", [4, 5, 6])
    @pytest.mark.medium
    def test_sampled_wider_tables(self, n: int) -> None:
        """Every row of sampled tables, with ignored inputs among them."""
        rng = random.Random(n)
        for _ in range(4):
            table = "".join(rng.choice("01") for _ in range(2**n))
            # An ignored first input, so the essential projection is exercised.
            for shape in (table, table[: 2 ** (n - 1)] * 2):
                program = boolean.collatz_multiverse(shape)
                assert_runner_rows(run_collatz_multiverse, program, shape)

    @pytest.mark.parametrize("width", [1, 27, 32, 40, 80])
    def test_narrow_statements_keep_array_addresses(self, width: int) -> None:
        """Alias prefixes preserve odd captures and read every input once."""

        for table in ("0000", "1111", "0110", "01101001", "10101010"):
            n = len(table).bit_length() - 1
            plain = boolean.collatz_multiverse(table)
            program = esolangs.generate("Collatz Multiverse", table, width=width).source
            assert max(map(len, program.splitlines())) <= max(
                width, *map(len, plain.splitlines())
            )
            assert program.count("input") == n
            assert program.count("DO PRINT.") == 1
            assert_runner_rows(run_collatz_multiverse, program, table)

    @pytest.mark.parametrize("width", [1, 27, 29, 30, 40, 80])
    def test_narrow_renaming_preserves_the_witness_tables(self, width: int) -> None:
        for n in range(1, 4):
            for table in witnesses(n):
                program = boolean.collatz_multiverse(table, width)
                assert max(map(len, program.splitlines())) <= max(width, 29)
                assert program.count("input") == n
                assert_runner_rows(run_collatz_multiverse, program, table)

    @pytest.mark.parametrize("n", [5, 8, 10])
    def test_narrow_renaming_preserves_larger_decoders(self, n: int) -> None:
        rng = random.Random(20260930 + n)
        for table in (
            "".join(str(row.bit_count() & 1) for row in range(2**n)),
            "".join(rng.choice("01") for _ in range(2**n)),
        ):
            for width in (1, 29, 40, 80):
                program = boolean.collatz_multiverse(table, width)
                assert_runner_rows(
                    run_collatz_multiverse,
                    program,
                    table,
                    rows=rng.sample(range(2**n), 12),
                )

    def test_fitting_alias_layout_keeps_its_register_names(self) -> None:
        program = boolean.collatz_multiverse("00", 28)
        assert max(map(len, program.splitlines())) <= 28
        assert "r=z x+input" in program
        assert "a=b x+b,DO PRINT." in program
        assert_runner_rows(run_collatz_multiverse, program, "00")

    def test_narrow_xor_uses_the_complete_statement_floor(self) -> None:
        program = boolean.collatz_multiverse("0110", 1)
        assert max(map(len, program.splitlines())) == 27

    def test_a_cursor_narrows_complete_statements(self) -> None:
        """The narrow table changes source and actually reduces columns."""
        table = "01101001"
        plain = min(_tables(table, 3), key=len)
        narrow = boolean.collatz_multiverse(table, 1)
        assert "negativeOne" not in narrow
        assert "[lineNumber]" not in narrow
        assert narrow.splitlines()[0].endswith("=z x+lineNumber,NOT PRINT.")
        assert max(map(len, narrow.splitlines())) == 27
        assert max(map(len, narrow.splitlines())) < max(map(len, plain.splitlines()))
        assert_runner_rows(run_collatz_multiverse, narrow, table)

    def test_narrow_statement_floor_is_idempotent(self) -> None:
        """Another alias prefix cannot narrow or widen the existing floor."""
        table = "01101001"
        narrow = boolean.collatz_multiverse(table, 1)
        relaid = _cm_layout(narrow, 1)
        assert relaid == narrow
        assert_runner_rows(run_collatz_multiverse, relaid, table)

    def test_narrow_cell_source_remains_linear(self) -> None:
        sizes = [
            len(boolean.collatz_multiverse("01101001" * (2 ** (n - 3)), 1))
            for n in (7, 8)
        ]
        assert sizes[1] < 2 * sizes[0] + 256


@pytest.mark.medium
def test_parity_source_at_most_doubles_per_input() -> None:
    assert_parity_at_most_doubles(boolean.collatz_multiverse, (7, 8), 255)


def test_cm_constants_builds_only_the_bootstrap_for_small_values() -> None:
    """Nothing above k2 is needed, so the plan sieve is never entered."""
    lines = _cm_constants([1, 2])
    assert len(lines) == 2
    from esolangs.languages.collatz_multiverse.interpreter import _Machine

    machine = _Machine("\n".join(lines), ScriptedIO(""))
    while not machine.halted:
        machine.step()
    assert machine.registers["k1"] == 1
    assert machine.registers["k2"] == 2
    assert all(line.endswith("NOT PRINT.") for line in lines)
    assert _cm_constants([]) == lines


def _minimal_plan_sizes(maxval: int) -> dict[int, int]:
    """Oracle: the retired exhaustive search, fewest constants building each ``m``."""
    need: dict[int, frozenset[int]] = {1: frozenset(), 2: frozenset()}
    for m in range(3, maxval + 1):
        need[m] = min(
            (
                frozenset({m})
                | need[b]
                | need[a]
                | (need[m - b * a] if m - b * a > 2 else frozenset())
                for b in range(1, m, 2)
                for a in range(1, min(m // b + 1, m))
            ),
            key=len,
        )
    return {m: len(s) for m, s in need.items()}


def test_cm_plan_chain_is_valid_and_near_minimal() -> None:
    """The rule builds each constant from smaller ones, within 3 of the minimum."""
    oracle = _minimal_plan_sizes(150)
    for m in range(3, 151):
        plan = _cm_chain([m])
        for n, (b, c) in plan.items():
            assert b % 2 == 1
            assert 2 * b + c == n
            assert 0 <= c <= 3
            assert all(v <= 2 or v in plan for v in (b, c))
        assert len(plan) <= oracle[m] + 3


def test_cm_constants_print_the_right_value() -> None:
    """The published 110 example and the byte convention cover every byte."""
    for value in range(256):
        program = _cm_constant_program(1, value)
        expected = "A" if value == 110 else chr(value)
        assert run_collatz_multiverse(program, ["0"]) == expected


@pytest.mark.medium
def test_layouts_keep_a_programs_meaning() -> None:
    """Compact and aliased spellings of one program answer alike."""
    original = _cm_constant_program(1, 48)
    spaced = "\n".join("  " + line for line in original.splitlines())
    assert _cm_layout(spaced, max(map(len, original.splitlines()))) == original
    narrowed = _cm_layout(original, len("_=z x+negativeOne,NOT PRINT."))
    assert narrowed.startswith("_=z x+negativeOne,NOT PRINT.\n")
    for source in (original, spaced, narrowed):
        result = esolangs.run("Collatz Multiverse", source, stdin="1").unwrap()
        assert result.output == "0"
        assert result.input_position == 1


def test_balance_accepts_a_supplied_default() -> None:
    """Balancing from a supplied default never scores worse than it."""
    rng = random.Random(4)
    for n in (1, 2, 3, 4, 5):
        for _ in range(6):
            table = format(rng.getrandbits(1 << n), f"0{1 << n}b")
            default = esolangs.generate("Collatz Multiverse", table).source
            balanced = boolean.balance_collatz_multiverse(table, default)
            assert balance_score(balanced) <= balance_score(default), table


def test_balance_improves_the_supplied_default() -> None:
    """Shrink the rendered side without changing the truth table."""
    table = "00000000"
    default = esolangs.generate("Collatz Multiverse", table).source
    balanced = boolean.balance_collatz_multiverse(table, default)

    assert balance_score(balanced)[0] < balance_score(default)[0]
    assert_runner_rows(run_collatz_multiverse, balanced, table)


@pytest.mark.parametrize(
    ("table", "width", "size"),
    [
        # More than 24 registers get B<i> names after the alphabet.
        (
            "0100001010101000011000010000010010111100100010000000101100100001",
            30,
            2033,
        ),
        # Three inputs fit as they are, or by a cursor.
        ("01001010", 30, 492),
        ("00000111", 1, 705),
        # A wide table of long zero runs and dense blocks, pinned end to end.
        (
            "00000000000000000000011100000111011101110111011101110111011101110000011100000000000000000111011101110111011100000111011100000111",
            None,
            1876,
        ),
    ],
)
def test_layout_sizes(table: str, width: int | None, size: int) -> None:
    assert (
        len(esolangs.generate("collatz_multiverse", table, width=width).source) == size
    )


@pytest.mark.parametrize("n", [1, 3, 4, 5, 6, 8, 12])
def test_constants_read_first_and_leave_the_next_record(n) -> None:
    from esolangs.languages.collatz_multiverse.interpreter import run

    for bit in "01":
        for options in ({}, {"width": 1}, {"balance": True}):
            program = esolangs.generate(
                "Collatz Multiverse", bit * (1 << n), **options
            ).source
            if not options:
                assert len(program) == 23 * n + 228 + 20 * int(bit)
            rows = range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1)
            for row in rows:
                io = ReadFirstIO("\n".join(format(row, f"0{n}b")) + "\nQ\n", expected=n)
                run(program, io)
                assert io.getvalue() == bit
                assert io.reads == n
                assert io.input_token() == "Q"


def test_three_input_corpus_size() -> None:
    assert three_input_corpus_size("Collatz Multiverse") == 140660


@pytest.mark.parametrize("n", [3, 5, 8, pytest.param(10, marks=pytest.mark.medium)])
def test_quotient_cells_answer(n: int) -> None:
    """One cell or several, repeated or not, under an ignored input."""
    from esolangs.languages.collatz_multiverse.interpreter import _Machine
    from esolangs.languages.collatz_multiverse.quotients import quotient_cells

    rng = random.Random(n)
    half = f"{rng.getrandbits(1 << (n - 1)):0{1 << (n - 1)}b}"
    tables = (f"{rng.getrandbits(1 << n):0{1 << n}b}", half * 2, "0" * (1 << n))
    for table in tables:
        skip = rng.randrange(n + 1)
        inputs = [i + (i >= skip) for i in range(n)]
        program = quotient_cells(table, n + 1, inputs)
        last = (1 << n) - 1
        picked = range(1 << n) if n <= 5 else (0, last, *rng.sample(range(last), 3))
        for row in picked:
            bits = f"{row:0{n}b}"
            io = ReadFirstIO(" ".join(bits[:skip] + "1" + bits[skip:]), expected=n + 1)
            count_steps(_Machine(program, io), 10_000_000)
            assert io.getvalue() == table[row], row


def test_tables_index_by_signed_sums() -> None:
    """Sums below 0 are marked above the captured line, sum 0 through it."""
    rng = random.Random(20261224)
    for weights in ((2, 1, -2, -1), (-1, 0, 1, 3), (-3, -1, -2, 0), (1, 1, 1, 1)):
        least = sum(w for w in weights if w < 0)
        size = sum(map(abs, weights)) + 1
        for zero in "01":
            answers = [rng.choice("01") for _ in range(size)]
            answers[-least] = zero
            program = _cm_table(SignedSum(weights, least, "".join(answers)))
            for row in range(16):
                bits = row_bits(row, 4)
                total = sum(w * bit for w, bit in zip(weights, bits, strict=True))
                assert run_collatz_multiverse(program, bits) == answers[total - least]


def test_looped_walks_answer_every_row() -> None:
    rng = random.Random(20261224)
    for n in range(1, 7):
        counts = f"0{rng.getrandbits(n):0{n}b}"[:-1] + "1"
        counted = "".join(counts[row.bit_count()] for row in range(1 << n))
        table = f"0{rng.getrandbits(1 << n) | 1:0{1 << n}b}"[: 1 << n][:-1] + "1"
        for answers in (counted, table):
            found = machine(answers)
            assert found is not None
            program = looped_walk(found, n)
            assert_runner_rows(run_collatz_multiverse, program, answers)


@pytest.mark.parametrize(
    ("rule", "size"),
    [
        (lambda bits: bits == bits[::-1], 3618),
        (lambda bits: "11" in bits, 740),
        (lambda bits: bits.count("1") > 6, 1082),
    ],
)
def test_twelve_inputs_ship_their_size(rule: Callable[[str], bool], size: int) -> None:
    table = "".join(str(int(rule(f"{row:012b}"))) for row in range(1 << 12))
    artifact = esolangs.generate("Collatz Multiverse", table)
    assert len(artifact.source) == size
    for row in (0, 1, 1365, 2048, 2049, 3315, 4095):
        assert artifact.evaluate(row_bits(row, 12)).answer == table[row], row
