"""Character price of the clock, decoder and largest signed word differences."""

from esolangs.languages.container.generator import _packed_program, block_bits


def packed_max(n: int) -> int:
    """The descending full-width differences lose one sign per forced reset."""
    s = block_bits(n)
    size = 1 << s
    blocks = 1 << (n - s)
    weights = [1 << k for k in reversed(range(n))]
    fixed = len(_packed_program(n, weights, s, iter([0]))) - 1
    limit = (1 << size) - 1
    digits = len(str(limit))
    run = limit // 10 ** (digits - 1)
    # Row addresses blocks+1..2*blocks-1 gain a digit at each decimal cut.
    jumps = blocks - 1
    addresses = jumps
    cut = 10
    while cut < 2 * blocks:
        addresses += 2 * blocks - max(cut, blocks + 1)
        cut *= 10
    return fixed + digits + (digits + 6) * jumps + addresses - jumps // (run + 1)


def scaling_terms(n: int, _: str) -> dict[str, int]:
    return {"P": packed_max(n) if n >= 6 else 0}
