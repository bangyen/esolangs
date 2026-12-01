"""Upper-bound sparse shared trees by counts of emitted cofactor bodies."""

from collections import Counter
from functools import cache
from itertools import product
from math import comb

# Count of zero rows, entry level (identified by width), and incoming side.
type _Node = tuple[int, int, int]
type _Choice = tuple[bool, int, tuple[_Node, ...], tuple[int, ...]]


@cache
def _splits(width: int, zeros: int, entry: int, side: int) -> tuple[_Choice, ...]:
    half = width // 2
    choices: list[_Choice] = []
    for left in range(max(0, zeros - half), min(half, zeros) + 1):
        right = zeros - left
        children: list[_Node] = []
        leaves: list[int] = []
        for branch, count in enumerate((left, right)):
            if count in (0, half):
                leaves.append(2 * branch + (count == 0))
            else:
                children.append((count, width, branch))
        choices.append((True, left, tuple(children), tuple(leaves)))
        if left == right and left not in (0, half):
            # Equal counts may be equal residuals. Then keep the old entry.
            choices.append((False, left, ((left, entry, side),), ()))
    return tuple(choices)


@cache
def sparse_marker_bound(n: int, zeros: int) -> int:
    """Bound shared markers across all placements of the given zero rows."""
    frontier = {(((zeros, 0, -1),), (0, 0, 0, 0)): 0}
    for depth in range(n):
        width = 1 << (n - depth)
        following: dict[tuple[tuple[_Node, ...], tuple[int, ...]], int] = {}
        for (live, leaves), cost in frontier.items():
            choices = product(*(_splits(width, *node) for node in live))
            for options in choices:
                active: Counter[tuple[int, int, int]] = Counter()
                lefts: Counter[tuple[int, int, int]] = Counter()
                exits: dict[
                    tuple[int, int, int], tuple[tuple[_Node, ...], tuple[int, ...]]
                ] = {}
                direct: list[_Node] = []
                direct_leaves: list[int] = []
                for node, option in zip(live, options, strict=True):
                    count, entry, side = node
                    test, left, children, printed = option
                    if test and side >= 0:
                        group = count, left, entry
                        active[group] += 1
                        lefts[group] += side == 0
                        exits[group] = children, printed
                    else:
                        direct.extend(children)
                        direct_leaves.extend(printed)
                half = width // 2
                groups = []
                for group, count in active.items():
                    zeros, left, _ = group
                    children, printed = exits[group]
                    left_count = lefts[group]
                    right_count = count - left_count
                    capacity = min(count, comb(half, left) * comb(half, zeros - left))
                    # Each shared key emits one body. Each mark has a right
                    # reference or at least two left ones.
                    groups.append(
                        [
                            (
                                min(
                                    bodies,
                                    right_count + count - bodies,
                                    right_count + left_count // 2,
                                ),
                                children * bodies,
                                printed * bodies,
                            )
                            for bodies in range(1, capacity + 1)
                        ]
                    )
                for merged in product(*groups):
                    following_nodes = direct.copy()
                    following_leaves = list(leaves)
                    marks = cost
                    for leaf in direct_leaves:
                        following_leaves[leaf] = min(2, following_leaves[leaf] + 1)
                    for extra, children, printed in merged:
                        marks += extra
                        following_nodes.extend(children)
                        for leaf in printed:
                            following_leaves[leaf] = min(2, following_leaves[leaf] + 1)
                    key = tuple(sorted(following_nodes)), tuple(following_leaves)
                    following[key] = max(following.get(key, 0), marks)
        frontier = following
    # A right leaf needs a marker even at one use, a left leaf only at two.
    return max(
        cost
        + sum(count >= (2 if index < 2 else 1) for index, count in enumerate(leaves))
        for (_, leaves), cost in frontier.items()
    )
