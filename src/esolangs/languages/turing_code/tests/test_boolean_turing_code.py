"""Turing Code Boolean generator: the count-state machine."""

import esolangs


def test_a_symmetric_table_counts_in_its_state() -> None:
    """Majority of 12 is 280 chars; parity has two states, a skip two more."""
    majority = "".join(str(int(2 * r.bit_count() > 12)) for r in range(1 << 12))
    assert len(esolangs.generate("Turing Code", majority).source) == 280
    parity = "".join(str(r.bit_count() & 1) for r in range(64))
    assert esolangs.generate("Turing Code", parity).source.count("{") == 2
    # Parity of inputs 0, 2, 3 and 5 of 6: every row.
    skipped = "".join(
        str(sum(r >> (5 - i) & 1 for i in (0, 2, 3, 5)) & 1) for r in range(64)
    )
    artifact = esolangs.generate("Turing Code", skipped)
    assert artifact.source.count("{") == 4
    for r in range(64):
        bits = [r >> (5 - j) & 1 for j in range(6)]
        assert artifact.evaluate(bits).answer == skipped[r]
