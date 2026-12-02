"""Replay the ten-input Collatz Multiverse character maximum."""

from .eight_bound import _verify


def verify() -> None:
    """Check smaller routes and all feasible sixteen-mask tie patterns."""
    _verify(10, 11685, 7427, 411713)


if __name__ == "__main__":
    verify()
