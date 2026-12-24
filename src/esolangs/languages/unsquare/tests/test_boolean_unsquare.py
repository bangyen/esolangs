"""unsquare generator tests."""

from unittest.mock import patch

import pytest

from esolangs.languages.unsquare import generator as boolean
from tests.generators.boolean_runners import _runner
from tests.support.analysis_support import assert_analysis_complement
from tests.support.event_io import ReadFirstIO
from tests.support.generator_support import (
    assert_constant_output,
    constant_programs,
)
from tests.support.witness_tables import witnesses

run_unsquare = _runner("unsquare")


class TestUnsquare:
    """The table lives on the stack; the reads pop down to the answer."""

    @staticmethod
    def _rows(table: str) -> list[str]:
        """Every row of ``table`` as the generated program answers it."""
        n = (len(table) - 1).bit_length()
        program = boolean.unsquare(table)
        return [
            run_unsquare(program, list(format(row, f"0{n}b"))) for row in range(2**n)
        ]

    def test_program_shape(self) -> None:
        """The table is pushed first, then one read an input, then the print."""
        _check_constants()
        with patch.object(boolean, "signed_sums", return_value=[]):
            program = boolean.unsquare("0100")
        assert program.startswith("OOIO")  # the table, reversed, one cell a row
        assert program.count("i") == 2  # one read an input
        assert program.endswith("o")

        for value in range(256):
            assert boolean.unsquare(format(value, "08b")).count("i") == 3

    @pytest.mark.medium
    def test_one_push_and_one_pop_a_row(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Size is the table plus its addressing, not a tree over it."""
        # The state walk is shorter on these narrow tables; off for the pins.
        monkeypatch.setattr(boolean, "_walked", lambda *_: None)
        _check_shared_route()
        # The table's inputs interchange in two classes; this pins the lookup.
        monkeypatch.setattr(boolean, "signed_sums", lambda _lookup: [])
        for n in range(2, 11):
            table = "".join("01"[(row * row) % 3 % 2] for row in range(2**n))
            size = len(boolean.unsquare(table))
            d = max(0, (n - 3) // 2)
            assert size == 2**n + 2 ** (n - d) + 16 * (2**d - 1) + 8 * (n - d) + 26, n

    @pytest.mark.medium
    def test_every_row_of_every_small_table(self) -> None:
        """The witness tables at n <= 3, every row executed."""
        for n in (1, 2, 3):
            for table in witnesses(n):
                assert "".join(self._rows(table)) == table, table

    def test_inessential_inputs_cost_a_read_not_a_table(self) -> None:
        """An ignored input is consumed by ``iA`` and never widens the table."""
        program = boolean.unsquare("01010101")  # depends on the last input alone
        assert program.count("i") == 3
        assert program.startswith("IOiA")  # two cells, then the first skip
        assert "".join(self._rows("01010101")) == "01010101"

    def test_the_program_is_only_unsquare_commands(self) -> None:
        """Only the characters Unsquare reads are emitted."""
        for table in ("10", "0110", "0001", "11111110"):
            assert set(boolean.unsquare(table)) <= set("+-<>AIOPiox"), table

    @pytest.mark.parametrize("tail", ["0" * 32, "1" * 31 + "0", "0" * 31 + "1"])
    def test_a_long_run_of_cells_is_a_loop_and_runs(self, tail: str) -> None:
        """Even and odd runs, both entries, in front of and behind other cells."""
        table = "01101001100101101001011001101001" + tail
        # The low five inputs interchange, so the shipped program counts them.
        assert "OA+" in boolean._runs(table[::-1])
        assert self._rows(table) == list(table)


def _check_constants() -> None:
    assert_analysis_complement("Unsquare", "input_weights")
    from esolangs.languages.unsquare.interpreter import run

    for n, bit, _options, program in constant_programs("Unsquare", range(1, 13)):
        for row in ("0" * n, "1" * n):
            io = ReadFirstIO(row + "7", expected=n)
            assert_constant_output(run, program, io, bit, n)
            assert io.input_char() == ord("7")


def _check_shared_route() -> None:
    """The shared route answers, its bounds are exact, and each move counts."""
    import esolangs
    from esolangs.languages.unsquare.shared import shared_bounds, shared_unsquare
    from tests.proofs.measurement import measure
    from tests.support.witness_tables import (
        mod3_narrow,
        narrow_automaton,
        parity,
        structured,
    )

    for table in (mod3_narrow(10), parity(10)):
        program = shared_unsquare(table)
        assert program is not None
        # Both have interchangeable inputs, so the counted lookup ships them.
        assert len(esolangs.generate("Unsquare", table).source) < len(program)
        rows = "".join(
            run_unsquare(program, list(format(row, "010b"))) for row in range(1024)
        )
        assert rows == table
    # A last-level move into 49 ran before the move out of point 48.
    table = structured(8)[5]
    program = shared_unsquare(table)
    assert program is not None
    rows = "".join(run_unsquare(program, list(format(r, "08b"))) for r in range(256))
    assert rows == table
    small = shared_unsquare(mod3_narrow(6))
    assert small is not None
    assert shared_bounds(small) == measure(
        "Unsquare", mod3_narrow(6), written=True, program=small
    )
    wide = narrow_automaton(12, 4, 1)
    shipped = esolangs.generate("Unsquare", wide).source
    assert shipped == shared_unsquare(wide)
    assert len(shipped) == 1827
    # Positive control: the last move untested always takes its target.
    at = small.rindex(">SOA<SA")
    cut = small[:at] + "SA" + small[at + 7 :]
    assert [run_unsquare(cut, list(format(r, "06b"))) for r in range(64)] != list(
        mod3_narrow(6)
    )


def test_a_symmetric_table_stores_its_answers_by_count() -> None:
    """Majority of 12 is 148 chars; a count over inputs 0, 2, 3 of 4 is right."""
    majority = "".join("01"[2 * row.bit_count() > 12] for row in range(1 << 12))
    assert len(boolean.unsquare(majority)) == 148
    for profile in range(16):
        answers = format(profile, "04b")
        table = "".join(answers[(row & 0b1011).bit_count()] for row in range(16))
        program = boolean.unsquare(table)
        for row in range(16):
            assert run_unsquare(program, list(format(row, "04b"))) == table[row]
