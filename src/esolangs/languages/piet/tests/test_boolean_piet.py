"""Piet's linear Boolean generator."""

import random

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
@pytest.mark.parametrize("balanced", [False, True])
def test_larger_asymmetric_function_executes_through_png(*, balanced: bool) -> None:
    table = "".join(str(int(row in (0, 7, 31, 63))) for row in range(64))
    image = esolangs.generate("Piet", table, balance=balanced).source
    assert _evaluate("Piet", Raster.from_png(image.to_png()), inputs=6) == table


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
