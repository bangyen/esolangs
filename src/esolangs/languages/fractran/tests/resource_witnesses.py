"""Paths and source-size witnesses for FRACTRAN's prime-state diagram."""

from collections.abc import Iterator

from esolangs.generation.decision import saturated_residual_levels
from tests.proofs._witnesses import _unequal_first


def _pairs(alphabet: int, count: int) -> Iterator[tuple[int, int]]:
    """Visit unequal pairs by increasing larger rank, with equal rank frequencies."""
    if 2 * count == alphabet:
        for low in range(0, alphabet, 2):
            yield low, low + 1
        return
    for high in range(alphabet):
        for shift in range(1, count // alphabet + 1):
            low = high ^ shift
            if low < high:
                yield high, low
                yield low, high


def paired_words(n: int) -> str:
    """Delay the first visit to each word and half-word until its rank is needed."""
    height = saturated_residual_levels(n)
    width = 1 << height
    half = 1 << (width // 2)
    words = []
    for high in range(half):
        for low in range(high):
            words.extend(((high, low), (low, high)))
        words.append((high, high))
    alphabet = [f"{left * half + right:0{width}b}" for left, right in words]
    pairs = _pairs(len(alphabet), 1 << (n - height - 1))
    return "".join(alphabet[rank] for pair in pairs for rank in pair)


def resource_tables(n: int) -> tuple[str, ...]:
    """Return the workspace path and the largest or asymptotically largest sources."""
    if n == 1:
        return ("01",)
    if n <= 4:
        table = {2: "0110", 3: "00010110", 4: "0001010001101001"}[n]
    else:
        table = paired_words(n)
    return _unequal_first(n), table
