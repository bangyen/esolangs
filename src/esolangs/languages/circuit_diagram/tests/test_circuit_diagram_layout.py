"""Fast geometry test for the wire layout."""

from __future__ import annotations

import pytest

from esolangs.languages.circuit_diagram.generator.layout import _Layout


@pytest.mark.parametrize("vertical", [False, True])
def test_disjoint_reverse_segments_leave_room_for_another_signal(
    *, vertical: bool
) -> None:
    """A return segment must not connect across an unclaimed gap."""
    layout = _Layout()
    if vertical:
        layout.run_vertical(0, 15, 20, 1)
        layout.run_vertical(0, 0, 5, 1)
        layout.run_vertical(0, 7, 12, 2)
        runs = layout.vertical[0]
    else:
        layout.run_horizontal(15, 20, 0, 1)
        layout.run_horizontal(0, 5, 0, 1)
        layout.run_horizontal(7, 12, 0, 2)
        runs = layout.horizontal[0]
    assert runs == [(1, 5, 1), (8, 12, 2), (16, 20, 1)]
