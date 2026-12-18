"""Snapshot-bit bounds."""

from esolangs.languages.inject.interpreter import _skipped, _spans


def _regex_chars(n: int) -> int:
    """Sum the counted-or-literal regex widths across the halving levels."""
    if n <= 3:
        return (1 << n) - 1
    # For exponents 3..30, floor(i log10(2)) = floor(3i/10).
    # The quotient's full decades contribute 15q(q-1)+9q; the last
    # decade adds 3q per term and crosses the local widths at i=4 and 7.
    compact = min(n, 31)
    q, r = divmod(compact, 10)
    digits = 15 * q * (q - 1) + 9 * q + 3 * q * r + max(0, r - 4) + max(0, r - 7)
    # Above exponent 30 each term uses only full 2^31 chunks of width 13.
    return 4 * compact - 5 + digits + 13 * ((1 << max(0, n - 31)) - 1)


def _constant(program: str) -> bool:
    return program.startswith(("readto a\nreadto a\n", "readto a\nsend z\n"))


def execution(n: int, program: str) -> int:
    """Worst commands of the route ``program`` took.

    The constant reader runs n + 7 and the loop 8n + 12.  The halving
    reads every input and runs eight lines per tested input and three per
    ignored one, plus ten.  A tree runs its longest path (:func:`_longest`).
    """
    if _constant(program):
        return n + 7
    if program.startswith("L;"):
        return 8 * n + 12
    if "\ninject t=" in program:
        tested = program.count("skipq") // 2
        return n + 8 * tested + 10 + 3 * (n - tested)
    return _longest(program)


def _longest(program: str) -> int:
    """Lines a tree's longest path executes, through to the halt.

    The tree reads every input before its first test and tests each at
    most once a path, so every path is some row's.  Each ``skip`` or
    ``skipq`` opens a block on the next line, so every jump is forward and
    a path is a longest path in a DAG.  A read leaves one line in its
    block of the data tail, which every path runs through.  A path
    drifting into a shared subtree runs one close per earlier reference:
    139 at n=13 (notes/easy-exact/inject_n13_139.txt), past any 9n + c.
    """
    raw = program.split("\n")
    reads = {line.split()[1] for line in raw if line.startswith("readto ")}
    blocks = _spans(tuple(raw))
    lines = list(raw)
    for name in sorted(reads, key=lambda block: -blocks[block][0]):
        lines.insert(blocks[name][0] + 1, "0")
    image = tuple(lines)
    spans = _spans(image)
    steps = [0] * (len(image) + 1)
    for ind in reversed(range(len(image))):
        command = image[ind].strip().partition(" ")[0]
        follow = steps[ind + 1]
        if command in ("skip", "skipq"):
            jump = _skipped((image, spans, ind, False))[2]
            follow = max(follow, steps[jump]) if command == "skipq" else steps[jump]
        steps[ind] = 1 + follow
    return steps[0]


def workspace_terms(_: int, program: str) -> dict[str, int]:
    """Mark the literal-tail construction."""
    return {"C": int(_constant(program))}
