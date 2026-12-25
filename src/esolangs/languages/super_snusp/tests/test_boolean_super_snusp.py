"""Super SNUSP through the shared API, CLI and machinery."""

import random
from unittest.mock import patch

import pytest

import esolangs
from esolangs.generation.remainder import codes
from esolangs.languages.super_snusp import generator as boolean
from esolangs.languages.super_snusp.generator import super_snusp
from esolangs.languages.super_snusp.interpreter import _Machine
from esolangs.languages.super_snusp.walk import _STATES, walked
from esolangs.runtime.io import ScriptedIO
from scripts.docs.evidence import construction_boundaries
from tests.support.event_io import ReadFirstIO
from tests.support.execution import run_observed as execute
from tests.support.generator_support import (
    assert_saved_rows,
    measure_run,
    three_input_corpus_size,
)


class TestSuperSNUSPWidth:
    """SNUSP's mirrors, which make this the cheapest fold of any generator here."""

    @staticmethod
    def _run(program: str, bits: list[str]) -> str:

        stdin = "".join(f"{bit}" for bit in bits)
        return execute("Super SNUSP", program, stdin=stdin, timeout=5.0).output.strip()

    def test_a_width_folds_the_line_and_it_still_computes(self) -> None:
        """The folded pointer computes what the straight one did."""
        language = esolangs.Language("Super SNUSP")
        cases = construction_boundaries(language.name)
        for witness in cases["vertical_to_fold_width_floor"]:
            table = witness.table()
            flat = boolean.super_snusp(table)
            floor = max(map(len, boolean._tokens(flat))) + 2
            for width in (floor - 1, floor):
                with patch.object(boolean, "_folded", wraps=boolean._folded) as fold:
                    artifact = language.generate(table, width=width)
                assert fold.call_count == int(width == floor)
                assert_saved_rows(language, artifact, table, range(len(table)))

        for table in ("0110", "01101001", "0110100110010110"):
            n = len(table).bit_length() - 1
            flat = boolean.super_snusp(table)
            wide = max(len(row) for row in flat.splitlines())
            floor = max(len(row) for row in boolean.super_snusp(table, 1).splitlines())
            assert floor < wide, f"{table} never narrows"
            for width in (1, 6, 12, 20, wide):
                narrow = boolean.super_snusp(table, width)
                columns = max(len(row) for row in narrow.splitlines())
                assert columns <= max(width, floor), (table, width, columns)
                for combo in range(2**n):
                    bits = [str((combo >> (n - 1 - i)) & 1) for i in range(n)]
                    assert self._run(narrow, bits) == table[combo], (table, width)

    def test_both_mirrors_are_used(self) -> None:
        """A program long enough to fold twice turns round and back again."""
        table = "".join(str((i).bit_count() % 2) for i in range(32))
        narrow = boolean.super_snusp(table, 12)
        assert "\\" in narrow, narrow
        assert "/" in narrow, narrow
        assert narrow.count("\\") >= 2, "an east-to-west turn is two mirrors"
        assert narrow.count("/") >= 2, "so is a west-to-east one"

    def test_a_digit_run_is_never_split_by_a_fold(self) -> None:
        """``48`` has to stay on one row: a mirror in between would make it 4, 8."""
        for width in range(4, 20):
            narrow = boolean.super_snusp("0110100110010110", width)
            # A westward row reads right to left on the page; a column of
            # one reads bottom to top.
            rows = narrow.split("\n")
            text = "".join(rows) if max(map(len, rows)) == 1 else narrow
            assert "48" in text or "84" in text, (width, narrow)


