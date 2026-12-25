"""S*bleq generator tests."""

from esolangs.languages.s_bleq import generator as boolean
from tests.generators.boolean_runners import _runner
from tests.proofs._packed_subtract import numbered_table

run_sbleq = _runner("s_bleq")


def test_numbered_blocks_answer() -> None:
    table = numbered_table(16)
    program = boolean.s_bleq(table)
    for row in (0, 16):
        assert run_sbleq(program, list(f"{row:016b}")) == table[row]


def test_packed_rows_answer() -> None:
    """The row number ends 48 past a power of two, so chunks start 16 rows in."""
    for table in ("0110100110010111" * 4, "1" + "0" * 63, "0" * 63 + "1", "1" * 64):
        program = boolean._packed(table, 6)
        for row in range(64):
            assert run_sbleq(program, list(f"{row:06b}")) == table[row]
