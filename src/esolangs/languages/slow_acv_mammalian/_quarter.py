"""Emit the two-bit prefix used by Mammalian's quarter folds."""

from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class QuarterFold:
    index: int
    digit: int
    stride: int

    def offset(self, index: int) -> int:
        """Address the live quarters in their original order."""
        return (index - (index > self.index)) * self.stride


def quarter_routes[State](
    state: State,
    pos: int,
    width: int,
    read: Callable[[State, int], tuple[list[str], State, State]],
    jump: Callable[[State, int], list[str]],
    finish: Callable[[State, int, int], list[str]],
) -> list[str]:
    """Reserve five forward windows, then join the live exits."""
    one, two, three, four, join = (pos + i * width for i in range(1, 6))
    root, left, right = read(state, one)
    skip = jump(left, three)
    # The zero exit jumps over the entire right subtree. The right read
    # can then land beyond its running sum without crossing the left read.
    upper, upper_zero, upper_one = read(right, two)
    lower, lower_zero, lower_one = read(left, four)
    tokens: list[str] = []
    for block in (
        root + skip,
        upper + finish(upper_zero, 2, join),
        finish(upper_one, 3, join),
        lower + finish(lower_zero, 0, join),
        finish(lower_one, 1, join),
    ):
        assert len(block) < width
        tokens.extend(block)
        tokens.extend(["SEED"] * (width - len(block) - 1))
        tokens.append("SPRINT")
    return tokens
