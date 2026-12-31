"""Tests for the Vines Boolean generator: one memory, only the answer differs."""

import pytest

from esolangs.languages.vines.descriptor import PAIR
from esolangs.languages.vines.generator import _layout
from tests.support.execution import run_observed as run

#: The dump of every row: 97 cells of 0, then the answer.
_DUMP = "Memory: " + "0 " * 97


def _dump(source: str, n: int, row: int) -> str:
    bits = iter(f"{row:0{n}b}")
    program = "".join(PAIR[int(next(bits))] if ch == "$" else ch for ch in source)
    return run("Vines", program).output


def _check(table: str, rows=None) -> None:
    """Run the template's rows, all of them by default."""
    n = len(table).bit_length() - 1
    source = _layout(table).source
    for row in range(1 << n) if rows is None else rows:
        assert _dump(source, n, row) == _DUMP + table[row], row


@pytest.mark.medium
def test_every_row_dumps_the_one_memory() -> None:
    """Constants, a bank part full, phases, cycles and two bands of them."""
    for table in ("00", "11", "01", "0110", "0" * 31 + "1", "01101000" * 8):
        _check(table)
    f = "1000000001011100000010000011100001010001011001110111110000111110"
    _check(f * 64, [0, 1, 777, 2048, 4095, 1234, 3000])


def test_ignored_inputs_stand_in_input_order() -> None:
    """An input ignored first, last and between kept ones still reads in order.

    Seeds left of the kept inputs' slots go to free ground columns, or are
    kept when none is free there.
    """
    f = "0110100110010110"
    for table in (
        "".join(f[r % 16] for r in range(64)),  # the first two ignored
        "".join(f[r >> 2] for r in range(64)),  # the last two ignored
        "".join(f[(r >> 3) << 2 | r & 3] for r in range(32)),  # the third ignored
    ):
        _check(table)
