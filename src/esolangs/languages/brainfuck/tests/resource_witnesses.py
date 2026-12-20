"""Witnesses for brainfuck's resource bounds."""

from esolangs.languages.brainfuck.lookup import suffix_bits
from tests.support.witness_tables import indexed_octets


def _size_table(n: int) -> str:
    """Double each row of a balanced table: codes 00 and 11 price both polarities.

    One 10 keeps the last input essential; three 11 for 00 offset the inverse
    decoder's eight extra characters.
    """
    if n <= 5:
        return (
            "10",
            "1001",
            "10010111",
            "1111111011100010",
            "11110011001111111110001100111111",
        )[n - 1]
    if n < 9:
        ranks = [(i ^ (i >> 3) ^ (i >> 6)) & 7 for i in range(1 << (n - 3))]
        rows = "".join(f"{4 * (rank // 2) + 1 + rank % 2:04b}" for rank in ranks)
    else:
        rows = "".join(f"{x:08b}" for x in indexed_octets(n - 1))
    pairs = [row * 2 for row in rows]
    first, *more = [i for i, pair in enumerate(pairs) if pair == "00"][:4]
    pairs[first] = "10"
    for i in more:
        pairs[i] = "11"
    return "".join(pairs)


def _step_table(n: int) -> str:
    """Mostly 11, so the inverse ships, its last word all threes."""
    pairs = 1 << (n - 1)
    last = pairs - (1 << (suffix_bits(n) - 1))
    rows = ["00" if i % 5 == 1 or i >= last else "11" for i in range(pairs)]
    rows[1] = "01"
    return "".join(rows)


def resource_tables(n: int) -> tuple[str, ...]:
    """Return the size witness and those attaining the runtime bounds."""
    size = _size_table(n)
    if n < 3:
        return (size,)
    least = "0" + "1" * ((1 << n) - 1)
    if n == 4:
        # The most workspace over a climb, and the bound's 46 bits.
        return (least, size, "0000000001101001")
    if n == 5:
        return (least, size, "00000000000000000110100110010110")
    # A last word of zeros holds w/2 codes of -1.
    word = 1 << suffix_bits(n)
    tables = (least, size[:-word] + "0" * word, _step_table(n), size)
    if n == 8:
        # The most workspace over a climb, and the bound's 321 bits.
        return (*tables, f"{0x69969669966969969669699669969669:0256b}")
    return tables


def large_size_tables(n: int) -> tuple[str, ...] | None:
    """Above the original eight-input corpus only source size needs a witness."""
    return (_size_table(n),) if n > 8 else None
