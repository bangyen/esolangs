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
        program = boolean._packed([32, 16, 8, 4, 2, 1], table)
        for row in range(64):
            assert run_sbleq(program, list(f"{row:06b}")) == table[row]


def test_packed_rows_step_over_ignored_inputs() -> None:
    table = "0110100110010111" * 4
    for weights in ([0, 0, 32, 0, 16, 8, 0, 0, 0, 4, 2, 1, 0], [32, 16, 0, 8, 4, 2, 1]):
        program = boolean._packed(weights, table)
        for row in range(64):
            for filler in "01":
                bits = iter(f"{row:06b}")
                text = [next(bits) if weight else filler for weight in weights]
                assert run_sbleq(program, text) == table[row]
