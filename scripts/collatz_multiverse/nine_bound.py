"""Replay the nine-input Collatz Multiverse character maximum."""

from .eight_bound import _verify


def verify() -> None:
    """Check smaller routes and all feasible sixteen-mask tie patterns."""
    _verify(9, 7427, 5238, 149559)


if __name__ == "__main__":
    verify()
