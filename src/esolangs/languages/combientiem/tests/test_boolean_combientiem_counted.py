"""Combientièm's count-state nodes: sizes and every row."""

import esolangs


def test_a_symmetric_table_is_one_node_a_count() -> None:
    """Majority of 12 is 149 chars: nine a count, not seven a diagram node."""
    majority = "".join(str(int(2 * r.bit_count() > 12)) for r in range(1 << 12))
    assert len(esolangs.generate("Combientièm", majority).source) == 149
    table = "".join("010010011"[r.bit_count()] for r in range(256))
    artifact = esolangs.generate("Combientièm", table)
    # The top count binds b to itself; every node writes its answer last.
    assert 'N.!.".#1D' in artifact.source
    for r in range(256):
        bits = [r >> (7 - j) & 1 for j in range(8)]
        assert artifact.evaluate(bits).answer == table[r]
