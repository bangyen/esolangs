"""Piet's linear Boolean generator."""

import random
from dataclasses import replace
from itertools import pairwise, product
from unittest.mock import patch

import pytest

import esolangs
from esolangs import run
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.languages.piet.generator import piet as generate
from esolangs.languages.piet.generator.balance import _bounded_operations
from esolangs.languages.piet.tests.test_boolean_piet_raster_balance import TABLES, score
from esolangs.raster import Raster
from esolangs.runtime.io import ScriptedIO
from scripts.benchmark import WrittenState
from scripts.docs.evidence import construction_boundaries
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
def test_and_uses_two_reads_multiply_and_output(*, balanced: bool) -> None:
    program = esolangs.generate("Piet", "0001", balance=balanced).source
    assert isinstance(program, Raster)
    assert (len(program.rows[0]), len(program.rows)) == (6, 3)
    assert _evaluate("Piet", Raster.from_png(program.to_png()), inputs=2) == "0001"


@pytest.mark.parametrize("table", ["0001", "1000", "1110"])
@pytest.mark.parametrize("width", [None, 13])
def test_literal_product_keeps_ignored_inputs(table: str, width: int | None) -> None:
    from esolangs.languages.piet.generator.operations import _literal_product

    assert _literal_product("1", [], 2, summed=True) is None
    for expanded in (
        table + table,
        "".join(bit * 2 for bit in table),
        "".join(table[start : start + 2] * 2 for start in (0, 2)),
    ):
        program = generate(expanded, width=width)
        assert (
            _evaluate("Piet", Raster.from_png(program.to_png()), inputs=3) == expanded
        )


@pytest.mark.medium
def test_every_three_input_function_executes_through_png() -> None:
    _check_constants()
    _check_majority()
    _check_triples()
    total = 0
    for encoded in range(256):
        truth_table = f"{encoded:08b}"
        program = Raster.from_png(generate(truth_table).to_png())
        pixels = sum(map(len, program.rows))
        essential = essential_inputs(truth_table, 3)
        reduced = read_at(truth_table, essential, 3)
        parent_width = (
            18
            + 2 * len(reduced)
            + reduced.count("0")
            + 5 * len(essential)
            + 2 * (3 - len(essential))
        )
        assert pixels <= 3 * parent_width
        total += pixels
        for row in range(8):
            stdin = "".join(f"{bit}\n" for bit in f"{row:03b}")
            assert run("Piet", program, stdin=stdin).unwrap().output == truth_table[row]
    # Parent table lookup emitted 38,997 codels over this exhaustive corpus.
    # The halved lookup (retired 2026-10-28) held this at 34,062; storing the
    # complement past half zeros brings it to 33,882.
    # Majority and its complement now count their inputs.
    assert total == 33_633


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
    from esolangs.languages.piet.generator import operations
    from esolangs.languages.piet.shared import shared_bounds, shared_piet
    from tests.proofs.measurement import measure
    from tests.support.witness_tables import mod3_narrow

    table = mod3_narrow(8)
    image = shared_piet(table)
    assert image is not None
    # Compact chunks now beat the shared route here (867 against 990 codels).
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(
            "esolangs.languages.piet.generator.compact_strip", operations.strip
        )
        assert generate(table) == image
        assert shared_bounds(image, 8) == measure("Piet", table, written=True)
    assert _evaluate("Piet", Raster.from_png(image.to_png()), inputs=8) == table
    big = generate(mod3_narrow(16))
    assert len(big.rows) * len(big.rows[0]) == 2070
    # Positive control: the complement's route answers the complement.
    other = shared_piet(table.translate(str.maketrans("01", "10")))
    assert other is not None
    assert shared_bounds(other, 8) is not None
    assert _evaluate("Piet", other, inputs=8) != table


@pytest.mark.medium
@pytest.mark.parametrize("balanced", [False, True])
def test_larger_asymmetric_function_executes_through_png(*, balanced: bool) -> None:
    table = "".join(str(int(row in (0, 7, 31, 63))) for row in range(64))
    image = esolangs.generate("Piet", table, balance=balanced).source
    assert _evaluate("Piet", Raster.from_png(image.to_png()), inputs=6) == table


