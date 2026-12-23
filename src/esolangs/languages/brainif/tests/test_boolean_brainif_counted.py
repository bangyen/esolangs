"""BrainIf's zero-counting route: sizes, its limit and every row."""

import esolangs


def _symmetric(profile: str) -> str:
    n = len(profile) - 1
    return "".join(profile[r.bit_count()] for r in range(1 << n))


def test_a_symmetric_table_counts_its_zeros_along_the_tape() -> None:
    """Majority of 12 is 789 chars; the stages stop where the answers settle."""
    assert len(esolangs.generate("BrainIf", _symmetric("0000000111111")).source) == 789
    for profile in ("0110101", "1001011", "0000011"):
        table = _symmetric(profile)
        artifact = esolangs.generate("BrainIf", table)
        assert artifact.source.startswith("if 49 input\nif 0 input\nif 48 move right\n")
        for r in range(64):
            bits = [r >> (5 - j) & 1 for j in range(6)]
            assert artifact.evaluate(bits).answer == table[r]
    # All ones leaves no 48 to print: a table answering 0 there keeps the DAG.
    parity = esolangs.generate("BrainIf", _symmetric("0101010")).source
    assert "if 48 move right\nif 49 input" not in parity
