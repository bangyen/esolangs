"""Bruijndejx's walk: sizes and every row."""

import esolangs
from tests.support.generator_support import assert_every_row


def test_few_states_ship_a_walk() -> None:
    """Two adjacent ones, and three with an ignored input between."""
    adjacent = "".join(str(int(row & row >> 1 > 0)) for row in range(1 << 12))
    source = esolangs.generate("Bruijndejx", adjacent).source
    assert len(source) == 110
    assert source.startswith("d=[[0]];e=[[1]];")
    for length in (5, 6):
        table = "".join(str(int(r & r >> 2 > 0)) for r in range(1 << length))
        assert_every_row("Bruijndejx", table)
