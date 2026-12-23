"""SendStuff's digit-sum route: sizes, limits and every row."""

import esolangs


def _symmetric(profile: str, n: int, mask: int) -> str:
    return "".join(profile[(r & mask).bit_count()] for r in range(1 << n))


def test_a_symmetric_table_looks_its_digit_sum_up() -> None:
    """Majority of 8 is 111 chars; ignored ends are divided and reduced away."""
    assert (
        len(esolangs.generate("SendStuff", _symmetric("000001111", 8, 255)).source)
        == 111
    )
    # Counts 0 and 9 answer alike here, as the sum modulo 9 needs.
    periodic = _symmetric("01100100101", 10, 1023)
    middle = _symmetric("01101", 7, 0b0011110)
    for table, text in (
        (periodic, "(ModuloBy 9>(Multiply 840>(Add 841>"),
        (middle, "(DivideBy 10>(ModuloBy 10000>(ModuloBy 9>"),
    ):
        n = len(table).bit_length() - 1
        artifact = esolangs.generate("SendStuff", table)
        assert text in artifact.source
        balanced = esolangs.generate("SendStuff", table, balance=True)
        for r in range(1 << n):
            bits = [r >> (n - 1 - j) & 1 for j in range(n)]
            assert artifact.evaluate(bits).answer == table[r]
            assert balanced.evaluate(bits).answer == table[r]
    # Below seven inputs every program reads its inputs one at a time.
    assert (
        "InputNumber" not in esolangs.generate("SendStuff", "0110100110010110").source
    )
    # Majority of 10 answers 0 at no ones and 1 at nine: no digit sum.
    majority = _symmetric("00000011111", 10, 1023)
    assert (
        "InputNumber>(ModuloBy 9" not in esolangs.generate("SendStuff", majority).source
    )
