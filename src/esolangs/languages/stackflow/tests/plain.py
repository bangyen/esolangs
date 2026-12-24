"""The simplest StackFlow generator: a decision tree with a symbol a branch.

Stack 1 holds the inputs, last on top.  A 0 pops the branch from stack 2, a 1 from
stack 3, and its rule puts the next branch on both, as a rule may name a stack
only once.  The last input's branches print the answer.
"""


def plain(table: str) -> str:
    size = len(table)
    n = size.bit_length() - 1
    inputs = " ".join(["`h`"] + ["`$`"] * n)
    stacks = [(inputs, ["`h`: halt", "`0`: pop 2", "`1`: pop 3"])]
    for bit in (0, 1):
        rules = ["`h`: halt"]
        for branch in range(1, size):
            to = 2 * branch + bit
            # The last input comes first, so the path spells the row backwards.
            rules.append(
                f"`{branch}`: push `{to}` on 2; push `{to}` on 3; pop 1"
                if to < size
                else f"`{branch}`: push `{table[int(f'{to:b}'[:0:-1], 2)]}` on 4; pop 1"
            )
        stacks.append(("`h` `1`", rules))
    stacks.append(("`0`", ["`0`: halt", "`1`: halt"]))
    return "\n\n".join(
        f"Stack {i}\n-------\n\nInitial contents: {contents}\n\nRules:\n\n"
        + "\n".join(f"* {rule}" for rule in rules)
        for i, (contents, rules) in enumerate(stacks, 1)
    )


ROUTES = {
    "layered lookup": ("_layout", None),
    "signed weights": ("signed_sums", ()),
    "stored table": ("stored_table", None),
    "packed columns": ("_packed_columns", None),
    "split": ("split_tables", ()),
    "state walk": ("machine", None),
}