@pytest.mark.parametrize("inputs", [1, 8])
@pytest.mark.parametrize("width", [1, 3, 4])
def test_super_snusp_arithmetic_literals_preserve_stack_and_floor(
    inputs: int, width: int
) -> None:
    import esolangs

    table = "".join(str(row.bit_count() % 2) for row in range(1 << inputs))
    program = esolangs.generate("Super SNUSP", table, width=width).source
    assert max(map(len, program.splitlines())) <= max(3, width)
    for row in (0, 1, len(table) // 2, len(table) - 1):
        bits = [int(bit) for bit in format(row, f"0{inputs}b")]
        stdin = esolangs.encode_inputs("Super SNUSP", bits)
        assert execute("Super SNUSP", program, stdin=stdin).output == table[row]


class TestSuperSNUSP:
    """The Super SNUSP generator (a packed lookup)."""

    @staticmethod
    def run_table(table: str) -> str:
        """Return the generated program's output for every input, in order."""
        from esolangs.languages.super_snusp.interpreter import run

        n = len(table).bit_length() - 1
        program = super_snusp(table).splitlines()
        results = []
        for index in range(len(table)):
            bits = format(index, f"0{n}b")
            stdin = "".join(f"{bit}" for bit in bits)
            scripted = ScriptedIO(stdin)
            run(program, scripted)
            results.append(scripted.getvalue().strip())
        return "".join(results)


def test_balanced_chunked_literal_computes_the_table() -> None:
    """The balance hook's Horner-chunked literal (a ``[`` shift) is the same table."""
    table = "".join(str((r * 2654435761 >> 7) & 1) for r in range(1 << 7))
    # Spread weights balance to a squarer program.
    with patch.object(boolean, "signed_sums", return_value=[]):
        program = esolangs.generate("Super SNUSP", table, balance=True).source
    assert "[" in program
    for row in range(1 << 7):
        bits = [(row >> (6 - i)) & 1 for i in range(7)]
        stdin = esolangs.encode_inputs("Super SNUSP", bits, truth_table=table)
        assert (
            execute("Super SNUSP", program, stdin=stdin).output.strip()[-1]
            == table[row]
        )


@pytest.mark.parametrize("token", ["1_0", "٣"])
def test_a_number_read_is_ascii_decimal(token: str) -> None:
    """``@`` took Python's int() spellings: "1_0" read 10, "٣" read 3."""
    with pytest.raises(esolangs.ArgumentError, match="must be an integer"):
        execute("Super SNUSP", '"@#', stdin=token)


class TestSuperSNUSPSweepPins:
    """Pins from the mutation sweep: the width-zero floor, the
    exact-fit shortcut and the balance candidate window."""

    @pytest.mark.parametrize(
        ("table", "shape"),
        [("1100", (39, 4, 9)), ("1111", (11, 2, 5))],
    )
    def test_balanced_shapes_are_pinned(self, table: str, shape: tuple) -> None:
        program = str(esolangs.generate("Super SNUSP", table, balance=True).source)
        assert (
            len(program),
            program.count("\n") + 1,
            max(map(len, program.split("\n"))),
        ) == shape


def test_stacked_operands_survive_every_layout() -> None:
    tables = ["00110110", "01111111", "00000011"]
    # Random ones are looked up; parity walks.
    tables.extend(f"{random.Random(n).getrandbits(1 << n):0{1 << n}b}" for n in (5, 6))
    for table in tables:
        n = len(table).bit_length() - 1
        flat = str(esolangs.generate("Super SNUSP", table).source)
        for options in ({}, {"width": 1}, {"width": 17}, {"balance": True}):
            program = str(esolangs.generate("Super SNUSP", table, **options).source)
            for row in (0, (1 << n) // 3, (1 << n) - 1):
                io = ReadFirstIO(f"{row:0{n}b}" + "Q", expected=n)
                machine = _Machine(program.splitlines(), io)
                steps, written = measure_run(machine)
                assert io.getvalue() == table[row]
                assert io.past_end == 0
                assert io.input_char() == ord("Q")
                assert machine.stack == [48]
                if not options:
                    assert steps == len(flat)
                    if n >= 5:
                        bound = (
                            (1 << n)
                            + 4 * n  # the row and its copy
                            + 14
                            + len(flat).bit_length()
                            + n.bit_length()
                        )
                        assert written.bits <= bound
    assert three_input_corpus_size("Super SNUSP") == 10835


def test_walks_run_the_loop_once_an_input() -> None:
    for rule, sizes in (
        (lambda row: row & row >> 1 > 0, (47, 49)),
        (lambda row: (row & ~(row >> 1)).bit_count() % 3 == 1, (68, 68)),
    ):
        for n, size in zip((8, 12), sizes, strict=True):
            table = "".join(str(int(rule(row))) for row in range(1 << n))
            assert len(super_snusp(table)) == size
            assert super_snusp(table, width=14).count("\n") > 2
        for n in (1, 2, 5):
            table = "".join(str(int(rule(row))) for row in range(1 << n))
            if (code := walked(table, n)) is None:
                assert len(set(table)) == 1
                continue
            for row in range(1 << n):
                io = ReadFirstIO(f"{row:0{n}b}", expected=n)
                measure_run(_Machine(code.splitlines(), io))
                assert io.getvalue() == table[row]


@pytest.mark.slow
def test_a_listed_start_has_room_for_every_machine_walked() -> None:
    """``codes`` raises past its fixed starts; no count of states gets there."""
    for states in range(2, _STATES + 1):
        for accepting in range(1, states):
            assert len(codes(states, accepting, 48)) == states
