"""A prefix tree over words of flags that only ever moves right."""

from collections.abc import Callable, Sequence

from esolangs.generation.helpers import subtree_ids


def one_way_tree(
    table: str,
    forks: int,
    leaf: Callable[[int], str],
    *,
    one: str,
    zero: str,
    fold: str,
    leads: Sequence[str] = (),
) -> str:
    """Select word ``leaf(i)`` by the first ``forks`` bits, never walking back.

    Each leaf finishes on the empty cell past the last flag of any word, and
    each level one cell further: a fork's one arm leaves its loop there, and
    the zero arm's test one cell on fails.  The caller walks back once, not
    once a word.  ``leads[d]`` goes before each test at depth ``d``.
    """
    ids = subtree_ids(table)
    out: list[str] = []
    pending: list[tuple[int, int] | str] = [(0, 0)]
    while pending:
        item = pending.pop()
        if isinstance(item, str):
            out.append(item)
            continue
        depth, index = item
        if depth == forks:
            out.append(leaf(index))
            continue
        if leads:
            out.append(leads[depth])
        level = ids[depth + 1]
        low = 2 * index
        if level[low] == level[low + 1]:
            out.append(fold)
            pending.extend((">", (depth + 1, low)))
        else:
            out.append(one)
            pending.extend(("]", ">", (depth + 1, low), zero, (depth + 1, low + 1)))
    return "".join(out)
