"""Source counts for the counted templates; a shared template's exact terms."""

from esolangs.languages.dragon_eater_67_loves_eating_children.chunks import (
    load_chain,
    widths,
)
from esolangs.languages.dragon_eater_67_loves_eating_children.generator import (
    CHUNKED_FROM,
)
from esolangs.languages.dragon_eater_67_loves_eating_children.shared import (
    shared_bounds,
)

#: Only a counted template ends by testing P's last entry.
_COUNTED_TAIL = ",v[,!!],"


def execution_terms(n: int, program: str) -> dict[str, int]:
    """X: the exact worst steps of any route but the plain tree."""
    return {"X": _shared(n, program)[0]}


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """W: the exact peak of any route but the plain tree."""
    return {"W": _shared(n, program)[1]}


def _shared(n: int, program: str) -> tuple[int, int]:
    """Exact bounds where the tree formulas do not apply (shared.py).

    Only a shared template starts by building ``X = [E, hot]``: ``!v!v``.
    From n=4 the chunk lookup may ship, whose queue the tree formulas miss.
    """
    shared = program.startswith("!v!v!^!.^")
    if shared or n >= CHUNKED_FROM or program.endswith(_COUNTED_TAIL):
        return shared_bounds(program)
    return 0, 0


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """R: the most characters the shorter of the tree and the chunk lookup takes."""
    if n < CHUNKED_FROM:
        return {"R": 0}
    return {"R": min(11 * (1 << n) + 19 * n - 18, _chunk_cap(n))}


def _chunk_cap(n: int) -> int:
    """Price the chunk lookup with every input essential.

    An item's changes cost at most 4 a chunk and 1 over a chain, only on
    3, 1, 3, 1, ... (test_item_changes_stay_under_their_price).  Were every
    item on that one sequence the item inputs would be ignored, so one item
    costs a character less.
    """
    forks, chunk, item = widths(n)
    chunks, items, forked = 1 << chunk, 1 << item, forks > 0
    load = sum(len(part) if isinstance(part, str) else 1 for part in load_chain(forks))
    chars = (load + 6) * forked + 4
    chars += chunk * (16 + 2 * forked) + chunks - 1
    chars += 16 * item + 3 * (items - 1) + 17
    # The fixed tail ends on seven empty queues, seven drops and four answers.
    chars += 63
    # X's empty queues, the items' and the nest, then every item's changes.
    chain = items + 6 * chunks - 4 + items * (5 * chunks + 1)
    if not forked:
        return chars + chain + 1
    # A fork takes 18 characters, and a chain is reached through S.
    return chars + 18 * ((1 << forks) - 1) + (chain + 2 * forks + 6) * (1 << forks) - 1
