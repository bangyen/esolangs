"""The simplest FRACTRAN generator: a full decision tree, a prime a node.

An input is the exponent of a prime of its own.  A node's first fraction needs
its input's prime as well, so it runs on a 1 and the second on a 0.
"""

from itertools import count, islice

from esolangs.generation.decision import DecisionNode
from esolangs.languages.fractran.interpreter.index import SMALL_BASE


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    found = (p for p in count(3) if all(p % q for q in range(2, int(p**0.5) + 1)))
    inputs, states = list(islice(found, n)), found
    program: list[str] = []

    def node(entries: str, depth: int) -> int:
        """Write the fractions of a subtree's nodes and return its state."""
        if depth == n:
            return 1 + int(entries)
        half = len(entries) // 2
        zero, one = node(entries[:half], depth + 1), node(entries[half:], depth + 1)
        state, bit = next(states), inputs[depth]
        # The interpreter indexes a small product whole, a large one by its primes.
        guard = state * bit if state * bit <= SMALL_BASE else f"{state}*{bit}"
        program.extend((f"{one}/{guard}", f"{zero}/{state}"))
        return state

    root = node(table, 0)
    return " ".join(["*".join([str(root), *(f"{p}^$" for p in inputs)]), *program])


def _full(table: str, n: int) -> tuple[tuple[DecisionNode, ...], int]:
    """Return the tree's nodes, none shared and none left out."""
    nodes = [DecisionNode(n, 0, 0), DecisionNode(n, 1, 1)]
    ids = [int(bit) for bit in table]
    for level in range(n - 1, -1, -1):
        halves, ids = ids, list(range(len(nodes), len(nodes) + len(ids) // 2))
        pairs = zip(halves[::2], halves[1::2], strict=True)
        nodes += [DecisionNode(level, zero, one) for zero, one in pairs]
    return tuple(nodes), ids[0]


ROUTES = {
    "ignored inputs": ("readings", lambda _, n: [list(range(n))]),
    "shared subtrees": ("reduced_diagram", _full),
    "signed sum": ("signed_sum", None),
    "packed exponents": ("packed", None),
    "halving decoder": ("_HALVING", False),
    "one word on 3": ("_DIRECT", False),
    "group on 7": ("_GROUP", False),
    "power slots": ("_POWERS", False),
}
SHARING_ROUTE = ("signed sum", "packed exponents", "one word on 3")
