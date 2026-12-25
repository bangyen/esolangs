"""suffolk generator tests."""

import pytest

from esolangs.languages.suffolk import generator as boolean
from tests.generators.boolean_runners import _runner
from tests.support.witness_tables import row_bits

run_suffolk = _runner("suffolk")


class TestSuffolk:
    @pytest.mark.parametrize(
        "table",
        ["11111110", "1111111111111110", "0111111111111111", "11111100"],
    )
    def test_complemented_tables_still_compute(self, table: str) -> None:
        """The inverted print stage answers the original table, not its flip."""
        n = (len(table) - 1).bit_length()
        program = boolean.suffolk(table)
        for combo in range(2**n):
            bits = row_bits(combo, n)
            got = run_suffolk(program, [str(b) for b in bits])
            assert got == table[combo], f"inputs {bits}"
