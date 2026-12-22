"""Snapshot-bit bounds."""

from esolangs.languages.inject.interpreter import _skipped, _spans


def _constant(program: str) -> bool:
    return program.startswith(("readto a\nreadto a\n", "readto a\nsend z\n"))


def execution(n: int, program: str) -> int:
    """Worst commands of the route ``program`` took.

    The constant reader runs n + 7 and the loop 8n + 12, after two lines
    and one a row where symbols hold several.  The halving
    reads every input and runs eight lines per tested input and three per
    ignored one, plus ten.  A tree runs its longest path (:func:`_longest`).
    """
    if _constant(program):
        return n + 7
    rows = _packed_rows(program)
    extra = rows + 2 if rows else 0
    if "\nsend t\n" not in program:
        return _longest(program)
    if "\nL;\n" in program:
        return 8 * n + 12 + extra
    tested = program.count("skipq") // 2
    return n + 8 * tested + 10 + 3 * (n - tested) + extra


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


def _packed_rows(program: str) -> int:
    """Rows a symbol of the packed table holds, 0 where it is unpacked."""
    head = r"inject t=(\D)/"
    return program.partition("\n")[0].count("0") if program.startswith(head) else 0
