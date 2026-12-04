"""Named witnesses for the generated resource bounds."""

from random import Random

from tests.proofs._witnesses import _intercal_chars_worst, _intercal_worst


def _other_witnesses(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    return (
        (_intercal_worst(n), *((_intercal_chars_worst(n),) if n <= 23 else ()))
        if 3 <= n <= 25
        else ()
    )


def resource_tables(n: int) -> tuple[str, ...]:
    """Return attaining tables for the resource ledger."""
    return (*_other_witnesses(n), packed_witness(n))


def _pair_member(rank: int, alphabet: int, side: int) -> int:
    """Enumerate distinct off-diagonal pairs, evenly covering each alphabet."""
    shift, i = divmod(rank, alphabet)
    return (i + 1 + shift) % alphabet if side else i


def _matching_member(slot: int, count: int) -> int:
    """Use each rank once per round, always with a different sibling."""
    turn, pos = divmod(slot, count)
    half = count // 2
    return half + (pos // 2 + turn) % half if pos % 2 else pos // 2


def _word_rank(n: int, index: int) -> int | None:
    """Index a hard table without constructing its exponentially large prefix."""
    p, side = divmod(index, 2)
    if n <= 35:
        if p < 40000:
            return _pair_member(p, 10000, side)
        return 10000 + _pair_member(p - 40000, 40000, side)
    if n <= 40:
        repeats = 8 if n < 40 else 12
        count = 2 * ((1 << (n - 5)) // (2 * repeats))
        return _pair_member(_matching_member(p, count), 54000, side)
    if index >= 1 << 37:
        return None
    rank = _matching_member(index // 4, 1 << 33)
    atom = _pair_member(rank, 1 << 19, p % 2)
    return _pair_member(atom, 54000, side)


def packed_witness(n: int) -> str:
    """Attain the packed price with full-width literals and an expensive diagram."""
    if n <= 3:
        return ("10", "1011", "01100100")[n - 1]
    if n <= 21:
        rng = Random(1847)
        return "".join(
            f"{rng.randrange(10000, 65536):016b}" for _ in range(1 << (n - 4))
        )
    alphabet = [
        f"{v:016b}"
        for v in range(10000, 65536)
        if 0 < v >> 8 < 255 and 0 < v % 256 < 255 and v >> 8 != v % 256
    ]
    return "".join(
        alphabet[rank] if (rank := _word_rank(n, i)) is not None else "1010010101011010"
        for i in range(1 << (n - 4))
    )
