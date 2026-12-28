"""The simplest StackFlow generator: a decision tree with a symbol a branch.

A branch waits on stack 1 if the last bit read was 0, on stack 2 if it was 1.  Its
rule puts the next two there and pops an input, last first, whose rule pops one.
"""

from itertools import count, product

_NAMES = [chr(code) for code in range(33, 127) if chr(code) not in "`\\01h$"]


def plain(table: str) -> str:
    """Name the branches on each stack in order, the shortest names first."""
    size = len(table)
    n = size.bit_length() - 1
    names = (
        "".join(name) for width in count(1) for name in product(_NAMES, repeat=width)
    )
    spelled = [next(names) for _ in range(size)]
    # Branch 1 is the root; branch b leads to 2b and 2b + 1, from ``size`` on answers.
    sides: list[list[int]] = [[1], []]
    for branch in range(2, size):
        sides[branch % 2].append(branch)
    name = {b: spelled[at] for side in sides for at, b in enumerate(side)}
    for at in range(size, 2 * size):
        # The last input comes first, so the path spells the row backwards.
        name[at] = table[int(f"{at:b}"[:0:-1], 2)]
    stacks = []
    for side, waiting in enumerate(sides):
        leaves = {name[at] for at in range(size + side, 2 * size, 2)}
        rules = ["`h`: halt"]
        rules += [
            f"`{bit}`: push `{bit}` on {n + 4}; pop {n + 3}" for bit in sorted(leaves)
        ]
        rules += [
            f"`{name[b]}`: push `{name[2 * b]}` on 1; push `{name[2 * b + 1]}` on 2; "
            f"pop {n + 3 - b.bit_length()}"
            for b in waiting
        ]
        stacks.append(("`h`" if side else f"`h` `{name[1]}`", rules))
    stacks += [("`h` `$`", ["`h`: halt", "`0`: pop 1", "`1`: pop 2"])] * n
    stacks += [("`h`", ["`h`: halt"]), ("`0`", ["`0`: halt", "`1`: halt"])]
    parts = []
    for i, (contents, rules) in enumerate(stacks, 1):
        head = f"Stack {i}"
        listed = "\n".join(f"* {rule}" for rule in rules)
        parts.append(
            f"{head}\n{'-' * len(head)}\n\n"
            f"Initial contents: {contents}\n\nRules:\n\n{listed}"
        )
    return "\n\n".join(parts)


ROUTES = {
    "constants": ("collapse", lambda table: table),
    "ignored inputs": ("readings", lambda _, n: [list(range(n))]),
    "shared subtrees": ("_place", lambda at: at),
    "signed weights": ("signed_sums", ()),
    "stored table": ("stored_table", ...),
    "blocks of two rows": ("_LOW", (2,)),
    "blocks of four rows": ("_LOW", (1,)),
    "state walk": ("machine", None),
    "six rows a symbol": ("_SIX", 99),
}
