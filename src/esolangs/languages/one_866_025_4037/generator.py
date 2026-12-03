r"""1-866-025-4037 Boolean program generator: the table's decision tree, read by ``?``.

A node is ``\`\`?AB``: the head ``?`` reads a bit and continues as ``A``
on 1, ``B`` on 0.  A leaf is ``\`0\`kk`` or ``\`1\`kk``, which prints its
bit and returns ``\`kk`` (I), a head with too few arguments, so the run
halts.  A node whose halves agree above the leaves still reads its bit, as
``\`\`W?X`` with the page's W, ``\`\`r\`\`qr\`o\`kkr``: ``W?X``
reduces to ``\`\`?XX``, whose branches both reach ``X``, written once.

Size:
    Theta(T) text worst case, 8 chars a row on parity; n=4 parity: 125
    chars, n=10 parity: 8,189 chars.
"""

from esolangs.generation.helpers import subtree_ids
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

#: Each leaf prints its bit and halts on the identity it returns.
_LEAF = {"0": "`0`kk", "1": "`1`kk"}
#: The page's W: ``W?X`` reads a bit and continues with ``X`` either way.
_SKIP = "``" + "``r``qr`o`kkr" + "?"


def one_866_025_4037(truth_table: str) -> str:
    """Build a program printing ``truth_table[row]`` for the input bits."""
    ids = subtree_ids(truth_table)
    n = len(ids) - 1
    parts: list[str] = []
    # A stack of nodes emitted in order: O(T).
    work: list[tuple[int, int]] = [(0, 0)]
    while work:
        depth, k = work.pop()
        if depth == n:
            parts.append(_LEAF[truth_table[k]])
            continue
        lo, hi = 2 * k, 2 * k + 1
        # The skip costs 15 chars against a second copy of at least 15.
        if depth + 1 < n and ids[depth + 1][lo] == ids[depth + 1][hi]:
            parts.append(_SKIP)
            work.append((depth + 1, lo))
        else:
            parts.append("``?")
            work += [(depth + 1, lo), (depth + 1, hi)]
    return "".join(parts)


def one_866_025_4037_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return one_866_025_4037(request.table)
