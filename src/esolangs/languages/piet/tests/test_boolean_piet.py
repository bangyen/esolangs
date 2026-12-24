"""Piet's linear Boolean generator."""

import random
from dataclasses import replace
from itertools import pairwise, product

import pytest

import esolangs
from esolangs import run
from esolangs.languages.piet.generator import piet as generate
from esolangs.languages.piet.generator.balance import _bounded_operations
from esolangs.languages.piet.generator.operations import strip
from esolangs.languages.piet.tests.test_boolean_piet_raster_balance import TABLES, score
from esolangs.raster import Raster
from esolangs.runtime.io import ScriptedIO
from scripts.benchmark import WrittenState
from tests.support.evaluation import _evaluate
from tests.support.event_io import ReadFirstIO, count_steps
from tests.support.generator_support import constant_runs


@pytest.mark.parametrize(
    "truth_table",
    ["01", "0110", "10010110", "0110100110010110"],
)
def test_every_row_executes(truth_table: str) -> None:
    program = generate(truth_table)
    inputs = len(truth_table).bit_length() - 1
    for bits in product((0, 1), repeat=inputs):
        stdin = "".join(f"{bit}\n" for bit in bits)
        row = int("".join(map(str, bits)), 2) if bits else 0
        assert run("Piet", program, stdin=stdin).unwrap().output == truth_table[row]


def test_the_generator_scale_upscales_and_executes() -> None:
    plain, scaled = generate("0110"), generate("0110", scale=3)
    assert len(scaled.rows) == 3 * len(plain.rows)
    assert len(scaled.rows[0]) == 3 * len(plain.rows[0])
    for row, bits in enumerate(product((0, 1), repeat=2)):
        stdin = "".join(f"{bit}\n" for bit in bits)
        assert run("Piet", scaled, stdin=stdin).unwrap().output == "0110"[row]


@pytest.mark.parametrize("balanced", [False, True])
def test_and_compares_the_count(*, balanced: bool) -> None:
    program = esolangs.generate("Piet", "0001", balance=balanced).source
    assert isinstance(program, Raster)
    assert (len(program.rows[0]), len(program.rows)) == (7, 2)
    assert _evaluate("Piet", Raster.from_png(program.to_png()), inputs=2) == "0001"


def test_one_hot_tables_keep_ignored_inputs(subtests: pytest.Subtests) -> None:
    for width in [None, 13]:
        for table in ["0001", "1000", "1110"]:
            with subtests.test(width=width, table=table):
                for expanded in (
                    table + table,
                    "".join(bit * 2 for bit in table),
                    "".join(table[start : start + 2] * 2 for start in (0, 2)),
                ):
                    program = generate(expanded, width=width)
                    assert (
                        _evaluate("Piet", Raster.from_png(program.to_png()), inputs=3)
                        == expanded
                    )


@pytest.mark.medium
def test_every_three_input_function_executes_through_png() -> None:
    _check_constants()
    _check_majority()
    _check_pairs()
    total = 0
    for encoded in range(256):
        truth_table = f"{encoded:08b}"
        program = Raster.from_png(generate(truth_table).to_png())
        pixels = sum(map(len, program.rows))
        total += pixels
        for row in range(8):
            stdin = "".join(f"{bit}\n" for bit in f"{row:03b}")
            assert run("Piet", program, stdin=stdin).unwrap().output == truth_table[row]
    assert total == 8_706


