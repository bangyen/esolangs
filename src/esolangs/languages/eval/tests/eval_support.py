"""Eval's reorder catalog: the test-only oracle that ``eval`` needs no reorder."""

from functools import cache
from math import factorial

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.projection import essential_inputs
from esolangs.languages.eval.generator import PAIR, _ordered

# ``~`` swaps the active stack, ``*`` reverses it, ``=`` pops it onto the
# other. Moving values across reverses them.
_EVAL_TREE_STACK, _EVAL_READ_STACK = 0, 1


def _eval_ordered(truth_table: str, ops: str) -> str:
    """Emit one input order's linear lookup; see :func:`eval`."""
    n = _validate_truth_table(truth_table)
    source = _ordered(truth_table, n, essential_inputs(truth_table, n)).source
    staged = n * len(PAIR[0])
    return source[:staged] + ops + source[staged:]


# Longest op string worth building.  Costs run to roughly 3 characters per
# displaced input, and an arrangement that expensive has already lost to the
# folds it was meant to buy; the cap also bounds how deep any program can
# reach, which is what makes the construction below finite.
_EVAL_MAX_OPS = 16


# Reorder words, built not stored: skeletons over ``~``, ``*`` and
# ``=``-runs with ``~~``, ``**`` and adjacent ``=``-runs ruled out, run
# lengths pinned by conservation (``~`` parity fixes direction; out-runs
# and in-runs must balance at every prefix so the tree stack ends empty),
# enumerated by length then ``~`` < ``*`` < ``=``.
# The law over-approximates only (37255 words for 735 arrangements;
# first-claim-wins discards the rest), so nothing is lost, only re-spelled;
# byte-identical to the 735-entry catalog at n = 1..14.  Finite at every
# n: a word moves at most six values, so reach plateaus (620, 691, 717,
# 728, 733, 735 over n = 7..12).  ``test_reorder_catalog_matches_search``
# replays the old BFS.
_EVAL_OP_RANK = {"~": 0, "*": 1, "=": 2}


def _eval_skeletons(max_ops: int) -> list[str]:
    """Reorder-word skeletons, ``E`` marking an ``=``-run of unfixed length."""
    out: list[str] = []

    def grow(skeleton: str, last: str, cost: int) -> None:
        if skeleton:
            out.append(skeleton)
        if cost >= max_ops:
            return
        for char in "~*E":
            if char == last and char != "E":
                continue
            if char == "E" and last == "E":
                continue
            if not skeleton and char != "~":
                continue
            grow(skeleton + char, char, cost + 1)

    grow("", "", 0)
    return out


def _eval_run_directions(skeleton: str) -> list[int]:
    """Which stack each ``E`` run pops from, by the ``~`` parity before it."""
    active = _EVAL_TREE_STACK
    directions: list[int] = []
    for char in skeleton:
        if char == "~":
            active = 1 - active
        elif char == "E":
            directions.append(active)
    return directions


def _eval_fill_runs(
    skeleton: str,
    directions: list[int],
    budget: int,
    words: set[str],
) -> None:
    """Add every word spelling ``skeleton`` whose runs balance within budget."""
    count = len(directions)
    last = count - 1

    def fill(index: int, spent: int, balance: int, runs: tuple[int, ...]) -> None:
        side = directions[index]
        remaining = count - index - 1
        ceiling = budget - spent - remaining
        if side == _EVAL_TREE_STACK:
            # An in-run can only carry back what is already parked.
            ceiling = min(ceiling, balance)
        if index == last:
            # The last run is an in-run of exactly ``balance``: anything
            # shorter leaves values stranded on the tree stack, anything
            # longer pops it empty.  A run still has to be non-empty and
            # still has to fit what the cap leaves.
            if 1 <= balance <= ceiling:
                parts = iter((*runs, balance))
                words.add(
                    "".join(
                        "=" * next(parts) if char == "E" else char for char in skeleton
                    )
                )
            return
        for length in range(1, ceiling + 1):
            shift = length if side == _EVAL_READ_STACK else -length
            fill(index + 1, spent + length, balance + shift, (*runs, length))

    fill(0, 0, 0, ())


@cache
def _eval_reorder_catalog(max_ops: int = _EVAL_MAX_OPS) -> tuple[str, ...]:
    """Every reorder word the cap admits, shortest first then ``~*=``."""
    words: set[str] = set()
    for skeleton in _eval_skeletons(max_ops):
        directions = _eval_run_directions(skeleton)
        if not directions:
            # No transfers: the only word worth emitting is a bare
            # reversal of the read stack; longer identity spellings are
            # discarded by the fold anyway.
            if skeleton == "~*~":
                words.add(skeleton)
            continue
        if directions[-1] == _EVAL_READ_STACK:
            # A final out-run leaves the balance positive (values parked),
            # so it spells no word; 32721 of 65535 skeletons.
            continue
        _eval_fill_runs(
            skeleton, directions, max_ops - (len(skeleton) - len(directions)), words
        )
    ordered = sorted(
        words, key=lambda word: (len(word), [_EVAL_OP_RANK[c] for c in word])
    )
    return ("", *ordered)


@cache
def _eval_stack_programs(n: int) -> dict[tuple[int, ...], str]:
    """Shortest ops rearranging the staged bits into each arrangement."""
    reached: dict[tuple[int, ...], str] = {}
    # Arrangements are permutations, so ``n!`` claimed is exhaustive, not
    # a heuristic.  Fires at n <= 4; from n = 5 reach is 119 of 120.
    everything = factorial(n)
    for ops in _eval_reorder_catalog():
        stacks: tuple[list[int], list[int]] = ([], list(range(n)))
        active = _EVAL_TREE_STACK
        for op in ops:
            if op == "~":
                active = 1 - active
            elif op == "*":
                stacks[active].reverse()
            elif stacks[active]:
                stacks[1 - active].append(stacks[active].pop())
            else:
                break
        else:
            arrangement = tuple(stacks[_EVAL_READ_STACK])
            if (
                active == _EVAL_TREE_STACK
                and not stacks[_EVAL_TREE_STACK]
                and arrangement not in reached
            ):
                reached[arrangement] = ops
                if len(reached) == everything:
                    break
    return reached
