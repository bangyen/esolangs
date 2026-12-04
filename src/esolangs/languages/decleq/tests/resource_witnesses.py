"""Named witnesses for the generated resource bounds."""

from itertools import product

from esolangs.languages.decleq.lookup import dictionary, word_bits

# Four-row blocks of the attaining unfolded layouts.
_SIZE_BLOCKS = (
    "628a9157",
    "b9ed61a7245483c3",
    "e4d46494c424a4b44184547444144330",
)


def block_size(n: int, width: int) -> int:
    """Reserve the side, region and parity bits beside half the block index."""
    size = 2 * width
    while size // (2 * width) * (width - 1) < 3 + (n - size.bit_length() + 2) // 2:
        size *= 2
    return size


def _packed_witness(n: int) -> str:
    width = word_bits(n)
    addresses = dictionary(width)[1]
    threshold = 10 ** (len(str(max(addresses))) - 1)
    widest = [v for v, p in enumerate(addresses) if p >= threshold]
    if n == 8:
        return "".join(f"{v:08b}"[::-1] for v in widest[:32])
    bits = width - 1
    alphabet = [v for v in widest if 0 < v < (1 << width) - 1]
    spare = 1 << (bits - 1)
    other = next(
        i
        for i, v in enumerate(alphabet)
        if (v.bit_count() ^ alphabet[0].bit_count()) & 1
    )
    alphabet[spare], alphabet[other] = alphabet[other], alphabet[spare]
    words = [f"{v:0{width}b}"[::-1] for v in alphabet[: 1 << bits]]
    size = block_size(n, width)
    count = (1 << n) // size
    split = count.bit_length() // 2
    half = size // (2 * width)
    table = []
    for block in range(count):
        region = int(block >= 31 * count // 32)
        for side, index in enumerate((block % (1 << split), block >> split)):
            tag = 4 * index + 2 * side + region
            table.extend(words[(tag >> (i * bits)) % len(words)] for i in range(half))
        if block == 0 and sum(word.count("1") for word in table) % 2 == 0:
            table[half - 1] = words[spare]
    return "".join(table)


def _size_witness(n: int) -> str:
    if n >= 8:
        return _packed_witness(n)
    if n >= 5:
        return "".join(f"{int(block, 16):04b}" for block in _SIZE_BLOCKS[n - 5])
    if n <= 2:
        return "".join(str(row.bit_count() % 2) for row in range(1 << n))
    if n == 3:
        return "".join(str(int(row.bit_count() == 1)) for row in range(1 << n))
    return "".join(
        str(int((not c and d if b else c == d) if a else (c ^ d if b else d)))
        for a, b, c, d in product((False, True), repeat=4)
    )


def resource_tables(n: int) -> tuple[str, ...]:
    """Return the copy-jump and source-size witnesses."""
    # A one closing each block of 2^k gives n - 2 successive copy jumps.
    jumps = "".join("0" * (2**k - 1) + "1" for k in range(n - 1, 0, -1)) + "00"
    return jumps, _size_witness(n)
