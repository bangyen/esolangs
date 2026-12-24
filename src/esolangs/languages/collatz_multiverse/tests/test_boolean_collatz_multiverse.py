"""collatz_multiverse generator tests."""

import random
from collections import Counter
from collections.abc import Callable
from unittest.mock import patch

import pytest

import esolangs
from esolangs.generation.grid import grid_width
from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.machine import machine, machines
from esolangs.generation.wrap import balance_score
from esolangs.languages.collatz_multiverse import generator as boolean
from esolangs.languages.collatz_multiverse._constants import _cm_chain, _cm_constants
from esolangs.languages.collatz_multiverse.generator import (
    _cm_build,
    _cm_candidates,
    _cm_codes,
    _cm_constant_program,
    _cm_layout,
    _cm_layout_versions,
    _cm_narrow_choice,
    _cm_walk,
    collatz_multiverse,
)
from esolangs.languages.collatz_multiverse.loops import looped_count, looped_walk
from esolangs.runtime.io import ScriptedIO
from scripts.docs.evidence import construction_boundaries
from tests.generators.boolean_runners import _runner, assert_runner_rows
from tests.support.event_io import ReadFirstIO, count_steps
from tests.support.generator_support import (
    assert_parity_at_most_doubles,
    assert_saved_rows,
    assert_two_numbers,
    measure_run,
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

    def test_cells_are_addressed_by_line_number(self) -> None:
        """The table sits in cells the writing line's own number addresses."""
        table = "00001011" * 8
        with patch.object(boolean, "signed_sums", return_value=[]):
            program = boolean.collatz_multiverse(table)
        subscripted = [line for line in program.splitlines() if "[" in line]
        placed = [line for line in subscripted if "[lineNumber]=" in line]
        assert len(placed) <= len(table) // 2
        # What is left is the reader: one indexed read of each array, by a
        # register the inputs summed rather than by a walked pointer.
        assert len(subscripted) - len(placed) == 2
        assert_runner_rows(run_collatz_multiverse, program, table)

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
        if n == 4:
            _check_affine_stream()
        rng = random.Random(n)
        for _ in range(4):
            table = "".join(rng.choice("01") for _ in range(2**n))
            # An ignored first input, so the essential projection is exercised.
            for shape in (table, table[: 2 ** (n - 1)] * 2):
                program = boolean.collatz_multiverse(shape)
                assert_runner_rows(run_collatz_multiverse, program, shape)

    def test_code_zero_follows_the_frequency_ranking(self) -> None:
        """The empty cell takes code 0 only when the ranking gives it."""
        codes = _cm_codes(Counter({0: 1, 8: 10, 1: 5}))
        assert codes[8] == 0
        assert codes[0] == 1
        assert codes[1] == 2

    def test_value_coded_and_public_three_input_totals(self) -> None:
        """Pin the value-coded oracle and every varied public program."""
        varied = [t for v in range(256) if len(set(t := format(v, "08b"))) > 1]
        plain = sum(len(_cm_build(t, 3, [0, 1, 2], numbered=False)) for t in varied)
        built = sum(len(boolean.collatz_multiverse(t)) for t in varied)
        assert (plain, built) == (360799, 137614)

    def test_numbering_never_grows_a_program(self) -> None:
        """Numbered cells beat the retired value-as-code size oracle."""
        rng = random.Random(0)
        tables = [format(v, "08b") for v in range(1, 255)]
        tables += ["".join(rng.choice("01") for _ in range(2**n)) for n in (4, 5, 6)]
        for table in tables:
            n = len(table).bit_length() - 1
            plain = _cm_build(table, n, list(range(n)), numbered=False)
            assert plain is not None
            assert len(boolean.collatz_multiverse(table)) <= len(plain), table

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

    def test_numbered_constants_narrow_complete_statements(self) -> None:
        """The narrow candidate changes source and actually reduces columns."""
        language = esolangs.Language("Collatz Multiverse")
        for witness in construction_boundaries(language.name)[
            "width_rotation_order_cutoff"
        ]:
            n, table = witness.arity, witness.table()
            with patch.object(boolean, "_cm_build", wraps=boolean._cm_build) as build:
                artifact = language.generate(table, width=1)
            orders = {tuple(call.args[2]) for call in build.call_args_list}
            assert orders == ({(0, 1)} if n == 2 else {(0, 1, 2), (2, 0, 1)})
            assert_saved_rows(language, artifact, table, range(len(table)))

        # The state walk's short names are already at the floor.
        with patch.object(boolean, "machines", return_value=[]):
            plain = boolean.collatz_multiverse("01101001")
        narrow = boolean.collatz_multiverse("01101001", 1)
        assert "negativeOne" not in narrow
        assert narrow.splitlines()[0].endswith("=z x+lineNumber,NOT PRINT.")
        assert max(map(len, narrow.splitlines())) == 27
        assert max(map(len, narrow.splitlines())) < max(map(len, plain.splitlines()))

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

    _check_integer_packing()


def _check_integer_packing() -> None:
    from esolangs.languages.collatz_multiverse.generator import _cm_build
    from esolangs.languages.collatz_multiverse.interpreter import _Machine
    from esolangs.runtime.io import ScriptedIO

    n = 6
    table = "0" * 31 + "1" + "1" + "0" * 31
    source = _cm_build(table, n, list(range(n)), chunk=32)
    for row in (0, 31, 32, 63):
        stdin = " ".join(f"{row:0{n}b}")
        io = ScriptedIO(stdin)
        machine = _Machine(source, io)
        while not machine.halted:
            machine.step()
        assert io.getvalue() == table[row]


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


def _swept_balance(table: str, default: str) -> str:
    """The retired balance: select among the spellings at every fit threshold."""
    n = _validate_truth_table(table)
    wide = collatz_multiverse(table, len(default))
    narrow = _cm_candidates(table, n, narrow=True, expanded=True)
    versions = [
        [(grid_width(source), source) for source in _cm_layout_versions(program)]
        for program in [wide, *narrow]
    ]
    thresholds = {1}
    for spellings in versions:
        for span, _source in spellings:
            thresholds.update((span, max(1, span - 1)))

    def fitted(spellings: list[tuple[int, str]], width: int) -> str:
        return next(
            (source for span, source in spellings if span <= width), spellings[-1][1]
        )

    candidates = [default]
    for width in sorted(thresholds):
        program = fitted(versions[0], width)
        if grid_width(program) > width:
            program = _cm_narrow_choice(
                program, [fitted(item, width) for item in versions[1:]]
            )
        candidates.append(program)
    return min(candidates, key=balance_score)


@pytest.mark.medium
def test_balance_scores_the_spellings_without_a_threshold_sweep() -> None:
    """Per table, 1..5 inputs: never worse than the retired threshold sweep."""
    from esolangs.languages.collatz_multiverse.generator import (
        _cm_constant_program,
        _cm_layout,
    )

    original = _cm_constant_program(1, 48)
    spaced = "\n".join("  " + line for line in original.splitlines())
    assert _cm_layout(spaced, max(map(len, original.splitlines()))) == original
    narrowed = _cm_layout(original, len("_=z x+negativeOne,NOT PRINT."))
    assert narrowed.startswith("_=z x+negativeOne,NOT PRINT.\n")
    for source in (original, spaced, narrowed):
        result = esolangs.run("Collatz Multiverse", source, stdin="1").unwrap()
        assert result.output == "0"
        assert result.input_position == 1
    rng = random.Random(3)
    for n in (1, 2, 3, 4, 5):
        for _ in range(6):
            table = format(rng.getrandbits(1 << n), f"0{1 << n}b")
            new = esolangs.generate("Collatz Multiverse", table, balance=True).source
            old = _swept_balance(
                table, esolangs.generate("Collatz Multiverse", table).source
            )
            assert balance_score(new) <= balance_score(old), table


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
    table = "00001101"
    with patch.object(boolean, "signed_sums", return_value=[]):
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
        # A width request tries a rotated selector order from three inputs.
        ("01001010", 30, 492),
        # Three essential inputs exactly: the rotated order starts here.
        ("00000111", 1, 1545),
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


@pytest.mark.parametrize("family", ["and", "or", "parity"])
@pytest.mark.parametrize("invert", [False, True])
def test_named_routes_improve_the_four_row_lookup(family: str, *, invert: bool) -> None:
    if family == "and" and not invert:
        _check_endpoint_chunk_cutoff()

    n = 7
    table = "".join(
        str(
            int(
                {
                    "and": row == 127,
                    "or": row != 0,
                    "parity": bool(row.bit_count() & 1),
                }[family]
            )
            ^ invert
        )
        for row in range(1 << n)
    )
    program = boolean.collatz_multiverse(table)
    unfolded = min(
        (_cm_build(table, n, list(range(n)), invert=bias) for bias in (False, True)),
        key=len,
    )
    assert len(program) < 0.9 * len(unfolded)
    for row in (0, 1, 42, 85, 126, 127):
        assert run_collatz_multiverse(program, row_bits(row, n)) == table[row]


def _check_endpoint_chunk_cutoff() -> None:
    language = esolangs.Language("Collatz Multiverse")
    witnesses = construction_boundaries(language.name)["endpoint_chunk_width"]
    for witness in witnesses:
        n, table = witness.arity, witness.table()
        # A split's two tables take their own widths.
        with (
            patch.object(boolean, "split_chains", return_value=[]),
            patch.object(boolean, "_cm_build", wraps=boolean._cm_build) as build,
        ):
            artifact = language.generate(table)
        wide_endpoint = n == 7 and witness.rule == "and"
        assert {call.kwargs["chunk"] for call in build.call_args_list} == {
            8 if wide_endpoint else 4
        }
        assert_saved_rows(
            language, artifact, table, (0, 1, len(table) // 2, len(table) - 1)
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
    assert three_input_corpus_size("Collatz Multiverse") == 138228


def _check_affine_stream() -> None:
    from esolangs.languages.collatz_multiverse.interpreter import _Machine

    for n in range(1, 6):
        for mask in range(1 << n):
            for bias in (0, 1):
                table = "".join(
                    str((row & mask).bit_count() % 2 ^ bias) for row in range(1 << n)
                )
                # The default build counts; the stream serves width requests.
                program = boolean.collatz_multiverse(table)
                if mask:
                    program = boolean._cm_affine_program(table, n)
                    assert program is not None
                    assert "negativeOne" not in program
                expected_commands = (
                    n + 5 * mask.bit_count() + 13 + bias if mask else n + 10
                )
                for row, expected in enumerate(table):
                    io = ReadFirstIO(" ".join(f"{row:0{n}b}") + " Q", expected=n)
                    machine = _Machine(program, io)
                    commands, _written = measure_run(machine, limit=expected_commands)
                    assert commands == expected_commands
                    assert io.getvalue() == expected
                    assert io.reads == n
                    assert io.past_end == 0
                    assert io.input_token() == "Q"


@pytest.mark.parametrize("n", [8, 9, 10, 11])
def test_horner_cells_answer_every_repeat(n: int) -> None:
    """Blocks repeated at any length, and ignored inputs, still read and answer."""
    from esolangs.languages.collatz_multiverse.horner import horner_cells
    from esolangs.languages.collatz_multiverse.interpreter import _Machine

    rng = random.Random(n)
    for size in (4, 8, 1 << (n // 2), 1 << (n - 2), 1 << n):
        kinds = [f"{rng.getrandbits(size):0{size}b}" for _ in range(5)]
        table = "".join(rng.choice(kinds) for _ in range((1 << n) // size))
        # Read the table under one ignored input, before, amid or after.
        skip = rng.randrange(n + 1)
        inputs = [i + (i >= skip) for i in range(n)]
        program = horner_cells(table, n + 1, inputs)
        for row in (0, (1 << n) - 1, *rng.sample(range(1 << n), 8)):
            bits = f"{row:0{n}b}"
            io = ReadFirstIO(" ".join(bits[:skip] + "1" + bits[skip:]), expected=n + 1)
            count_steps(_Machine(program, io), 10_000_000)
            assert io.getvalue() == table[row], (size, row)
            assert io.reads == n + 1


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


def test_two_numbers_are_walked_in_step() -> None:
    """Walks forced in every order answer; two numbers sharing a 1 pin the size."""
    assert_two_numbers(
        "Collatz Multiverse",
        1283,
        lambda table, n: (
            _cm_walk(found, order) for order, found in machines(table, n)
        ),
    )


def test_looped_programs_answer_every_row() -> None:
    """The routes that read in a loop, each way of ending it, at small arities."""
    rng = random.Random(20261224)
    for n in range(1, 7):
        # The first and last counts answer apart, so no table is constant.
        counts = f"0{rng.getrandbits(n):0{n}b}"[:-1] + "1"
        counted = "".join(counts[row.bit_count()] for row in range(1 << n))
        table = f"0{rng.getrandbits(1 << n) | 1:0{1 << n}b}"[: 1 << n][:-1] + "1"
        programs = [(counted, program) for program in looped_count(counts)]
        for answers in (counted, table):
            found = machine(answers)
            assert found is not None
            programs += [(answers, program) for program in looped_walk(found, n)]
        assert len(programs) >= 4
        for answers, program in programs:
            assert_runner_rows(run_collatz_multiverse, program, answers)


@pytest.mark.parametrize(
    ("rule", "size"),
    [
        (lambda bits: bits == bits[::-1], 1305),
        (lambda bits: "11" in bits, 740),
        (lambda bits: bits.count("1") > 6, 838),
    ],
)
def test_twelve_inputs_are_walked(rule: Callable[[str], bool], size: int) -> None:
    table = "".join(str(int(rule(f"{row:012b}"))) for row in range(1 << 12))
    artifact = esolangs.generate("Collatz Multiverse", table)
    assert len(artifact.source) == size
    for row in (0, 1, 1365, 2048, 2049, 3315, 4095):
        assert artifact.evaluate(row_bits(row, 12)).answer == table[row], row
