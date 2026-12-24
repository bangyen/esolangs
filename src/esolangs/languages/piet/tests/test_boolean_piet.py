"""Piet's linear Boolean generator."""

import random
from dataclasses import replace
from itertools import pairwise, product
from operator import and_
from unittest.mock import patch

import pytest

import esolangs
from esolangs import run
from esolangs.generation.projection import essential_inputs
from esolangs.languages.piet.generator import operations
from esolangs.languages.piet.generator import piet as generate
from esolangs.languages.piet.generator.balance import _bounded_operations
from esolangs.languages.piet.tests.test_boolean_piet_raster_balance import TABLES, score
from esolangs.raster import Raster
from esolangs.runtime.io import ScriptedIO
from scripts.benchmark import WrittenState
from scripts.docs.evidence import construction_boundaries
from tests.support.evaluation import _evaluate
from tests.support.event_io import ReadFirstIO, count_steps
from tests.support.generator_support import (
    assert_halves_in_step,
    assert_three_parts,
    constant_runs,
)
from tests.support.witness_tables import row_bits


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
def test_and_uses_two_reads_multiply_and_output(*, balanced: bool) -> None:
    program = esolangs.generate("Piet", "0001", balance=balanced).source
    assert isinstance(program, Raster)
    assert (len(program.rows[0]), len(program.rows)) == (5, 2)
    assert _evaluate("Piet", Raster.from_png(program.to_png()), inputs=2) == "0001"


def test_literal_product_keeps_ignored_inputs(subtests: pytest.Subtests) -> None:
    for width in [None, 13]:
        for table in ["0001", "1000", "1110"]:
            with subtests.test(width=width, table=table):
                from esolangs.languages.piet.generator.operations import (
                    _literal_product,
                )

                assert _literal_product("1", [], 2, summed=True) is None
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
    assert total == 6_864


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


def _check_shared_route() -> None:
    """The shared route answers through PNG and its bounds are exact."""
    from esolangs.languages.piet.shared import shared_bounds, shared_piet
    from tests.proofs.measurement import measure

    def adjacent_ones(n: int) -> str:
        """Three subtables a level, and no two inputs interchange."""
        return "".join(str(int("11" in f"{row:0{n}b}")) for row in range(1 << n))

    table = adjacent_ones(9)
    image = shared_piet(table)
    assert image is not None
    assert generate(table) == image
    assert shared_bounds(image, 9) == measure("Piet", table, written=True)
    assert _evaluate("Piet", Raster.from_png(image.to_png()), inputs=9) == table
    assert _codels(generate(adjacent_ones(16))) == 790
    # Positive control: the complement's route answers the complement.
    other = shared_piet(table.translate(str.maketrans("01", "10")))
    assert other is not None
    assert shared_bounds(other, 9) is not None
    assert _evaluate("Piet", other, inputs=9) != table


def _check_walks() -> None:
    """A walk answers every row, its steps in a loop or one after another."""
    from esolangs.languages.piet.walk import walked

    for n, word, codels in ((2, "11", 66), (6, "11", 136), (6, "01011", 172)):
        # The first of six inputs is ignored by the longer word.
        rows = [f"{row:0{n}b}"[len(word) == 5 :] for row in range(1 << n)]
        table = "".join(str(int(word in row)) for row in rows)
        image = walked(table, n, 10**4)
        assert image is not None
        assert _codels(image) == codels
        assert _evaluate("Piet", image, inputs=n) == table


