"""The simplest 67tag generator: the next-zero tree, every leaf hopping to the root.

Pass 1 turns each 0 into a skip of the regions past its own and drops each 1;
pass 2's node pops the first skip left and lands on the subtree after that 0.
A leaf hops straight to the exit of its answer, which re-enqueues 0 or 1 and
jumps to the end, where the answer regions keep them.
"""


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    head = ["/", "E", "0", "/", "E", "1", "/", "TAU", str(10 + 2 * n)]
    for j in range(1, n + 1):
        head += ["/", str(2 ** (n + 1 - j) - 1)]
    head += ["0", "/"]
    end1 = len(head)
    out: list[str | tuple[str, int]] = list(head)

    def node(i: int, row: str) -> None:
        out.extend(["/", ("hop", int(table[int(row + "1" * (n + 1 - i), 2)]))])
        for j in range(n, i - 1, -1):
            node(j + 1, row + "1" * (j - i) + "0")

    node(1, "")
    exits = [len(out) + 1, len(out) + 4]
    out.extend(["/", "E", "0", "/", "E", "1", "/"])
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
    "leaves chain to the next leaf of their answer": ("_CHAIN", False),
    "pointers into one shared run of answer leaves": ("_SHARED", False),
}
