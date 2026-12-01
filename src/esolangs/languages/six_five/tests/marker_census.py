"""Upper-bound sparse shared trees by counts of emitted cofactor bodies."""

from collections import Counter
from functools import cache, reduce
from itertools import combinations_with_replacement, product
from math import comb
from operator import or_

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


type _Leaves = tuple[int, ...]
type _Profile = tuple[tuple[_Node, ...], _Leaves]
type _Frontier = dict[_Profile, int]


def _leaf_marks(leaves: _Leaves) -> int:
    return sum(count >= (2 if index < 2 else 1) for index, count in enumerate(leaves))


def _join_leaves(before: _Leaves, added: _Leaves) -> _Leaves:
    return tuple(min(2, a + b) for a, b in zip(before, added, strict=True))


def _transitions(width: int, live: tuple[_Node, ...]) -> _Frontier:
    outcomes: _Frontier = {}
    # Permuting split choices among equal incoming descriptions changes nothing.
    grouped = Counter(live)
    ordered = tuple(node for node, count in grouped.items() for _ in range(count))
    choices = (
        combinations_with_replacement(_splits(width, *node), count)
        for node, count in grouped.items()
    )
    for options in product(*choices):
        active: Counter[tuple[int, int, int]] = Counter()
        lefts: Counter[tuple[int, int, int]] = Counter()
        exits: dict[
            tuple[int, int, int], tuple[tuple[_Node, ...], tuple[int, ...]]
        ] = {}
        direct: list[_Node] = []
        direct_leaves: list[int] = []
        for node, option in zip(
            ordered, (opt for group in options for opt in group), strict=True
        ):
            zeros, entry, side = node
            test, left, children, printed = option
            if test and side >= 0:
                name = zeros, left, entry
                active[name] += 1
                lefts[name] += side == 0
                exits[name] = children, printed
            else:
                direct.extend(children)
                direct_leaves.extend(printed)
        half = width // 2
        groups = []
        for name, count in active.items():
            zeros, left, _ = name
            children, printed = exits[name]
            left_count = lefts[name]
            right_count = count - left_count
            capacity = min(count, comb(half, left) * comb(half, zeros - left))
            # A mark needs a right reference or at least two left ones.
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
            following = direct.copy()
            printed_leaves = direct_leaves.copy()
            marks = 0
            for extra, children, printed in merged:
                marks += extra
                following.extend(children)
                printed_leaves.extend(printed)
            leaves = tuple(min(2, printed_leaves.count(index)) for index in range(4))
            key = tuple(sorted(following)), leaves
            outcomes[key] = max(outcomes.get(key, 0), marks)
    return outcomes


def _step(width: int, frontier: _Frontier) -> _Frontier:
    profiles: dict[tuple[_Node, ...], list[tuple[_Leaves, int]]] = {}
    for (live, leaves), cost in frontier.items():
        profiles.setdefault(live, []).append((leaves, cost))
    following: _Frontier = {}
    for live, incoming in profiles.items():
        for (next_live, printed), marks in _transitions(width, live).items():
            for leaves, cost in incoming:
                key = next_live, _join_leaves(leaves, printed)
                following[key] = max(following.get(key, 0), cost + marks)
    return following


def _frontier(n: int, zeros: int, stop: int = 1) -> _Frontier:
    frontier = {(((zeros, 0, -1),), (0, 0, 0, 0)): 0}
    for depth in range(n - (stop.bit_length() - 1)):
        frontier = _step(1 << (n - depth), frontier)
    return frontier


@cache
def sparse_marker_bound(n: int, zeros: int) -> int:
    """Bound shared markers across all placements of the given zero rows."""
    return max(
        cost + _leaf_marks(leaves) for (_, leaves), cost in _frontier(n, zeros).items()
    )


def eleven_zero_suffixes() -> _Frontier:
    """Keep width-eight profiles that can use at least 36 total markers."""

    @cache
    def tail_transitions(width: int, live: tuple[_Node, ...]) -> _Frontier:
        return _transitions(width, live)

    @cache
    def suffix_bound(width: int, live: tuple[_Node, ...], leaves: _Leaves) -> int:
        if width == 1:
            return _leaf_marks(leaves)
        return max(
            cost + suffix_bound(width // 2, next_live, _join_leaves(leaves, printed))
            for (next_live, printed), cost in tail_transitions(width, live).items()
        )

    return {
        (live, leaves): cost
        for (live, leaves), cost in _frontier(8, 11, 8).items()
        if cost + suffix_bound(8, live, leaves) >= 36
    }


def _exact_suffix_marks(masks: tuple[int, ...], leaves: _Leaves) -> int:
    """Count paired residuals from width-eight right edges with entry 16."""
    incoming = [(8, 16, mask, 1) for mask in masks]
    printed = list(leaves)
    marks = 0
    for width in (8, 4, 2):
        pending: list[tuple[int, int, int, int]] = []
        bodies: Counter[tuple[int, int]] = Counter()
        for size, entry, mask, side in incoming:
            if size != width:
                pending.append((size, entry, mask, side))
                continue
            half = width // 2
            left, right = divmod(mask, 1 << half)
            if left == right:
                pending.append((half, entry, left, side))
            else:
                bodies[entry, mask] += 1 + side
        for (_, mask), refs in bodies.items():
            marks += refs >= 2
            half = width // 2
            for side, arm in enumerate(divmod(mask, 1 << half)):
                if arm in (0, (1 << half) - 1):
                    printed[2 * side + (arm == 0)] += 1
                else:
                    pending.append((half, width, arm, side))
        incoming = pending
    return marks + _leaf_marks(tuple(printed))


def suffix_covers_all_columns(
    live: tuple[_Node, ...], leaves: _Leaves, cost: int
) -> bool:
    """Whether exact suffix masks can cover all eight columns and reach 36."""
    choices = [
        combinations_with_replacement(
            (mask for mask in range(1, 255) if mask.bit_count() == zeros), count
        )
        for zeros, count in Counter(zeros for zeros, _, _ in live).items()
    ]
    for groups in product(*choices):
        masks = tuple(mask for group in groups for mask in group)
        if (
            reduce(or_, masks) == 255
            and cost + _exact_suffix_marks(masks, leaves) >= 36
        ):
            return True
    return False
