"""The simplest 67tag generator: the skip tree with exits at every level.

Pass 1 turns each input into a skip of its 1-subtree, pass 2 walks the tree,
and every node ends with exits a leaf or a child's exit hops to; the root's
re-enqueue 0 or 3 and jump to the end, where the answer regions keep them.
"""


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    span = [0] * (n + 2)
    span[n + 1] = 2
    for i in range(n, 0, -1):
        span[i] = 2 * span[i + 1] + 6
    head = ["/", "E", "0", "/", "E", "3", "/", "TAU", str(9 + 3 * n)]
    for i in range(1, n + 1):
        head += ["/", str(span[i + 1]), "0"]
    head.append("/")
    end1 = len(head)
    out: list[str | tuple[str, int]] = list(head)
    exits: list[int] = []

    def node(i: int, row: int, e0: int, e1: int) -> None:
        if i == n + 1:
            out.extend([("hop", e1 if table[row] == "1" else e0), "/"])
            return
        m0, m1 = len(exits), len(exits) + 1
        exits.extend([-1, -1])
        out.append("/")
        node(i + 1, 2 * row + 1, m0, m1)
        out.append("/")
        node(i + 1, 2 * row, m0, m1)
        exits[m0] = len(out)
        out.extend(["E", "0", "/"] if i == 1 else [("hop", e0), "/"])
        exits[m1] = len(out)
        out.extend(["E", "3", "/"] if i == 1 else [("hop", e1), "/"])

    node(1, 0, -1, -1)
    size = len(out)
    words = []
    for p, word in enumerate(out):
        if isinstance(word, tuple):
            words.append(str(exits[word[1]] - (p + 2)))
        elif word == "E":
            words.append(str(size - (p + 3)))
        elif word == "TAU":
            words.append(str(size - end1))
        else:
            words.append(word)
    return "6" + " $" * n + "|" + " ".join(words)


ROUTES = {
    "exits every fifth level": ("_RELAY", 1),
}
