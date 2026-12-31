"""Back's final dumps against the constancy rule's large tables.

The packed route only wins from n = 6, so a ``dumps_extent`` written from the
n <= 5 rows missed the blanks it leaves after the answer and failed every row
of n = 6-9 (docs/limitations.md "Two final outputs").
"""

import pytest

from tests.api.test_answer_shape import (
    EXTENT,
    WITH_N,
    _constancy_problem,
    _constant_tables,
    final_rows,
)

#: The template that passed the n <= 5 tables: no blanks after the answer.
SHORT = "Tape: {*:0 }[{answer}]\nDirection: left"


def test_the_large_tables_refuse_a_template_without_trailing_blanks(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Positive control: the shared tables reach the packed route and catch it."""
    large = [(n, table) for n, table in _constant_tables() if n >= 6]
    rows = final_rows(monkeypatch, "Back", large)
    assert any("] 0" in output for _, _, _, output in rows), rows[:2]
    assert _constancy_problem(rows, {WITH_N: "why", EXTENT: SHORT})
