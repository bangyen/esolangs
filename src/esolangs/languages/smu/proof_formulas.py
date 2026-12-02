"""Four-row dictionary accounting."""

from .generator import packed_size


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """D counts the dictionary, block tokens and intervening gaps."""
    return {"D": packed_size(n) if n >= 10 else 0}
