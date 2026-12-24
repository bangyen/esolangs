"""The simplest FRACTRAN generator: a full decision tree, a prime a node.

An input is the exponent of a prime of its own.  A node's first fraction needs
its input's prime as well, so it runs on a 1 and the second on a 0.
"""

from itertools import count, islice


def plain(table: str) -> str:
    size = len(table)
    n = size.bit_length() - 1
    found = (p for p in count(3) if all(p % q for q in range(2, int(p**0.5) + 1)))
    primes = list(islice(found, n + size - 1))
    inputs, nodes = primes[:n], [0, *primes[n:]]
    # Node ``i`` has the children ``2i`` and ``2i + 1``, and then the answers.
    ends = [*nodes, *(1 + int(bit) for bit in table)]
    program = ["*".join([str(nodes[1]), *(f"{p}^$" for p in inputs)])]
    for node in range(1, size):
        prime = inputs[node.bit_length() - 1]
        program.append(f"{ends[2 * node + 1]}/{nodes[node]}*{prime}")
        program.append(f"{ends[2 * node]}/{nodes[node]}")
    return " ".join(program)


ROUTES = {
    "packed exponents": ("_bank", None),
    "counts": ("_count_layouts", ()),
    "split": ("_split_layouts", ()),
    "state walk": ("_walk_layouts", ()),
}