@pytest.mark.medium
def test_emitted_pixels_are_linear_in_the_table() -> None:
    _check_shared_route()
    _check_signature_witnesses()
    for inputs in range(1, 9):
        entries = 2**inputs
        program = generate("01" * (entries // 2) if entries > 1 else "0")
        assert len(program.rows) * len(program.rows[0]) <= 64 * entries
        assert len(program.to_png()) <= 110 * entries


def _check_signature_witnesses() -> None:
    """Check the first signature arity without drawing its losing raster."""
    from esolangs.generation.helpers import subtree_ids
    from esolangs.generation.projection import essential_inputs
    from esolangs.languages.piet.tests.formulas import source_witness, workspace_witness

    n = 20
    depth = (n + 1) // 2 + 2
    full = ((1 << n) + 2) // 3 - 1
    for witness, chunks in (
        (source_witness, {"000": full - (full + 1) // 2, "111": (full + 1) // 2}),
        (workspace_witness, {"001": full - (full - 1) // 4, "010": (full - 1) // 4}),
    ):
        table = witness(n)
        stored = [table[offset : offset + 3] for offset in range(0, 3 * full, 3)]
        assert {chunk: stored.count(chunk) for chunk in chunks} == chunks
        assert table[3 * full :] == "1"
        assert len(essential_inputs(table, n)) == n
        assert len(set(subtree_ids(table)[depth])) >= (1 << depth) - 2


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
@pytest.mark.parametrize(("n", "maximum"), [(1, 18), (2, 114), (3, 159)])
def test_small_area_maxima(n: int, maximum: int) -> None:
    rows = 1 << n
    assert (
        max(_codels(generate(f"{value:0{rows}b}")) for value in range(1 << rows))
        == maximum
    )


def test_retained_lookup_is_the_smaller_of_strip_and_fold() -> None:
    """The strip wins a tie, a fold only by strictly less area; folds from n=5."""
    from esolangs.languages.piet.generator import _generate, _smallest

    rng = random.Random(11)
    for bits in (2, 4, 5, 6):
        table = "".join(rng.choice("01") for _ in range(1 << bits))
        flat, chosen = _generate(table), _smallest(table)
        assert chosen.rows == flat.rows or _codels(chosen) < _codels(flat)
        if bits >= 5:
            assert _codels(chosen) < _codels(flat)
        assert _evaluate("Piet", chosen, inputs=bits) == table


def test_a_tied_retained_pack_loses_to_the_strip() -> None:
    """This n=4 table's least packed layout ties the strip's area exactly.

    The seeded tables in the race test above contain no tie, so the
    strip-wins-a-tie rule needs this witness: at equal area the
    default must be the strip itself, not the packed layout.
    """
    from esolangs.languages.piet.generator import _generate, _smallest

    table = "1111000111100010"
    assert _smallest(table).rows == _generate(table).rows
    assert _evaluate("Piet", generate(table), inputs=4) == table


def test_constant_half_tables_run() -> None:
    """All four constant-half shapes at n=6 execute."""
    rng = random.Random(3)
    half = "".join(rng.choice("01") for _ in range(32))
    for table in (half + "0" * 32, half + "1" * 32, "0" * 32 + half, "1" * 32 + half):
        assert _evaluate("Piet", generate(table), inputs=6) == table


@pytest.mark.parametrize("truth_table", ["", "0", "1", "010", "0121"])
def test_invalid_truth_table_is_rejected(truth_table: str) -> None:
    with pytest.raises(ValueError, match="truth table"):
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
@pytest.mark.parametrize("table", [*TABLES, "10010110", "00000001", "01011010"])
def test_piet_balance_matches_rendered_width_oracle(table: str) -> None:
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
def test_compact_folds_execute_without_growing() -> None:
    from esolangs.languages.piet.generator.balance import _balanced_plan

    total = 0
    for inputs in range(1, 4):
        for encoded in range(2 ** (2**inputs)):
            table = f"{encoded:0{2**inputs}b}"
            default = generate(table)
            operations = _bounded_operations(table)
            cells = sum(operation.size for operation in operations)
            old = _balanced_plan(operations, cells, score(default)[0], compact=False)
            ceiling = min(old.score(), score(default))[1]
            image = esolangs.generate("Piet", table, balance=True).source
            assert score(image)[1] <= ceiling
            assert (
                _evaluate("Piet", Raster.from_png(image.to_png()), inputs=inputs)
                == table
            )
            if inputs == 3:
                total += score(image)[1]
    # 40,868 under |width - height| first; max(width, height) first: 40,574.
    # The sum form and complemented lookup (2026-10-28): 40,256.
    assert total == 39_965


@pytest.mark.parametrize("width", [13, 19, 30])
def test_compact_turns_and_halt_execute(width: int) -> None:
    table = "00010111"
    image = esolangs.generate("Piet", table, width=width).source
    assert _evaluate("Piet", Raster.from_png(image.to_png()), inputs=3) == table


def test_compact_majority_is_smaller() -> None:
    image = esolangs.generate("Piet", "00010111", balance=True).source
    assert (len(image.rows[0]), len(image.rows)) == (13, 3)


def _check_majority() -> None:
    from checks.certification.resource_evidence import resource_bounds
    from esolangs.languages.piet.interpreter import _Machine

    bounds = resource_bounds("Piet")
    bound_area = bounds["scaling"].formula
    bound_steps = bounds["execution"].formula
    bound_written = bounds["workspace"].formula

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
                if not options:
                    assert _codels(image) <= bound_area(n, image)
                    most_steps = bound_steps(n, image)
                    most_written = bound_written(n, image)
                for row in (0, 1, (1 << n) // 3, (1 << n) - 1):
                    io = ReadFirstIO("\n".join(f"{row:0{n}b}") + "\n7\n", expected=n)
                    machine = _Machine(image, io, scale=scale)
                    written = WrittenState(machine.workspace_snapshot())
                    steps = count_steps(machine, 9999, written=written)
                    assert io.getvalue() == table[row]
                    assert io.reads == n
                    assert io.past_end == 0
                    assert io.input_token() == "7"
                    if not options:
                        assert steps <= most_steps
                        assert written.bits <= most_written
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
            steps = count_steps(machine, 9999)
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
                + (2 * n + 3 - int(bit)).bit_length()
                + (2 * n - 1).bit_length()
                + n.bit_length()
            )
            for options in ({}, {"width": 1}, {"balance": True}):
                program = esolangs.generate("Piet", bit * (1 << n), **options).source
                if not options:
                    assert len(program.rows) * len(
                        program.rows[0]
                    ) <= 6 * n + 12 - 3 * int(bit)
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


def _check_triples() -> None:
    """Exercise the command-admitted strip, polarity and ignored-input layouts."""
    from checks.certification.resource_evidence import resource_bounds
    from esolangs.languages.piet import generator as boolean
    from esolangs.languages.piet.generator import _INITIAL, _chunks, _next_colour, strip
    from esolangs.languages.piet.interpreter import _Machine
    from esolangs.languages.piet.tests.formulas import _projected_steps

    language = esolangs.Language("Piet")
    for witness in construction_boundaries("Piet")[
        "triple_strip_essential_arity_cutoff"
    ]:
        n, table = witness.arity, witness.table()
        with patch.object(boolean, "_chunks", wraps=boolean._chunks) as chunks:
            artifact = language.generate(table)
        assert chunks.call_count == (2 if n == 4 else 0)
        restored = language.from_json(language.to_json(artifact))
        prepared = language.prepare(restored)
        for row, expected in enumerate(table):
            result = prepared.evaluate([int(bit) for bit in f"{row:0{n}b}"])
            assert result.answer == expected
            assert result.observation.input_reads == n

    bounds = resource_bounds("Piet")
    bound_area = bounds["scaling"].formula
    bound_steps = bounds["execution"].formula
    bound_written = bounds["workspace"].formula
    for n in (4, 5, 6):
        assert _projected_steps(n) <= bound_steps(n, "")
    assert bound_steps(7, "") >= 71 + 11 * 7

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
                if not options:
                    assert _codels(image) <= bound_area(n, image)
                    most_steps = bound_steps(n, image)
                    most_written = bound_written(n, image)
                for row in (0, (1 << n) // 3, (1 << n) - 1):
                    io = ScriptedIO("\n".join(f"{row:0{n}b}") + "\n7\n")
                    machine = _Machine(image, io, scale=1)
                    written = WrittenState(machine.workspace_snapshot())
                    steps = count_steps(machine, 9999, written=written)
                    assert io.getvalue() == truth_table[row]
                    assert io.reads == n
                    assert io.past_end == 0
                    assert io.input_token() == "7"
                    if not options:
                        assert steps <= most_steps
                        assert written.bits <= most_written
    # The divisor is essential: modulo3 cannot decode three packed bits.
    table = "00110110"
    operations = _chunks(table, [0, 1, 2], 3, flip=False)
    good = strip(operations, _INITIAL, _next_colour)
    assert _evaluate("Piet", good, inputs=3) == table