def _check_rings() -> None:
    """A ring answers every row at one size for any number of inputs."""
    from esolangs.languages.piet.ring import ringed

    for word, n, codels in (("11", 4, 68), ("11", 7, 68), ("01011", 7, 144)):
        for first in (0, 1):  # an ignored first input is read and dropped
            rows = [f"{row:0{n}b}" for row in range(1 << n)] * (1 + first)
            table = "".join(str(int(word in row)) for row in rows)
            image = ringed(table, n + first, 10**4)
            assert image is not None
            assert _codels(image) == codels + 4 * first
            assert _evaluate("Piet", image, inputs=n + first) == table
    table = "".join(str(int(row & row >> 1 > 0)) for row in range(1 << 16))
    assert _codels(generate(table)) == 68
    # Ignored last inputs: the counted walk is smaller.
    rows = [f"{row:07b}".split("0") for row in range(1 << 7)]
    ignored = "".join(str(sum(len(run) // 3 for run in row) % 2) * 4 for row in rows)
    ring = ringed(ignored, 9, 10**4)
    assert ring is not None
    assert (_codels(generate(ignored)), _codels(ring)) == (212, 234)


@pytest.mark.medium
@pytest.mark.parametrize("balanced", [False, True])
def test_larger_asymmetric_function_executes_through_png(*, balanced: bool) -> None:
    table = "".join(str(int(row in (0, 7, 31, 63))) for row in range(64))
    image = esolangs.generate("Piet", table, balance=balanced).source
    assert _evaluate("Piet", Raster.from_png(image.to_png()), inputs=6) == table


@pytest.mark.medium
def test_emitted_pixels_are_linear_in_the_table() -> None:
    # The walk undercuts the shared route from six inputs.
    with (
        patch("esolangs.languages.piet.ring.ringed", return_value=None),
        patch("esolangs.languages.piet.ring.held_ring", return_value=None),
        patch("esolangs.languages.piet.walk.walked", return_value=None),
    ):
        _check_shared_route()
    _check_rings()
    _check_walks()
    _check_lookup_witnesses()
    for inputs in range(1, 9):
        entries = 2**inputs
        program = generate("01" * (entries // 2) if entries > 1 else "0")
        assert len(program.rows) * len(program.rows[0]) <= 64 * entries
        assert len(program.to_png()) <= 110 * entries


def _check_lookup_witnesses() -> None:
    """Both polarities of the area witness take 7T/8 columns, unshared."""
    from esolangs.languages.piet.generator.operations import _columns, _lookup, _push
    from esolangs.languages.piet.shared import shared_piet
    from esolangs.languages.piet.tests.witnesses import lookup_witness

    for n in range(4, 13):
        table, count = lookup_witness(n, 0), 1 << (n - 1)
        essential = essential_inputs(table, n)
        assert len(essential) == n
        for flipped in (False, True):
            operations = _lookup(table, essential, n, flipped=flipped)
            assert _columns(operations[:count]) + flipped in {
                7 << (n - 3),
                (7 << (n - 3)) + 1,
            }
        assert shared_piet(table, _codels(generate(table))) is None
    assert _columns([_push(size) for size in (1, 3, 3, 4, 1, 2)]) == 8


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
@pytest.mark.parametrize(("n", "maximum"), [(1, 10), (2, 14), (3, 44)])
def test_small_area_maxima(n: int, maximum: int) -> None:
    rows = 1 << n
    assert (
        max(_codels(generate(f"{value:0{rows}b}")) for value in range(1 << rows))
        == maximum
    )


def test_numbers_push_their_value_within_the_literal_cap() -> None:
    from esolangs.languages.piet.generator.operations import (
        _ADD,
        _DUPLICATE,
        _MULTIPLY,
        _NOT,
        _PUSH,
        _columns,
        _number,
    )

    for value in [*range(600), 1 << 19]:
        for literal in (None, 4):
            stack: list[int] = []
            operations = _number(value, literal)
            for operation in operations:
                if operation.change == _PUSH:
                    stack.append(operation.size)
                elif operation.change == _NOT:
                    stack.append(int(stack.pop() == 0))
                elif operation.change == _DUPLICATE:
                    stack.append(stack[-1])
                else:
                    right, left = stack.pop(), stack.pop()
                    assert operation.change in {_ADD, _MULTIPLY}
                    added = operation.change == _ADD
                    stack.append(left + right if added else left * right)
            assert stack == [value]
            assert literal is None or max(op.size for op in operations) <= literal
            assert literal or _columns(operations) <= max(2, (value + 1) // 2)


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
    assert total == 15_078


@pytest.mark.parametrize("width", [13, 19, 30])
def test_compact_turns_and_halt_execute(width: int) -> None:
    table = "00010111"
    image = esolangs.generate("Piet", table, width=width).source
    assert _evaluate("Piet", Raster.from_png(image.to_png()), inputs=3) == table


def test_compact_majority_is_smaller() -> None:
    image = esolangs.generate("Piet", "00010111", balance=True).source
    assert (len(image.rows[0]), len(image.rows)) == (9, 2)


@pytest.mark.parametrize("literal", [None, 4])
def test_every_count_answers_every_profile(literal: int | None) -> None:
    """Each form offered, not only the one that ships, past an ignored read."""
    from esolangs.languages.piet.generator.operations import _counts, strip

    forms = set()
    for m in (2, 3, 4):
        essential = [cell for cell in range(m + 1) if cell != 1]
        for encoded in range(1, 2 ** (m + 1) - 1):
            profile = f"{encoded:0{m + 1}b}"
            table = "".join(profile[row.bit_count()] for row in range(1 << m))
            offered = list(_counts(table, essential, m + 1, literal))
            forms.add(len(offered))
            for commands in offered:
                image = strip(commands)
                for ones in range(m + 1):
                    bits = ["1"] * ones + ["0"] * (m - ones)
                    bits.insert(1, "1")
                    result = run("Piet", image, stdin="\n".join(bits) + "\n").unwrap()
                    assert result.output == profile[ones], (profile, ones)
    assert min(forms) >= 1
    assert max(forms) >= 3


@pytest.mark.parametrize(
    ("classes", "codels"),
    # Side by side, interleaved, around an ignored input, and three classes.
    [("000111", 32), ("010101", 32), ("00-111", 32), ("001122", 66)],
)
def test_interchangeable_inputs_are_counted_by_class(classes: str, codels: int) -> None:
    n = len(classes)
    table = ""
    for row in range(1 << n):
        ones = [0, 0, 0]
        for bit, name in zip(f"{row:0{n}b}", classes, strict=True):
            if name != "-":
                ones[int(name)] += int(bit)
        table += str(int(ones[0] > ones[1] or ones[2] == 1))
    # The third class would otherwise be a second lookup's.
    with patch.object(operations, "split_chains", return_value=[]):
        image = esolangs.generate("Piet", table).source
        assert sum(map(len, image.rows)) == codels
        for options in ({}, {"width": 13}, {"balance": True}):
            image = esolangs.generate("Piet", table, **options).source
            assert _evaluate("Piet", image, inputs=n) == table


@pytest.mark.parametrize(
    ("name", "codels"),
    # Bits of b weigh against those of a; residues of 2^i modulo 5 are 1, 2, -1, -2.
    [("less", 54), ("equal", 46), ("divisible", 52), ("negated majority", 32)],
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


def test_balance_folds_the_lookup_where_the_count_is_less_square() -> None:
    from esolangs.languages.piet.generator.balance import _bounded_families, balance

    table = "0001011001100111"
    *counts, lookup = _bounded_families(table)
    assert all(len(count) < len(lookup) for count in counts)
    default = esolangs.generate("Piet", table).source
    folds = [balance(table, default, operations=count) for count in counts]
    image = esolangs.generate("Piet", table, balance=True).source
    sides = [max(len(fold.rows[0]), len(fold.rows)) for fold in folds]
    assert max(len(image.rows[0]), len(image.rows)) == 18 < min(sides)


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
    """Exercise both polarities, spare cells and ignored inputs."""
    from esolangs.languages.piet.interpreter import _Machine

    language = esolangs.Language("Piet")
    for witness in construction_boundaries("Piet")["pair_lookup_essential_arity"]:
        n, table = witness.arity, witness.table()
        with patch.object(operations, "_lookup", wraps=operations._lookup) as lookup:
            artifact = language.generate(table)
        assert lookup.call_count == (2 if n == 2 else 0)
        restored = language.from_json(language.to_json(artifact))
        prepared = language.prepare(restored)
        for row, expected in enumerate(table):
            result = prepared.evaluate([int(bit) for bit in f"{row:0{n}b}"])
            assert result.answer == expected
            assert result.observation.input_reads == n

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


def test_parts_are_looked_up_one_after_the_other() -> None:
    """One table of six inputs xor another: 1,102 codels as one lookup."""
    draw = random.Random(3)
    first, second = ([draw.randrange(2) for _ in range(64)] for _ in range(2))
    table = "".join(str(a ^ b) for a in first for b in second)
    artifact = esolangs.generate("Piet", table)
    assert len(artifact.source.rows) * len(artifact.source.rows[0]) == 424
    for row in (0, 4095, *draw.sample(range(4096), 30)):
        assert artifact.evaluate(row_bits(row, 12)).answer == table[row]
    # Three tables of four inputs xored: 334 codels as two lookups.
    assert_three_parts("Piet", 238)


def test_two_numbers_are_read_in_step() -> None:
    assert_halves_in_step("Piet", 186, and_)
