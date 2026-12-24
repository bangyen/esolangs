"""Combientièm's state-machine nodes: sizes and every row."""

import esolangs


def test_a_node_is_a_state_the_inputs_revisit() -> None:
    """Divisible by 5 is five nodes at any arity; majority of 12 is eight."""
    fifth = "".join(str(int(r % 5 == 0)) for r in range(1 << 12))
    assert len(esolangs.generate("Combientièm", fifth).source) == 77
    majority = "".join(str(int(2 * r.bit_count() > 12)) for r in range(1 << 12))
    assert len(esolangs.generate("Combientièm", majority).source) == 104
    for table in (
        "".join("010010011"[r.bit_count()] for r in range(256)),
        "".join(str(int("11" in f"{r:08b}")) for r in range(256)),
    ):
        artifact = esolangs.generate("Combientièm", table)
        for r in range(256):
            bits = [r >> (7 - j) & 1 for j in range(8)]
            assert artifact.evaluate(bits).answer == table[r]