@pytest.mark.slow
def test_larger_functions_execute_through_png() -> None:
    rng = random.Random(20261001)
    for inputs in (4, 5, 6):
        tables = [
            "".join(rng.choice("01") for _ in range(2**inputs)) for _ in range(12)
        ]
        for row in (0, 2**inputs - 1, 2**inputs // 3):
            table = "".join(str(int(i == row)) for i in range(2**inputs))
            tables.extend((table, table.translate(str.maketrans("01", "10"))))
        for table in tables:
            for balanced in (False, True):
                image = esolangs.generate("Piet", table, balance=balanced).source
                decoded = Raster.from_png(image.to_png())
                assert _evaluate("Piet", decoded, inputs=inputs) == table


@pytest.mark.medium
def test_a_ring_has_one_size_at_any_arity() -> None:
    from esolangs.languages.piet.ring import ringed

    for word, n, codels in (("11", 4, 78), ("11", 7, 78), ("01011", 7, 170)):
        for first in (0, 1):  # an ignored first input is read and dropped
            rows = [f"{row:0{n}b}" for row in range(1 << n)] * (1 + first)
            table = "".join(str(int(word in row)) for row in rows)
            image = ringed(table, n + first, 10**4)
            assert image is not None
            assert _codels(image) == codels + 4 * first
            assert _evaluate("Piet", image, inputs=n + first) == table
    table = "".join(str(int(row & row >> 1 > 0)) for row in range(1 << 16))
    assert _codels(generate(table)) == 78


@pytest.mark.medium
@pytest.mark.parametrize("balanced", [False, True])
def test_larger_asymmetric_function_executes_through_png(*, balanced: bool) -> None:
    table = "".join(str(int(row in (0, 7, 31, 63))) for row in range(64))
    image = esolangs.generate("Piet", table, balance=balanced).source
    assert _evaluate("Piet", Raster.from_png(image.to_png()), inputs=6) == table


@pytest.mark.medium
def test_emitted_pixels_are_linear_in_the_table() -> None:
    for inputs in range(1, 9):
        entries = 2**inputs
        program = generate("01" * (entries // 2) if entries > 1 else "0")
        assert len(program.rows) * len(program.rows[0]) <= 64 * entries
        assert len(program.to_png()) <= 110 * entries


@pytest.mark.medium
def test_the_area_witness_takes_its_pairs() -> None:
    """Every pair of the witness is two columns but the one at ``mixed``."""
    from esolangs.languages.piet.generator.operations import _lookup, _price
    from esolangs.languages.piet.tests.witnesses import lookup_witness

    for n in range(4, 13):
        table, count = lookup_witness(n, 0), 1 << (n - 1)
        pushes = _lookup(table, list(range(n)), n)[:count]
        assert _price(pushes) == (2 * count - 1, count)
        assert generate(table).rows[0] == strip(_lookup(table, [*range(n)], n)).rows[0]


def test_ignored_inputs_are_read_but_not_indexed() -> None:
    """An ignored input costs its read and a pop, never table entries."""
    widths = [len(generate("0" * 2**inputs).rows[0]) for inputs in range(1, 9)]
    assert [b - a for a, b in pairwise(widths)] == [2] * 7
    # The second input is ignored: the stored table is the one-input one.
    assert len(generate("0011").rows[0]) == len(generate("01").rows[0]) + 2
    assert run("Piet", generate("0" * 8), stdin="1\n1\n1\n").unwrap().output == "0"


def _codels(program: Raster) -> int:
    """The area, which is what the default minimises."""
    return len(program.rows) * len(program.rows[0])


@pytest.mark.medium
@pytest.mark.parametrize(("n", "maximum"), [(1, 18), (2, 22), (3, 46)])
def test_small_area_maxima(n: int, maximum: int) -> None:
    rows = 1 << n
    assert (
        max(_codels(generate(f"{value:0{rows}b}")) for value in range(1 << rows))
        == maximum
    )


def test_numbers_push_their_value_in_small_blocks() -> None:
    from esolangs.languages.piet.generator.operations import (
        _ADD,
        _DUPLICATE,
        _NOT,
        _PUSH,
        _number,
    )

    for value in [*range(600), 1 << 19]:
        stack: list[int] = []
        for operation in _number(value):
            assert operation.size <= 4
            if operation.change == _PUSH:
                stack.append(operation.size)
            elif operation.change == _NOT:
                stack.append(int(stack.pop() == 0))
            elif operation.change == _DUPLICATE:
                stack.append(stack[-1])
            else:
                assert operation.change == _ADD
                stack.append(stack.pop() + stack.pop())
        assert stack == [value]


def test_constant_half_tables_run() -> None:
    """All four constant-half shapes at n=6 execute."""
    rng = random.Random(3)
    half = "".join(rng.choice("01") for _ in range(32))
    for table in (half + "0" * 32, half + "1" * 32, "0" * 32 + half, "1" * 32 + half):
        assert _evaluate("Piet", generate(table), inputs=6) == table


def test_invalid_truth_table_is_rejected(subtests: pytest.Subtests) -> None:
    for truth_table in ["", "0", "1", "010", "0121"]:
        with (
            subtests.test(truth_table=truth_table),
            pytest.raises(ValueError, match="truth table"),
        ):
            generate(truth_table)


def test_balance_raster_retains_layout() -> None:
    from esolangs.registry import CATALOG, LANGUAGES

    catalog = CATALOG.with_language(
        replace(
            LANGUAGES["Piet"],
            backend=replace(
                LANGUAGES["Piet"].backend, balance=None, layout_balance=False
            ),
        ),
    )
    default = esolangs.generate("Piet", "0110", catalog=catalog).source
    balanced = esolangs.generate("Piet", "0110", balance=True, catalog=catalog).source
    assert isinstance(default, esolangs.Raster)
    assert isinstance(balanced, esolangs.Raster)
    assert balanced.to_png() == default.to_png()


def test_balance_request_entrypoint_matches_native_balance() -> None:
    """The declared balance entrypoint lays out the default raster like generate."""
    from esolangs.generation.requests import BalanceRequest
    from esolangs.languages.piet.generator import piet_balance_request

    default = esolangs.generate("Piet", "0110").source
    assert isinstance(default, esolangs.Raster)
    balanced = piet_balance_request(BalanceRequest("0110", default))
    native = esolangs.generate("Piet", "0110", balance=True).source
    assert balanced.to_png() == native.to_png()
    assert _evaluate("Piet", Raster.from_png(balanced.to_png()), inputs=2) == "0110"


@pytest.mark.medium
def test_piet_balance_matches_rendered_width_oracle(subtests: pytest.Subtests) -> None:
    for table in [*TABLES, "10010110", "00000001", "01011010"]:
        with subtests.test(table=table):
            operations = _bounded_operations(table)
            candidates = [esolangs.generate("Piet", table).source]
            for width in range(13, sum(op.size for op in operations) + 7):
                image = esolangs.generate("Piet", table, width=width).source
                assert isinstance(image, Raster)
                candidates.append(image)
                assert (
                    run(
                        "Piet",
                        Raster.from_png(image.to_png()),
                        stdin="0\n" * (len(table).bit_length() - 1),
                    )
                    .unwrap()
                    .output
                    == table[0]
                )
            balanced = esolangs.generate("Piet", table, balance=True).source
            assert isinstance(balanced, Raster)
            old = min(candidates, key=score)
            assert score(balanced) <= score(old) or score(balanced)[1] < score(old)[1]
            assert (
                _evaluate(
                    "Piet",
                    Raster.from_png(balanced.to_png()),
                    inputs=len(table).bit_length() - 1,
                )
                == table
            )


@pytest.mark.medium
def test_piet_keeps_an_already_better_layout() -> None:
    from esolangs.languages.piet.generator.balance import balance

    source = esolangs.generate("Piet", "0001", balance=True).source
    assert isinstance(source, Raster)
    assert balance("0001", source) is source
    assert _evaluate("Piet", Raster.from_png(source.to_png()), inputs=2) == "0001"


@pytest.mark.medium
def test_balanced_folds_execute_and_never_lose_to_the_strip() -> None:
    from esolangs.languages.piet.generator.packing import _raster_score

    total = 0
    for inputs in range(1, 4):
        for encoded in range(2 ** (2**inputs)):
            table = f"{encoded:0{2**inputs}b}"
            image = esolangs.generate("Piet", table, balance=True).source
            assert _raster_score(image) <= _raster_score(generate(table))
            assert (
                _evaluate("Piet", Raster.from_png(image.to_png()), inputs=inputs)
                == table
            )
            if inputs == 3:
                total += score(image)[1]
    assert total == 23_250


@pytest.mark.parametrize("width", [13, 19, 30])
def test_compact_turns_and_halt_execute(width: int) -> None:
    table = "00010111"
    image = esolangs.generate("Piet", table, width=width).source
    assert _evaluate("Piet", Raster.from_png(image.to_png()), inputs=3) == table


def test_compact_majority_is_smaller() -> None:
    image = esolangs.generate("Piet", "00010111", balance=True).source
    assert (len(image.rows[0]), len(image.rows)) == (9, 2)


def test_every_sum_answers_every_profile() -> None:
    """Each test offered, not only the one that ships, past an ignored read."""
    from esolangs.languages.piet.generator.operations import _sums

    forms = set()
    for m in (2, 3, 4):
        essential = [cell for cell in range(m + 1) if cell != 1]
        for encoded in range(1, 2 ** (m + 1) - 1):
            profile = f"{encoded:0{m + 1}b}"
            table = "".join(profile[row.bit_count()] for row in range(1 << m))
            offered = list(_sums(table, essential, m + 1))
            forms.add(len(offered))
            for commands in offered:
                image = strip(commands)
                for ones in range(m + 1):
                    bits = ["1"] * ones + ["0"] * (m - ones)
                    bits.insert(1, "1")
                    result = run("Piet", image, stdin="\n".join(bits) + "\n").unwrap()
                    assert result.output == profile[ones], (profile, ones)
    assert forms == {0, 1, 2}


@pytest.mark.parametrize(
    ("name", "codels"),
    # Bits of b weigh against those of a; residues of 2^i modulo 5 are 1, 2, -1, -2.
    [("less", 56), ("equal", 68), ("divisible", 64), ("negated majority", 32)],
)
def test_inputs_weigh_against_each_other(name: str, codels: int) -> None:
    answer = {
        "less": lambda row: row >> 3 < row & 7,
        "equal": lambda row: row >> 3 == row & 7,
        "divisible": lambda row: row % 5 == 0,
        "negated majority": lambda row: (row ^ 0b010101).bit_count() > 3,
    }[name]
    table = "".join(str(int(answer(row))) for row in range(64))
    image = esolangs.generate("Piet", table).source
    assert sum(map(len, image.rows)) == codels
    for options in ({}, {"width": 13}, {"balance": True}):
        image = esolangs.generate("Piet", table, **options).source
        assert _evaluate("Piet", image, inputs=6) == table


def test_balance_folds_the_lookup_where_the_sum_is_less_square() -> None:
    from esolangs.languages.piet.generator.balance import _bounded_programs, balance

    table = "0010100010000000"
    total, lookup = _bounded_programs(table)
    assert len(total) < len(lookup)
    default = esolangs.generate("Piet", table).source
    fold = balance(table, default, operations=total)
    image = esolangs.generate("Piet", table, balance=True).source
    assert max(len(image.rows[0]), len(image.rows)) == 18
    assert max(len(fold.rows[0]), len(fold.rows)) == 19


def _check_majority() -> None:
    from esolangs.languages.piet.interpreter import _Machine

    for n in range(3, 9):
        for inverted in (False, True):
            table = "".join(
                str(int((row.bit_count() > n // 2) ^ inverted)) for row in range(1 << n)
            )
            for options in ({}, {"width": 13}, {"balance": True}, {"scale": 3}):
                image = esolangs.generate("Piet", table, **options).source
                assert isinstance(image, Raster)
                image = Raster.from_png(image.to_png())
                scale = 3 if options == {"scale": 3} else 1
                for row in (0, 1, (1 << n) // 3, (1 << n) - 1):
                    io = ReadFirstIO("\n".join(f"{row:0{n}b}") + "\n7\n", expected=n)
                    machine = _Machine(image, io, scale=scale)
                    written = WrittenState(machine.workspace_snapshot())
                    count_steps(machine, 9999, written=written)
                    assert io.getvalue() == table[row]
                    assert io.reads == n
                    assert io.past_end == 0
                    assert io.input_token() == "7"
    # Ignored reads before, between and after the five essential positions.
    selected = (1, 2, 4, 6, 7)
    table = "".join(
        str(int(sum((row >> (8 - i)) & 1 for i in selected) > 2)) for row in range(512)
    )
    for options in ({}, {"width": 13}, {"balance": True}):
        image = esolangs.generate("Piet", table, **options).source
        assert isinstance(image, Raster)
        for row in (0, 1, 170, 511):
            io = ReadFirstIO("\n".join(f"{row:09b}") + "\n7\n", expected=9)
            machine = _Machine(image, io, scale=1)
            count_steps(machine, 9999)
            assert io.getvalue() == table[row]
            assert io.reads == 9
            assert io.past_end == 0
            assert io.input_token() == "7"


def _check_constants() -> None:
    from esolangs.languages.piet.interpreter import _Machine

    for n in range(1, 13):
        for bit in "01":
            bound = (
                4
                + (2 * n + 2 - int(bit)).bit_length()
                + (2 * n - 1).bit_length()
                + n.bit_length()
            )
            for options in ({}, {"width": 1}, {"balance": True}):
                program = esolangs.generate("Piet", bit * (1 << n), **options).source
                if not options:
                    assert len(program.rows) * len(
                        program.rows[0]
                    ) == 4 * n + 6 - 2 * int(bit)
                peak = 0
                for steps, written in constant_runs(
                    "Piet",
                    _Machine,
                    program,
                    n,
                    bit,
                    limit=1000,
                    token=True,
                    strip=False,
                ):
                    if not options:
                        assert steps == 2 * n + 3 - int(bit)
                        assert written <= bound
                        peak = max(peak, written)
                if not options:
                    assert peak == bound

                if not options:
                    scaled = esolangs.generate("Piet", bit * (1 << n), scale=3)
                    assert len(scaled.source.rows) == 3 * len(program.rows)
                    assert len(scaled.source.rows[0]) == 3 * len(program.rows[0])
                    assert run("Piet", scaled, stdin="1\n" * n).unwrap().output == bit


def _check_pairs() -> None:
    """Exercise the pairs and ignored inputs."""
    from esolangs.languages.piet.interpreter import _Machine

    for n in (7, 8):
        rng = random.Random(184700 + n)
        table = "".join(rng.choice("01") for _ in range(1 << n))
        cases = [table, table.translate(str.maketrans("01", "10"))]
        if n == 8:
            cases.append("".join(table[row & 127] for row in range(256)))
        for truth_table in cases:
            for options in ({}, {"width": 15}, {"balance": True}):
                image = esolangs.generate("Piet", truth_table, **options).source
                assert isinstance(image, Raster)
                image = Raster.from_png(image.to_png())
                for row in (0, (1 << n) // 3, (1 << n) - 1):
                    io = ScriptedIO("\n".join(f"{row:0{n}b}") + "\n7\n")
                    machine = _Machine(image, io, scale=1)
                    written = WrittenState(machine.workspace_snapshot())
                    count_steps(machine, 9999, written=written)
                    assert io.getvalue() == truth_table[row]
                    assert io.reads == n
                    assert io.past_end == 0
                    assert io.input_token() == "7"
