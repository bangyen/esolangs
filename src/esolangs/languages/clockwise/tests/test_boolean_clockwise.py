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
    _four_quarters,
    _shared_lanes,
    _there_and_back,
)
from esolangs.languages.clockwise.quarters import four_quarters
from esolangs.runtime.io import ScriptedIO
from scripts.docs.evidence import construction_boundaries
from tests.support.evaluation import _evaluate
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
    for program in (default, boolean.clockwise(table, 1), _balance(table)):
        assert program.count(".") == 7 * n
        assert "!" not in program
        for row in range(1 << n):
            assert run_clockwise(program, row_bits(row, n)) == bit
    with monkeypatch.context() as fault:
        other = str(1 - int(bit))
        fault.setattr(boolean, "constant_output", lambda _table: other)
        assert run_clockwise(boolean.clockwise(table), [0] * n) == other


def test_balanced_ring_for_a_constant_has_the_square_size(
    subtests: pytest.Subtests,
) -> None:
    for table, size in [
        ("00", 35),
        ("11", 39),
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


def _on(kept: tuple[int, ...], n: int) -> str:
    """Return a random table of the inputs ``kept``, among ``n``."""
    base = random.Random(5).getrandbits(1 << len(kept))
    return "".join(
        str(base >> sum((r >> n - 1 - i & 1) << at for at, i in enumerate(kept)) & 1)
        for r in range(1 << n)
    )


@pytest.mark.parametrize(
    "kept",
    # Trailing, leading, middle and last alone; every second one; round the end.
    [
        (0, 1, 2, 3, 4),
        (1, 2, 3, 4, 5),
        (0, 2, 3, 4),
        (0, 1, 2, 5),
        (0, 2, 4, 5),
        (1, 5),
    ],
)
def test_one_countdown_serves_the_ring_and_the_table(kept: tuple[int, ...]) -> None:
    """All inputs but the last read stand evenly round the end, in five rows."""
    table = _on(kept, 6)
    program = _there_and_back(table, 6, list(kept))
    assert program is not None
    assert len(program.splitlines()) == 5
    for row, expected in enumerate(table):
        assert run_clockwise(program, row_bits(row, 6)) == expected
    assert _there_and_back("01" * 32, 6, [0, 1, 3, 4]) is None
    assert _there_and_back("01" * 32, 6, [5]) is None


@pytest.mark.parametrize("seed", [1847, 1848])
def test_two_halves_share_the_lanes(seed: int) -> None:
    """Half a table each side of the lanes, in eight rows; every input must count."""
    table = format(random.Random(seed).getrandbits(128), "0128b")
    program = _shared_lanes(table, 7, list(range(7)))
    assert program is not None
    assert len(program.splitlines()) == 8
    for row, expected in enumerate(table):
        assert run_clockwise(program, row_bits(row, 7)) == expected
    assert _shared_lanes(_on((0, 1, 2, 3, 4, 6), 7), 7, [0, 1, 2, 3, 4, 6]) is None


def test_one_entry_table_shares_the_lanes() -> None:
    """The race test's crash: a 16-row table with one 1, its column loop forced."""
    table = "0" * 15 + "1"
    program = _shared_lanes(table, 4, [0, 1, 2, 3])
    assert program is not None
    for row, expected in enumerate(table):
        assert run_clockwise(program, row_bits(row, 4)) == expected


@pytest.mark.parametrize(
    "table",
    [
        format(random.Random(1847).getrandbits(128), "0128b"),
        format(random.Random(1848).getrandbits(32), "032b"),
        # One 1, all 0s but the upper half: constants only, crossings forced.
        "0" * 31 + "1" + "0" * 32,
        "1" * 64 + "0" * 64,
    ],
)
def test_four_quarters_share_the_lanes(table: str) -> None:
    """A quarter each side's two countdowns, in 13 rows; raced only past its bound."""
    inputs = len(table).bit_length() - 1
    program = four_quarters(table)
    assert len(program.splitlines()) == 13
    for row, expected in enumerate(table):
        assert run_clockwise(program, row_bits(row, inputs)) == expected
    used = list(range(inputs))
    assert _four_quarters(table, inputs, used, 10**6) == program
    assert _four_quarters(table, inputs, used, 13 * (3 * len(table) // 8 + 100)) is None
    assert _four_quarters(table, inputs, used[1:], 10**6) is None


@pytest.mark.parametrize(("kept", "rows"), [((0, 1, 3, 4), 8), ((0, 2, 3, 4), 9)])
def test_scattered_ignored_inputs_keep_the_gadgets(
    kept: tuple[int, ...], rows: int
) -> None:
    """One ring where the reads before the last are alike, else a gadget an input."""
    table = _on(kept, 7)
    program = boolean.clockwise(table)
    assert len(program.splitlines()) == rows
    for row, expected in enumerate(table):
        assert run_clockwise(program, row_bits(row, 7)) == expected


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
        rule = _balance(table)
        assert balance_score(rule)[0] <= balance_score(searched)[0]
