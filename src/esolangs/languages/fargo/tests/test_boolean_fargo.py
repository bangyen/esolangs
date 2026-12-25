"""fargo generator tests."""

import random

import pytest

from esolangs.generation.projection import SignedSum
from esolangs.languages.fargo import generator as boolean
from esolangs.languages.fargo.generator import (
    _counted_program,
)
from tests.interpreters.runner import run_program
from tests.support.event_io import ReadFirstIO
from tests.support.generator_support import assert_constant_output, constant_programs
from tests.support.screen_support import corpus


def run_fargo(program: str, inputs: list[str]) -> str:
    """Run a Fargo program, packing ``inputs`` into its one input number."""
    from esolangs.languages.fargo.interpreter import run

    number = int("".join(inputs), 2) if inputs else 0
    return run_program(run, program, f"{number}\n")


class TestFargo:
    """The Fargo boolean generator: a recursively factored ANF, arms chosen."""

    @pytest.mark.medium
    @pytest.mark.parametrize("n", [4, 5, 8])
    def test_higher_arity_tables(self, n: int) -> None:
        """The construction is uncapped: no arity limit, no search."""
        rng = random.Random(20260830 + n)
        for _ in range(4):
            table = "".join(rng.choice("01") for _ in range(2**n))
            program = boolean.fargo(table)
            for _ in range(10):
                combo = rng.randrange(2**n)
                bits = [str((combo >> (n - 1 - i)) & 1) for i in range(n)]
                assert run_fargo(program, bits) == table[combo]

    def test_constant_tables_need_no_reads(self) -> None:
        """All 0 prints the starting output; all 1 is one coefficient."""
        _check_constants()
        assert boolean.fargo("00000000") == "$"
        assert boolean.fargo("11111111") == "% 0 1\n$"

    def test_narrow_dense_anf_keeps_constant_and_long_names(self) -> None:
        """Wrapping NOR keeps the constant term; wrapped, it shrinks vs the ANF form."""
        table = "1" + "0" * 31
        program = boolean.fargo(table, width=1)
        for row in range(32):
            assert run_fargo(program, list(format(row, "05b"))) == table[row]

    def test_narrow_one_input_keeps_literal_one(self) -> None:
        """Literal 1 is not input 1 when only input 0 exists."""
        for table in ("01", "10"):
            program = boolean.fargo(table, width=1)
            assert [run_fargo(program, [b]) for b in "01"] == list(table)


@pytest.mark.medium
def test_default_names_only_the_nodes_sharing_shortens() -> None:
    table = corpus(8)["tiled"]
    program = boolean.fargo(table)
    assert len(program) == 241
    # Width 1 fits nothing, so it falls back to naming every node.
    assert len(program) < len(boolean.fargo(table, width=1))
    for row, answer in enumerate(table):
        assert run_fargo(program, list(format(row, "08b"))) == answer


def test_width_ten_keeps_the_exact_fit_definition() -> None:
    """The naming budget's exact-fit edge, pinned as exact text.

    At width 10 the children fit the budget, so only the root is named.
    """
    program = boolean.fargo("10", width=10)
    assert program == "a ^ 1 @ 0\n% 0 a\n$"
    assert [run_fargo(program, [bit]) for bit in "01"] == ["1", "0"]


def _check_constants() -> None:
    import esolangs
    from esolangs.languages.fargo.interpreter import run

    for n, bit, _options, program in constant_programs("Fargo", range(1, 13)):
        for row in ("0" * n, "1" * n):
            io = ReadFirstIO(
                esolangs.encode_inputs("Fargo", [int(b) for b in row]) + "7\n",
                expected=1,
            )
            assert_constant_output(run, program, io, bit, 1)
            assert io.input_num() == 7


def test_nine_weights_keep_their_parameters() -> None:
    """The ninth function was named ``i``, its own parameter, and did not run."""
    weights = tuple(range(1, 10))
    counts = "".join("01"[count % 3 == 0] for count in range(sum(weights) + 1))
    program = _counted_program(SignedSum(weights, 0, counts))
    assert program is not None
    for row in range(0, 1 << 9, 7):
        bits = f"{row:09b}"
        count = sum(w for w, bit in zip(weights, bits, strict=True) if bit == "1")
        assert run_fargo(program, list(bits)) == counts[count]
