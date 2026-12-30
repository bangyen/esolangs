"""The simplest REFRACTRAN generator: a full decision tree, two primes a node.

An input is the exponent of a prime of its own, and the value carries the prime
of the node it stands at, a leaf's 3 for zero or 2 for one, so register 2 ends
at the answer.  The search passes a node's ``marker/counter`` and reflects
there; going back it meets the one child's fraction first, which needs the
input's prime, then the zero child's.  Two equal leaves would share a
denominator and trade the value for ever, so a constant subtable is a leaf.
"""

from functools import partial
from itertools import count, islice

from esolangs.generation.decision import DecisionNode


def plain(table: str) -> str:
    size = len(table)
    n = size.bit_length() - 1
    found = (p for p in count(2) if all(p % q for q in range(2, int(p**0.5) + 1)))
    primes = list(islice(found, 2 * size + n))
    inputs, free = primes[2 : n + 2], iter(primes[n + 2 :])
    counters: dict[str, int] = {}
    nodes = []
    # A node is its path; a level's nodes run from its last to its first.
    paths = [""]
    while paths:
        below = []
        for path in paths:
            step = size >> len(path)
            part = table[int(path or "0", 2) * step :][:step]
            if len(set(part)) == 1:
                counters[path] = 3 - int(part[0])
            else:
                counters[path] = next(free)
                nodes.append((path, next(free)))
                below += [path + "1", path + "0"]
        paths = below
    # A lone 3 names no 2, so ``2^0`` names register 2 for the dump to read.
    root = "2^0*3" if counters[""] == 3 and not nodes else str(counters[""])
    program = ["*".join([root, *(f"{p}^$" for p in inputs)])]
    for path, marker in nodes:
        program.append(f"1/{counters[path + '0'] * marker}")
        program.append(f"{inputs[len(path)]}/{counters[path + '1'] * marker}")
        program.append(f"{marker}/{counters[path]}")
    return " ".join(program)


def _diagram(
    table: str, n: int, *, shared: bool
) -> tuple[tuple[DecisionNode, ...], int]:
    """The generator's diagram with a node for each ignored input."""
    nodes = [DecisionNode(n, 0, 0), DecisionNode(n, 1, 1)]
    found: dict[DecisionNode, int] = {}
    row = [int(bit) for bit in table]
    for level in reversed(range(n)):
        above = []
        for zero, one in zip(row[::2], row[1::2], strict=True):
            if zero == one < 2:
                above.append(zero)
                continue
            # A node's two children need denominators of their own.
            if zero == one:
                nodes.append(nodes[zero])
            node = DecisionNode(level, zero, len(nodes) - 1 if zero == one else one)
            if not shared or node not in found:
                found[node] = len(nodes)
                nodes.append(node)
            above.append(found[node])
        row = above
    return tuple(nodes), row[0]


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": ("reduced_diagram", partial(_diagram, shared=True)),
    # Last, as both off leave the full tree.
    "shared subtrees": ("reduced_diagram", partial(_diagram, shared=False)),
    "input orders": ("named_orders", lambda inputs: [list(inputs)]),
    "four rows a prime": ("_INSIDE", (1,)),
    "packed bank": ("_bank", ...),
    "positive weights": ("signed_sum", None),
}
