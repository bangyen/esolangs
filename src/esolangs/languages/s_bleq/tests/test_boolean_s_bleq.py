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
