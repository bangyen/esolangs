"""Reduce exactly addressed banks with bounded jumps and single-use decay counters."""

from collections.abc import Iterator

from esolangs.languages.flipscript.generator import _BANK_BITS, _banks, _setup

# The forward and reverse skips span two lines per bank plus framing.
# 2^51 banks leave both distances below the binary64 integer limit.
PREFIX_BITS = 60


def _node(height: int, side: str, *, root: bool) -> Iterator[str]:
    yield "down num T=1"
    # Each pass consumes the first unused timer and skips the remaining ones.
    for _ in range(height - 1):
        yield "down jump 2-T"
        yield "down decay(1) num T=0"
    yield "down jump T+1"
    if root:
        yield from ("down jump 4", "down num Z=V-U*Q+U", "down output(Z)", "down stop")
    else:
        # On the write pass the counter retains the selected bit. On its next
        # visit it sets Z exactly when that bit was one. Then the node expires.
        yield from (
            "down jump 8",
            "down decay(2) jump 2",
            "down jump 6",
            "down num N=V-U*Q+U+1",
            "down num Z=0",
            "down decay(N) num Z=1",
            "down decay(1) jump 2",
            f"down num {side}=Z",
        )


def _groups(table: str, n: int, prefix: int) -> Iterator[str]:
    height = n - prefix
    groups = 1 << height
    high = prefix - _BANK_BITS
    batch = 2 * (1 << high) + 6
    rank = 0
    for done in range(1, groups + 1):
        side = "U" if done % 2 else "V"
        yield "down decay(1) jump 2"
        yield f"down jump {batch + 1}"
        yield from _banks(table[rank::groups], _BANK_BITS, high)
        yield from (
            "num W=W/D",
            "num X=W%1",
            f"num {side}=W-X%2",
            f"up jump {batch + 2}",
        )
        # In bit-reversed leaf order, each carry finishes a parent whose
        # selector is the next physical input, starting at the bottom.
        levels = (done & -done).bit_length() - 1
        for level in range(1, levels + 1):
            side = "U" if (done >> level) % 2 else "V"
            yield from _node(level, side, root=level == height)
        rank ^= groups - (groups >> (levels + 1))


def swept_lookup(table: str, n: int, prefix: int = PREFIX_BITS) -> str:
    """Decode a prefix in every group, then read one suffix bit per forward pass."""
    lines = _setup(prefix, range(prefix))
    lines.extend(("num U=0", "num V=0", "up flip(1==1)", "down num Q=input"))
    lines.extend(_groups(table, n, prefix))
    lines.append("flip(1==1)")
    return "\n".join(lines)
