"""Turing Code Boolean generator: the head walks the inputs, the state answers."""

import esolangs


def _states(table: str) -> int:
    """Return the shipped program's states, after checking every row."""
    n = len(table).bit_length() - 1
    artifact = esolangs.generate("Turing Code", table)
    for r in range(1 << n):
        bits = [r >> (n - 1 - j) & 1 for j in range(n)]
        assert artifact.evaluate(bits).answer == table[r]
    return artifact.source.count("{")


def test_a_symmetric_table_counts_in_its_state() -> None:
    """Majority of 12 is 280 chars, a state a count; past 15 states too."""
    majority = "".join(str(int(2 * r.bit_count() > 12)) for r in range(1 << 12))
    assert len(esolangs.generate("Turing Code", majority).source) == 280
    top = "".join(str(int(r.bit_count() == 16)) for r in range(1 << 16))
    assert esolangs.generate("Turing Code", top).source.count("{") <= 17
    assert _states("".join(str(r.bit_count() & 1) for r in range(64))) == 2


def test_a_machine_walks_either_way() -> None:
    """Divisible by 5 from the first input, a carry from the last."""
    fifth = "".join(str(int(r % 5 == 0)) for r in range(1 << 12))
    assert len(esolangs.generate("Turing Code", fifth).source) == 196
    assert _states("".join(str(int(r % 5 == 0)) for r in range(64))) == 5
    # Bits of a and b alternate; the first state only runs to the marker.
    carry = "".join(
        str(
            int(sum((r >> 2 * i & 1) + (r >> 2 * i + 1 & 1) << i for i in range(3)) > 7)
        )
        for r in range(64)
    )
    assert "L" in esolangs.generate("Turing Code", carry).source
    assert _states(carry) == 5


def test_ignored_inputs_take_a_skip_cell_or_states() -> None:
    """Three ones among inputs 0, 2, 3 and 5 of 6 marks the other two."""
    skipped = "".join(
        str(int(sum(r >> (5 - i) & 1 for i in (0, 2, 3, 5)) > 2)) for r in range(64)
    )
    assert _states(skipped) == 8
    assert "3," in esolangs.generate("Turing Code", skipped).source
    late = "".join(str(int((r & 63) % 3 == 0)) for r in range(128))
    assert "3,?" not in esolangs.generate("Turing Code", late).source
    _states(late)
