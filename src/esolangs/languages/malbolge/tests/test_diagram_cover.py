"""Direct witnesses for Diagram's node bound and exists else-branch."""

import pytest

from esolangs.languages.malbolge.generator.lookup_diagram import (
    _TERMINALS,
    ALL_PHASES,
    Diagram,
)


def test_node_overflow_guard_raises_at_limit() -> None:
    """Interning past the limit raises OverflowError (lookup_diagram L47-48)."""
    # Production limit is _NODE_LIMIT = 400_000 (lookup_request.py); this
    # miniature keeps one node of headroom past the 129 terminals, so the
    # first intern succeeds and the second hits the guard.
    diagram = Diagram(7, _TERMINALS + 1)
    assert diagram.node(0, 0, ALL_PHASES) == _TERMINALS
    with pytest.raises(OverflowError, match="decision-diagram bound"):
        diagram.node(0, 1, ALL_PHASES)


def test_exists_else_branch_recurses_below_eliminated_variable() -> None:
    """exists() with root below the eliminated variable takes L98-101.

    Root variable 0 sits above eliminated variable 1, so exists() recurses
    into both children (each taking the root == variable branch) and rebuilds
    the node at variable 0 instead of unioning cofactors directly.
    """
    diagram = Diagram(7, 400_000)
    low = diagram.node(1, 0, ALL_PHASES)
    high = diagram.node(1, ALL_PHASES, 0)
    entry = diagram.node(0, low, high)
    assert diagram.exists(entry, 1) == ALL_PHASES
    # Second call hits the memo (lookup_diagram L96-97).
    assert diagram.exists(entry, 1) == ALL_PHASES
