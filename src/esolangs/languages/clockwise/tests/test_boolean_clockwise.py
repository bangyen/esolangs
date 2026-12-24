"""Covers :mod:`esolangs.languages.clockwise.generator`."""

import random
from unittest.mock import patch

import pytest

import esolangs
from esolangs import run
from esolangs.generation.projection import essential_inputs
from esolangs.generation.wrap import balance_score
from esolangs.languages.clockwise import generator as boolean
from esolangs.languages.clockwise.generator import (
    _balance,
    _clockwise_banded,
    _clockwise_flat,
    _merged_rails,
    clockwise,
)
from esolangs.runtime.io import ScriptedIO
from scripts.docs.evidence import construction_boundaries
from tests.support.analysis_support import assert_analysis_complement
from tests.support.evaluation import _evaluate
from tests.support.generator_support import (
    assert_saved_rows,
    assert_three_parts,
    assert_two_halves,
    assert_two_numbers,
)
from tests.support.witness_tables import parity, row_bits, witnesses


def run_clockwise(program: str, inputs: list[str] | list[int]) -> str:

    # Clockwise loads the complete character stream (7 bits per char).
    return run("Clockwise", program, stdin="".join(map(str, inputs))).unwrap().output


@pytest.mark.parametrize("n", [1, 3, 8])
@pytest.mark.parametrize("bit", ["0", "1"])
def test_constant_ring_reads_and_prints_without_a_lookup(
    n: int, bit: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    table = bit * (1 << n)
    default = boolean.clockwise(table)
    for program in (default, boolean.clockwise(table, 1), _balance(table, default)):
        assert program.count(".") == 7 * n
        assert "!" not in program
        for row in range(1 << n):
            assert run_clockwise(program, row_bits(row, n)) == bit
    with monkeypatch.context() as fault:
        other = str(1 - int(bit))
        fault.setattr(boolean, "constant_output", lambda _table: other)
        assert run_clockwise(boolean.clockwise(table), [0] * n) == other


def test_balanced_ring_for_at_most_one_input_has_the_square_size(
    subtests: pytest.Subtests,
) -> None:
    for table, size in [
        ("00", 35),
        ("11", 39),
        ("01", 39),
        ("0011", 59),
        ("00001111", 97),
    ]:
        with subtests.test(table=table, size=size):
            program = str(esolangs.generate("clockwise", table, balance=True).source)
            assert len(program) == size
            n = len(table).bit_length() - 1
            for row in range(1 << n):
                assert run_clockwise(program, row_bits(row, n)) == table[row]


@pytest.mark.parametrize("width", [None, 1, 20])
def test_trailing_inputs_are_read_after_the_two_entry_lookup(width: int | None) -> None:
    table = "0" * 128 + "1" * 128
    program = boolean.clockwise(table, width)
    assert program.count(".") == 56
    assert len(program) < 1000
    for row in range(256):
        assert run_clockwise(program, row_bits(row, 8)) == table[row]


@pytest.mark.parametrize("width", [None, 1, 20])
def test_return_reads_complete_exactly_one_rotation(width: int | None) -> None:
    from esolangs.languages.clockwise.interpreter import _Machine

    n = 8
    table = "".join(str(((row >> 7) ^ (row >> 6)) & 1) for row in range(256))
    program = boolean.clockwise(table, width)
    for row in range(256):
        io = ScriptedIO("".join(map(str, row_bits(row, n))))
        machine = _Machine(program.splitlines(), io)
        initial = machine.inp
        reads = 0
        steps = 0
        while not machine.halted:
            y, x = machine.state[:2]
            reads += machine.code[y][x] == "."
            machine.step()
            steps += 1
            assert steps < 100_000
        assert reads == 7 * n
        assert machine.inp == initial
        assert io.getvalue() == table[row]


class TestClockwise:
    @pytest.mark.medium
    def test_the_lookup_computes_every_row_at_five_and_six_inputs(self) -> None:
        """The indexed table answers two dense five- and six-input tables."""
        for n in (5, 6):
            size = 1 << n
            tables = (
                ("01101001" * (size // 8))[:size],
                "".join(str((i * 73 + i // 3) & 1) for i in range(size)),
            )
            for table in tables:
                program = boolean.clockwise(table)
                for combo in range(size):
                    assert run_clockwise(program, row_bits(combo, n)) == table[combo]

    @pytest.mark.parametrize("width", [None, 1])
    def test_every_run_reads_each_input_exactly_once(self, width: int | None) -> None:
        """Clockwise's input queue rotates, so a run must consume 7n bits."""
        from esolangs.languages.clockwise.interpreter import _Machine

        # A constant, and a table ignoring every input after the first.
        tables = [
            (n, table)
            for n in (1, 2, 3)
            for table in (
                "01101001"[: 2**n].ljust(2**n, "1"),
                "1" * 2**n,
                "0" * 2 ** (n - 1) + "1" * 2 ** (n - 1),
            )
        ]
        for n, table in tables:
            program = boolean.clockwise(table, width)
            for combo in range(2**n):
                machine = _Machine(
                    program.splitlines(),
                    ScriptedIO("".join(map(str, row_bits(combo, n)))),
                )
                start = machine.inp
                steps = 0
                while not machine.halted:
                    machine.step()
                    steps += 1
                    assert steps < 100_000, "run did not close the ring"
                assert machine.inp == start, (n, combo)

    def test_size_is_linear_in_the_table(self) -> None:
        """The folded lookup grows linearly above the layout cutoff."""
        with (
            patch.object(boolean, "_diagram", return_value=None),
            patch.object(boolean, "_merged", return_value=None),
            patch.object(boolean, "counted_lookup", return_value=None),
            patch.object(boolean, "signed_lookups", return_value=[]),
        ):
            sizes = [len(boolean.clockwise(_skewed(parity(n)))) for n in (8, 10, 12)]
        rise = (sizes[2] - sizes[1]) / (sizes[1] - sizes[0])
        assert 3.5 < rise < 4.4, sizes
        assert sizes[2] / 2**12 < 24, sizes


def _skewed(table: str) -> str:
    """Flip row 1: one of n rows with one set input, so no longer symmetric."""
    return table[0] + str(1 - int(table[1])) + table[2:]


def _narrow(n: int) -> str:
    """Two subtables a level, (a, b) -> (a + b, a + a): every input essential."""
    a, b = "01", "11"
    for _ in range(n - 1):
        a, b = a + b, a + a
    return a


def _area(program: str) -> int:
    return len(program.splitlines()) * max(map(len, program.splitlines()))


@pytest.mark.medium
def test_four_lane_cutoff() -> None:
    language = esolangs.Language("Clockwise")
    for witness in construction_boundaries(language.name)["four_lane_cutoff"]:
        n, table = witness.arity, witness.table()
        artifact = language.generate(table)
        assert isinstance(artifact.source, str)
        assert len(artifact.source.splitlines()) == (5 if n == 3 else 11)
        assert _area(artifact.source) == (330 if n == 3 else 484)
        assert_saved_rows(language, artifact, table, range(len(table)))
    # Four-lane layout skips ignored middle (input 3) and trailing (input 6) inputs.
    base = format(random.Random(1847).getrandbits(32), "032b")
    projected = "".join(
        base[
            ((r >> 6) & 1) << 4
            | ((r >> 5) & 1) << 3
            | ((r >> 4) & 1) << 2
            | ((r >> 2) & 1) << 1
            | ((r >> 1) & 1)
        ]
        for r in range(128)
    )
    program = boolean.clockwise(projected)
    assert len(program.splitlines()) == 11
    for row, expected in enumerate(projected):
        assert run_clockwise(program, row_bits(row, 7)) == expected


@pytest.mark.medium
def test_counted_lookup_and_diagram_preserve_each_input() -> None:
    """n=8 counting takes 1,125 cells; two subtables a level 805, 1,200 in 60 wide."""
    for table in (parity(8), "0" * 255 + "1", _narrow(8)):
        with (
            patch.object(boolean, "_diagram", return_value=None),
            patch.object(boolean, "_merged", return_value=None),
            patch.object(boolean, "split_chains", return_value=[]),
        ):
            assert _area(boolean.clockwise(table)) == (
                1125 if table != _narrow(8) else 2992
            )
        with patch.object(boolean, "_merged", return_value=None):
            assert _area(boolean.clockwise(table)) == 805
        program = boolean.clockwise(table)
        assert _area(program) == (770 if table == parity(8) else 805)
        for row, expected in enumerate(table):
            assert run_clockwise(program, row_bits(row, 8)) == expected
    # Past a width the blocks wrap into bands instead of losing the diagram.
    wrapped = boolean.clockwise(_narrow(8), 60)
    assert max(map(len, wrapped.splitlines())) <= 60
    assert _area(wrapped) == 1200
    for row, expected in enumerate(_narrow(8)):
        assert run_clockwise(wrapped, row_bits(row, 8)) == expected
    assert_analysis_complement("Clockwise", "subtree_ids", _narrow(5))


@pytest.mark.medium
def test_width_rotates_the_lookup_without_changing_answers(
    subtests: pytest.Subtests,
) -> None:
    """Both lookup orientations execute every row, including floor widths."""
    for width in [1, 3, 9, 10, 11, 20, 27, 80]:
        with subtests.test(width=width):
            for n in range(1, 7):
                table = ("01101001" * 8)[: 1 << n]
                plain = boolean.clockwise(table)
                program = esolangs.generate("Clockwise", table, width=width).source
                plain_width = max(map(len, plain.splitlines()))
                assert max(map(len, program.splitlines())) <= max(
                    width, min(plain_width, 2 if n <= 2 else 2 * n + 5)
                )
                if plain_width <= width:
                    assert program == plain
                for combo in range(1 << n):
                    assert run_clockwise(program, row_bits(combo, n)) == table[combo]


def test_rotated_lookup_size_is_linear() -> None:
    """Implicit padded rails keep rotation from rendering a filled rectangle."""
    sizes = [len(boolean.clockwise(parity(n), 1)) for n in (8, 10, 12)]
    assert sizes[2] / 2**12 < 24
    assert 3.5 < (sizes[2] - sizes[1]) / (sizes[1] - sizes[0]) < 4.4


@pytest.mark.medium
def test_entry_digit_prefix_executes_every_small_table() -> None:
    """The shared six bits precede lookup without carrying an index into it."""
    language = esolangs.Language("Clockwise")
    witnesses_at_cutoff = construction_boundaries(language.name)[
        "two_column_fallback_arity_cutoff"
    ]
    for witness in witnesses_at_cutoff:
        n, table = witness.arity, witness.table()
        with patch.object(
            boolean, "_clockwise_two_columns", wraps=boolean._clockwise_two_columns
        ) as narrow:
            artifact = language.generate(table, width=1)
        assert narrow.call_count == int(n == 2)
        restored = language.from_json(language.to_json(artifact))
        prepared = language.prepare(restored)
        for row, expected in enumerate(table):
            result = prepared.evaluate(row_bits(row, n))
            assert result.answer == expected
            assert result.observation.input_position == n

    assert max(map(len, boolean.clockwise("0110", 1).splitlines())) == 2
    for n in range(1, 4):
        for table in witnesses(n):
            program = boolean.clockwise(table, 1)
            for row, expected in enumerate(table):
                assert run_clockwise(program, row_bits(row, n)) == expected


def test_single_column_cannot_close_a_clockwise_ring() -> None:
    """A downward beam's next clockwise turn leaves the only column."""
    from esolangs.languages.clockwise.interpreter import _Machine

    machine = _Machine(["R", "R"], ScriptedIO(""))
    machine.step()
    machine.step()
    with pytest.raises(ValueError, match="ring is not closed"):
        machine.step()


@pytest.mark.parametrize("split", [1, 2, 3])
def test_banded_lookup_selects_a_strip_by_the_first_inputs(split: int) -> None:
    # The second input is ignored and the sixth trails: a head reads past
    # one and the rail reads the other.
    table = "".join(
        str((i >> 5) ^ (i >> 3) & 1 ^ (i >> 1) & (i >> 2) & 1) for i in range(64)
    )
    program = _clockwise_banded(table, split)
    assert _evaluate("Clockwise", program, inputs=6) == table
    # A positive control: dropping one entry's + flips that row alone.
    lines = program.splitlines()
    row, col = next(
        (r, c)
        for r, line in enumerate(lines)
        for c, ch in enumerate(line)
        if ch == "+" and lines[r - 1][c] == "!"
    )
    lines[row] = lines[row][:col] + " " + lines[row][col + 1 :]
    assert _evaluate("Clockwise", "\n".join(lines), inputs=6) != table


def test_balance_bands_a_random_table() -> None:
    table = format(random.Random(1847).getrandbits(256), "0256b")
    balanced = esolangs.generate("Clockwise", table, balance=True).source
    # 272 columns by default; selected strips fit a side of 174.
    assert (
        balance_score(balanced)[0]
        < 200
        < balance_score(esolangs.generate("Clockwise", table).source)[0]
    )


@pytest.mark.medium
def test_balance_split_rule_matches_the_split_search() -> None:
    """Oracle: the {k//3, k//3+1} contest is no wider than scanning every split."""
    rng = random.Random(5)
    for n in (4, 5, 6, 7, 8):
        table = format(rng.getrandbits(1 << n), f"0{1 << n}b")
        k = len(essential_inputs(table, n))
        searched = min(
            (_clockwise_banded(table, s) for s in range(1, k)), key=balance_score
        )
        rule = _balance(table, clockwise(table))
        assert balance_score(rule)[0] <= balance_score(searched)[0]


def test_parts_are_looked_up_one_after_the_other() -> None:
    """One table of six inputs xor another: 9,813 chars as one lookup."""
    assert_two_halves("Clockwise", 4_997)
    # Three tables of four inputs xored: 3,730 chars as two lookups.
    assert_three_parts("Clockwise", 2_156)


def test_two_numbers_are_walked_in_step() -> None:
    """Forced walks answer every row; two numbers sharing a 1 pin the size."""

    def merged(table: str, n: int) -> list[str]:
        entries, rails = _merged_rails(table)
        return [_clockwise_flat(entries, [7] * n, 0, rails)]

    assert_two_numbers("Clockwise", 20788, merged)
