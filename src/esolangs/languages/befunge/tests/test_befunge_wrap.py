"""Befunge's folded header addresses the table below its steering rows."""

import math
import random
from collections.abc import Callable
from pathlib import Path
from unittest.mock import patch

import pytest

import esolangs
from esolangs import Language, run
from esolangs.generation.token_balance import CELL_ASPECT
from esolangs.generation.wrap import balance_score
from esolangs.languages.befunge import generator as boolean
from esolangs.languages.befunge.generator import (
    _BOUND_NARROW,
    _BOUND_PACKED,
    _BOUND_WIDE,
    _BREAKS,
    _byte8,
    _inlined,
    _min_columns,
    _packed_count,
    _plain_befunge,
    _row_keyed,
    balance_befunge,
    befunge,
)
from scripts.docs.evidence import construction_boundaries
from tests.support.cli_support import call_main
from tests.support.generator_support import (
    constant_layouts,
    constant_runs,
    evaluate_generated,
)
from tests.support.witness_tables import row_bits


@pytest.mark.parametrize("inputs", [1, 4, 13])
# 80 builds what None does.
@pytest.mark.parametrize("width", [1, 5, None])
def test_befunge_folded_header_reads_the_table(inputs: int, width: int | None) -> None:
    rng = random.Random(inputs)
    table = "".join(str(rng.randrange(2)) for _ in range(1 << inputs))
    program = esolangs.generate("Befunge", table, width=width).source
    lines = program.splitlines()
    floor = max(map(len, befunge(table, 1).splitlines()))
    assert max(map(len, lines)) <= max(80 if width is None else width, floor)
    assert max(map(len, lines)) <= 80
    assert len(lines) <= 25
    rows = (
        range(len(table))
        if inputs <= 5
        else [0, 1, 11, 27, len(table) // 2, len(table) - 2, len(table) - 1]
    )
    for row in rows:
        bits = [int(bit) for bit in format(row, f"0{inputs}b")]
        stdin = esolangs.encode_inputs("Befunge", bits)
        assert (
            run("Befunge", program, stdin=stdin).unwrap().output.strip() == table[row]
        )


def test_befunge_keeps_a_header_that_already_fits() -> None:
    _check_constants()
    table = "01101001"
    wide = befunge(table, 80)
    # The direct nibble lookup keeps its header over one data row.
    assert len(wide.splitlines()) == 2
    assert befunge(table, 5) != wide


def test_eighty_answers_are_one_row_and_more_are_packed() -> None:
    _check_walks()
    assert befunge(_seeded(6)).count("\n") <= 1
    # Eight answers a byte keep n=7 on the code's row since 2026-12-28; n=8's
    # 32 bytes moved below it when the answer became a character (2026-12-30).
    assert befunge(_seeded(7)).count("\n") == 0
    assert befunge(_seeded(8)).count("\n") == 1
    assert befunge(_seeded(10)).count("\n") > 1
    # n=9's 64 bytes are one row below the code; the folded header it had
    # is test_a_folded_header_leaves_no_empty_row's.
    assert befunge(_seeded(9)).count("\n") == 1


@pytest.mark.parametrize("width", [None, 1])
def test_befunge_refuses_a_table_larger_than_the_torus(width: int | None) -> None:
    language = esolangs.Language("Befunge")
    admitted, refused = construction_boundaries("Befunge")["torus_input_cap"]
    table = admitted.table()
    artifact = language.generate(table, width=width)
    restored = language.from_json(language.to_json(artifact))
    prepared = language.prepare(restored)
    for row in (0, 1, len(table) // 2, len(table) - 1):
        result = prepared.evaluate(row_bits(row, admitted.arity))
        assert result.answer == table[row]
        assert result.observation.input_reads == admitted.arity
    with pytest.raises(esolangs.GeneratorCapError, match="at most thirteen inputs"):
        language.generate(refused.table(), width=width)


@pytest.mark.slow
@pytest.mark.parametrize("inputs", [11, 12, 13])
@pytest.mark.parametrize("width", [1, None])
def test_packed_lookup_answers_every_row(inputs: int, width: int | None) -> None:
    rng = random.Random(inputs)
    table = "".join(str(rng.randrange(2)) for _ in range(1 << inputs))
    program = esolangs.generate("Befunge", table, width=width).source
    # Each cell is a byte, and none breaks a line; a requested width keeps
    # the packed cells, which control no terminal either.
    assert max(program) <= "\xff"
    assert len(program.splitlines()) == program.count("\n") + 1
    if width is not None:
        assert all(c.isprintable() or c in "\n\xa0\xad" for c in program)
    prepared = esolangs.prepare("Befunge", program)
    limits = esolangs.ExecutionLimits(max_steps=500)
    for row, expected in enumerate(table):
        bits = [int(bit) for bit in f"{row:0{inputs}b}"]
        stdin = esolangs.encode_inputs("Befunge", bits)
        assert (
            prepared.run(stdin=stdin, limits=limits).unwrap().output.strip() == expected
        )


@pytest.mark.parametrize("inputs", [11, 12, 13])
@pytest.mark.parametrize("kind", ["zero", "one", "parity"])
def test_packed_lookup_controls_and_balance(inputs: int, kind: str) -> None:
    table = "".join(
        str(row.bit_count() % 2) if kind == "parity" else str(int(kind == "one"))
        for row in range(1 << inputs)
    )
    program = esolangs.generate("Befunge", table, balance=True).source
    assert max(program) <= "\xff"
    assert len(program.splitlines()) <= 25
    assert max(map(len, program.splitlines())) <= 80
    for row in (0, 1, 5, 6, 479, 480, len(table) - 1):
        bits = [int(bit) for bit in f"{row:0{inputs}b}"]
        stdin = esolangs.encode_inputs("Befunge", bits)
        assert (
            run(
                "Befunge",
                program,
                stdin=stdin,
                limits=esolangs.ExecutionLimits(max_steps=500),
            )
            .unwrap()
            .output.strip()
            == table[row]
        )


def test_width_one_and_balance_cross_the_packing_cutoff() -> None:
    for witness in construction_boundaries("Befunge")["plain_to_mandatory_packing"]:
        n, table = witness.arity, witness.table()
        language = esolangs.Language("Befunge")
        for options in ({"width": 1}, {"balance": True}):
            with patch.object(
                boolean, "_plain_befunge", wraps=boolean._plain_befunge
            ) as plain:
                artifact = language.generate(table, **options)
            assert bool(plain.call_count) == (n == 10)
            restored = language.from_json(language.to_json(artifact))
            prepared = language.prepare(restored)
            for row in (0, 5, 6, 479, 480, len(table) - 1):
                result = prepared.evaluate(row_bits(row, n))
                assert result.answer == table[row]


def test_befunge_balance_rejects_oversized_table() -> None:
    with pytest.raises(ValueError, match="at most thirteen inputs"):
        balance_befunge("0" * 16384, "")


@pytest.mark.parametrize("inputs", range(2, 14, 3))
def test_balance_crossing_neighbours_match_the_wider_sweep(inputs: int) -> None:
    """Offsets -1..2 from the crossing tie the old -1..4 window on every layout."""
    table = _seeded(inputs)
    count = 1 << inputs
    layouts = [(5 * inputs + _BOUND_NARROW, 4, 9), (5 * inputs + _BOUND_WIDE, 10, 80)]
    if inputs > 10:
        count = _packed_count(count)
        layouts = [(5 * inputs + _BOUND_PACKED, 10, 80)]
    for bound, low, high in layouts:
        floor = max(low, _min_columns(count, bound))
        if floor > high:
            continue
        side = math.isqrt(CELL_ASPECT * (count + bound) - 1) + 1

        found = [
            [
                balance_score(befunge(table, min(high, max(floor, side + off))))
                for off in offsets
            ]
            for offsets in (range(-1, 3), range(-1, 2 * CELL_ASPECT + 1))
        ]
        assert min(found[0]) == min(found[1])


def _seeded(inputs: int) -> str:
    rng = random.Random(inputs)
    return "".join(rng.choice("01") for _ in range(1 << inputs))


def _shape(program: str) -> tuple[int, int, int]:
    rows = program.splitlines()
    return len(program), len(rows), max(map(len, rows))


@pytest.mark.parametrize(
    ("inputs", "width", "shape"),
    [
        (1, 11, (7, 1, 7)),  # this seed is constant; no lookup header
        (4, 20, (34, 2, 17)),
        (7, 1, (141, 18, 7)),  # the seven divisors in one row
        (11, 1, (435, 22, 19)),  # the packed count's ceiling sets 19 columns
        (13, 1, (1316, 23, 58)),  # the packed lookup's row floor
    ],
)
def test_requested_width_builds_the_exact_grid(
    inputs: int, width: int, shape: tuple[int, int, int]
) -> None:
    program = esolangs.generate("Befunge", _seeded(inputs), width=width).source
    assert _shape(program) == shape


@pytest.mark.parametrize(
    ("table", "shape"),
    [
        ("1" * 16, (23, 3, 7)),
        ("0010001010001001", (53, 6, 8)),
        (_seeded(6), (102, 8, 13)),
        (_seeded(7), (112, 7, 16)),
        (_seeded(11), (426, 15, 28)),
    ],
)
def test_balanced_grid_is_the_smallest_square(
    table: str, shape: tuple[int, int, int]
) -> None:
    program = esolangs.generate("Befunge", table, balance=True).source
    assert _shape(program) == shape


def test_the_plain_build_never_exceeds_the_torus_width() -> None:
    # The _seeded(10) header is 82 cells: the fit check's cap at the
    # torus width sends it to the folded build (1,111 cells) instead of
    # emitting a row the 80-wide playfield would refuse.
    program = _plain_befunge(_seeded(10), "&\\2*+" * 10, 81)
    assert _shape(program) == (1110, 14, 80)


def test_the_packed_grid_wins_wherever_it_fits_the_request() -> None:
    # The plain grid is 17 rows of 77, so a width of 80 takes 3 packed rows of 80.
    assert _shape(befunge(_seeded(9), 80))[1:] == (3, 80)


def test_a_header_exactly_as_wide_as_the_request_stays_plain() -> None:
    # The native constant header is exactly 13 cells; equality stays plain.
    assert befunge("0" * 16, 13) == "&$&$&$&$68*,@"


@pytest.mark.parametrize("width", [81, 1000])
def test_a_width_beyond_the_torus_still_fits_it(width: int) -> None:
    table = _seeded(11)
    program = esolangs.generate("Befunge", table, width=width).source
    assert max(map(len, program.splitlines())) <= 80
    for row in (0, 1, 2047):
        bits = [int(bit) for bit in f"{row:011b}"]
        stdin = esolangs.encode_inputs("Befunge", bits)
        assert (
            run(
                "Befunge",
                program,
                stdin=stdin,
                limits=esolangs.ExecutionLimits(max_steps=500),
            )
            .unwrap()
            .output.strip()
            == table[row]
        )


def _constant_peak(n: int, bit: str) -> int:
    """The cursor and input count, plus the factors of the answer's code: 6*8 or 7*7."""
    return 2 + (2 * n + 4).bit_length() + (2 * n - 1).bit_length() + 6 - int(bit)


def _check_constants() -> None:
    from esolangs.languages.befunge import generator

    assert not hasattr(generator, "MAX_INPUTS")
    from esolangs.languages.befunge.interpreter import _Machine

    for n in range(1, 14):
        for bit in "01":
            for options in ({}, {"width": 1}, {"balance": True}):
                program = esolangs.generate("Befunge", bit * (1 << n), **options).source
                if not options:
                    assert len(program) == 2 * n + 5
                peak = 0
                for steps, written in constant_runs(
                    "Befunge",
                    lambda program, io: _Machine(program.splitlines(), io),
                    program,
                    n,
                    bit,
                    limit=1000,
                    token=True,
                    strip=True,
                ):
                    if not options:
                        assert steps == 2 * n + 5
                        assert written <= _constant_peak(n, bit)
                        peak = max(peak, written)
                if not options:
                    assert peak == _constant_peak(n, bit)

            for source in constant_layouts(
                befunge, balance_befunge, bit * (1 << n)
            ).values():
                rows = source.splitlines()
                assert len(rows) <= 25
                assert max(map(len, rows)) <= 80


@pytest.mark.medium
def test_packed_header_reserves_a_two_digit_offset() -> None:
    for width in (10, 11, 12, 13):
        table = "".join(str(row.bit_count() % 2) for row in range(256))
        program = befunge(table, width)
        assert len(program.splitlines()) <= 25
        for row, expected in enumerate(table):
            stdin = esolangs.encode_inputs("Befunge", list(map(int, f"{row:08b}")))
            assert (
                run("Befunge", program, stdin=stdin).unwrap().output.strip() == expected
            )


def test_a_folded_header_leaves_no_empty_row() -> None:
    """The row count in the header is the count it folds to, not a bound.

    A bound left n=4 and 5 balanced with an empty row, 12-14% of the area.
    """
    for n in range(2, 9):
        table = _seeded(n)
        for options in ({"balance": True}, *({"width": w} for w in (1, 8, 10, 16))):
            artifact = esolangs.generate("Befunge", table, **options)
            assert all(artifact.source.split("\n")), (n, options)
            for row in (0, len(table) // 3, len(table) - 1):
                assert artifact.evaluate(row_bits(row, n)).answer == table[row]


def _check_walks() -> None:
    """Two adjacent ones, and runs of ones by threes, at n=10.

    At n=8 a byte grid on the code's row, 77, takes both.
    """
    for rule, size in (
        (lambda row: row & row >> 1 > 0, 92),
        (lambda row: (row & ~(row >> 1)).bit_count() % 3 == 1, 101),
    ):
        table = "".join(str(int(rule(row))) for row in range(1024))
        assert esolangs.generate("Befunge", table).source.startswith('"!"&+1g')
        assert len(esolangs.generate("Befunge", table).source) == size
        assert evaluate_generated("Befunge", table) == table
    # The third of eight inputs is ignored; the rest have two adjacent ones.
    kept = [row >> 6 << 5 | row & 31 for row in range(256)]
    table = "".join(str(int(row & row >> 1 > 0)) for row in kept)
    assert evaluate_generated("Befunge", table) == table


def test_a_sum_decides_a_comparison() -> None:
    """a < b, by a's bits less b's: four inputs a side and an ignored one between."""
    table = "".join(str(int(row >> 5 < (row & 15))) for row in range(512))
    weights, projected = boolean._projected(table, 9)[0]
    source = boolean._summed(weights, projected)
    assert source is not None
    assert source.count("\n") == 1
    assert "-" in source.splitlines()[0]
    for row in range(0, 512, 7):
        stdin = esolangs.encode_inputs("Befunge", row_bits(row, 9))
        output = run("Befunge", source, stdin=stdin).unwrap().output
        assert esolangs.read_answer("Befunge", output) == table[row]
    # A byte grid on the code's row was smaller from 2026-12-28; since the
    # answer is a character (2026-12-30) the sum is the generated program.
    assert esolangs.generate("Befunge", table).source == source
    assert evaluate_generated("Befunge", table) == table


def _drawn(inputs: int, seed: int) -> str:
    return f"{random.Random(seed).getrandbits(1 << inputs):0{1 << inputs}b}"


@pytest.mark.medium
@pytest.mark.parametrize(
    ("inputs", "seed", "holds"),
    [
        # A byte cell at ESC (27), a control character.
        (6, 0, lambda grid: "\x1b" in grid),
        # A data row that ends in a space, which a file may lose.
        (9, 231, lambda grid: any(row.endswith(" ") for row in grid.split("\n"))),
    ],
)
def test_a_byte_grid_answers_alike_from_a_file_and_the_cli(
    inputs: int,
    seed: int,
    holds: Callable[[str], bool],
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    table = _drawn(inputs, seed)
    grid = str(esolangs.generate("Befunge", table).source)
    assert holds(grid)
    path = tmp_path / "grid.bf"
    path.write_text(grid, encoding="utf-8", newline="")
    reread = path.read_text(encoding="utf-8")
    api = Language("Befunge")
    loaded = api.from_file(path, normalize=True)
    for row in random.Random(seed).sample(range(1 << inputs), 24):
        stdin = esolangs.encode_inputs("Befunge", row_bits(row, inputs))
        answers = [
            run("Befunge", source, stdin=stdin).unwrap().output
            for source in (grid, reread)
        ]
        answers.append(api.run(loaded, stdin=stdin).unwrap().output)
        answers.append(call_main(["run", "Befunge", str(path)], capsys, stdin=stdin))
        assert [esolangs.read_answer("Befunge", out) for out in answers] == [
            table[row]
        ] * 4


def test_the_byte_offset_skips_every_line_break() -> None:
    # Every splitlines break among the bytes 0..255, and no other.
    assert {
        code for code in range(256) if len(f"a{chr(code)}b".splitlines()) > 1
    } == _BREAKS
    # Rows 4 and 6 make the first byte 0b1010, a line feed, so it is offset.
    table = "00001010" + "0" * 56
    grids = _byte8((1,) * 6, table)
    assert grids
    assert all(grid.split("\n") == grid.splitlines() for grid in grids)
    assert all("1g1+&1+/" in grid or "0g1+&1+/" in grid for grid in grids)
    assert evaluate_generated("Befunge", table) == table


def test_a_byte_row_with_no_free_offset_has_no_lookup() -> None:
    # Each offset 0..255 is a break or puts one in a cell of row 0's bytes.
    words = [0, 4, 8, 12, 33, 37, 44, 65, 69, 73, 77, 98, 102, 106, 110, 150, 175]
    words += [183, 139, 171, 179, 204, 208, 212, 216, 114, 252, 135, 142, 146]
    words += [219, 223, 227, 248, 29, 62, 187, 21, 25, 58, 118]
    taken = {(word - code) % 256 for word in words for code in _BREAKS}
    assert taken | _BREAKS == set(range(256))
    words += [0] * (128 - len(words))
    shifts = [(low >> 2) + 2 * (low >> 1 & 1) + 4 * (low & 1) for low in range(8)]
    table = "".join(str(word >> shift & 1) for word in words for shift in shifts)
    assert _row_keyed((1,) * 10, table) == []


@pytest.mark.medium
def test_a_byte_row_keeps_its_own_offset_at_column_64() -> None:
    table = _drawn(12, 1847)
    (grid,) = _row_keyed((1,) * 12, table)
    code, *rows = grid.split("\n")
    assert '1+:"@"\\g\\' in code
    assert code.endswith("&1+:*:*/2%68*+,@")
    assert len(rows) == 8
    assert {len(row) for row in rows} == {65}
    assert not _BREAKS & {ord(row[64]) for row in rows}
    assert evaluate_generated("Befunge", table) == table


def test_short_data_shares_the_code_row() -> None:
    table = _drawn(6, 3)
    row = _inlined(lambda column: f"&2*&+{column}+0g,@", table)
    assert row is not None
    assert "\n" not in row
    assert row.endswith(table)
    assert _inlined(lambda column: "&" * 40 + f"{column}+0g,@", table) is None
    assert evaluate_generated("Befunge", table) == table
