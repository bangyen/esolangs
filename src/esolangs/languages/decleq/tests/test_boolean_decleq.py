"""decleq generator tests."""

import pytest

from esolangs.generation.reflow import wrap_program
from esolangs.languages.decleq import generator as boolean
from tests.generators.test_class_weights import (
    test_classes_count_whatever_order_they_are_read_in as _read_orders,
)
from tests.support.analysis_support import assert_analysis_complement


class TestDecleq:
    def test_essential_bits_share_one_pass_loop(self) -> None:
        """Decrement once; ``0110`` tests input 2 under both input-1 arms."""
        assert_analysis_complement("Decleq", "read_at")
        assert_analysis_complement("Decleq", "subtree_ids")
        for table, tests in (("0110", (1, 2)), ("11110000", (1, 0, 0))):
            n = len(table).bit_length() - 1
            program = boolean.decleq(table)
            cells = [int(tok) for tok in program.split()]
            instrs = [cells[i : i + 3] for i in range(0, len(cells) - 2, 3)]
            assert sum(1 for ins in instrs if ins[0] == -1) == n  # one read each
            for i in range(n):
                rc = 17 + i
                decs = sum(1 for ins in instrs if ins[0] == ins[1] == rc)
                assert decs == (1 + tests[i] if tests[i] else 0), (table, i)


@pytest.mark.parametrize("width", [0, -1])
def test_nonpositive_width_does_not_wrap(width: int) -> None:
    assert wrap_program("a b c", "decleq", width) == "a b c"


@pytest.mark.slow
def test_classes_count_whatever_order_they_are_read_in() -> None:
    """The shared read-order check, here because it takes 7.4 s locally and
    9.1 s on CI (weekly run 52316134405)."""
    _read_orders("Decleq")
