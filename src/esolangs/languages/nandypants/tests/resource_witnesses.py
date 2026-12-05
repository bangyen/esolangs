"""Named execution and source-size witnesses."""

from collections.abc import Iterator

from esolangs.generation.decision import saturated_residual_levels
from esolangs.languages.nandypants._banks import bank_shape


def _chain_slots(pairs: int) -> Iterator[int]:
    """Visit full-tree leaves in the emitter's ready-child order."""
    yield pairs - 1
    for trailing in reversed(range(pairs.bit_length() - 1)):
        for prefix in range(pairs >> (trailing + 1)):
            yield ((2 * prefix + 1) << trailing) - 1


def _paired_words(count: int, alphabet: int) -> Iterator[tuple[int, int]]:
    """Each matching covers every word once; all ordered pairs are distinct."""
    for turn in range(2 * count // alphabet):
        mask = turn + 1 if turn < alphabet - 1 else 1
        split = 1 << (mask.bit_length() - 1)
        for index in range(alphabet // 2):
            left = 2 * (index // split) * split + index % split
            right = left ^ mask
            yield (left, right) if turn < alphabet - 1 else (right, left)


def chain_table(n: int) -> str:
    """Delay the saturated layer's labels until its final perfect matching."""
    height = saturated_residual_levels(n)
    bits = 1 << height
    pairs = 1 << (n - height - 1)
    chunks = [""] * pairs
    for slot, (left, right) in zip(
        _chain_slots(pairs), _paired_words(pairs, 1 << bits), strict=True
    ):
        chunks[slot] = f"{left:0{bits}b}{right:0{bits}b}"
    return "".join(chunks)


def _set_word(table: str, width: int, slot: int, word: int) -> str:
    """XOR every aligned word by the mask that sets the requested slot."""
    start = slot * width
    mask = int(table[start : start + width], 2) ^ word
    data = bytearray(table, "ascii")
    swap = bytes.maketrans(b"01", b"10")
    for i in range(width):
        if mask & (1 << (width - 1 - i)):
            data[i::width] = data[i::width].translate(swap)
    return data.decode()


def resource_tables(n: int) -> tuple[str, ...]:
    """Include the command witness and a source-size witness."""
    exact = ("01", "0110", "00110110", "0001001001100011")
    if n <= 3:
        return (("10", "1001", "11010001")[n - 1], exact[n - 1])
    if n >= 5:
        selector, prefix, suffix = bank_shape(n)
        width = 1 << suffix
        table = chain_table(n)
        return (
            table,
            _set_word(
                table,
                width,
                ((1 << selector) - 1) << prefix,
                int("10" * (width // 2), 2),
            ),
            _set_word(table, width, len(table) // width - 1, (1 << width) - 1),
        )
    repeat = "10" * (1 << (n - 3))
    peer = "11" + repeat[2:]
    return (
        peer + repeat + "0" * len(repeat) + repeat,
        exact[3],
    )
