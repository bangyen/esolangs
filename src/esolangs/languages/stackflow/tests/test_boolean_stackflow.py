"""StackFlow Boolean generator: the counted route."""

import pytest

import esolangs
from esolangs.languages.stackflow import generator as boolean
from esolangs.languages.stackflow.interpreter import run
from tests.support.generator_support import assert_two_classes_of_six, run_filled
from tests.support.held_walks import two_number_tables


def test_a_symmetric_table_pops_one_answer_a_set_input() -> None:
    """Majority of 12 is 509 chars; ignored inputs park under a link."""
    majority = "".join(str(int(2 * r.bit_count() > 12)) for r in range(1 << 12))
    assert len(esolangs.generate("StackFlow", majority).source) == 509
    # Exactly one of inputs 0, 2, 3 and 5 of 6: every row.
    skipped = "".join(
        str(int(sum(r >> (5 - i) & 1 for i in (0, 2, 3, 5)) == 1)) for r in range(64)
    )
    artifact = esolangs.generate("StackFlow", skipped)
    # Three runs of read inputs: the later two return through stack 1.
    assert "* `1`: push `!` on 1; pop 4" in artifact.source
    assert "Initial contents: `h` `$` `e` `$` `$`" in artifact.source
    for r in range(64):
        bits = [r >> (5 - j) & 1 for j in range(6)]
        assert artifact.evaluate(bits).answer == skipped[r]
    assert_two_classes_of_six("StackFlow", 1070)


@pytest.mark.medium
def test_two_numbers_are_walked_in_step() -> None:
    """Of an odd count the first number has one more."""
    for n, table in two_number_tables():
        layout = boolean._stepped(table, n)
        assert layout is not None
        for row, answer in enumerate(table):
            output = run_filled(run, layout.source, [("0", "1")] * n, row, n)
            assert output.strip() == answer, (table, row)
