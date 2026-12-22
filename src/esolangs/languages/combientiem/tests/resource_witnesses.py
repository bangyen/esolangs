"""Build diagrams attaining both early leaves and the capped node count."""

from random import Random


def every_block(n: int, k: int) -> str:
    """Return a table holding every block of ``2^k`` answers, shuffled.

    The dearest comes first: at index zero every digit is rewritten.
    """
    first = {1: "11", 2: "1110", 3: "10" * 4}[k]
    blocks = [f"{i:0{1 << k}b}" for i in range(1 << (1 << k))]
    blocks.remove(first)
    rng = Random(1847)
    blocks += rng.choices(blocks, k=(1 << (n - k)) - len(blocks) - 1)
    rng.shuffle(blocks)
    return first + "".join(blocks)
