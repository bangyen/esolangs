"""The simplest INTERCAL generator: an array of answers, indexed by the row.

``.1`` starts at 1, as arrays do, and each input is shifted in: mingled with it,
then selected by the odd bits and the lowest.
"""


def plain(table: str) -> str:
    size = len(table)
    statements = [".1 <- #1", f",1 <- #{2 * size - 1}"]
    statements += [".1 <- '.1$@@'~'#65535$#1'"] * (size.bit_length() - 1)
    statements += [f",1 SUB #{size + i} <- #{bit}" for i, bit in enumerate(table)]
    statements += ["READ OUT ,1 SUB .1", "GIVE UP"]
    # Between a fifth and a third must be polite.
    return "\n".join(
        ("DO " if i % 4 else "PLEASE ") + statement
        for i, statement in enumerate(statements)
    )


ROUTES = {
    "shared tree": ("_intercal_shared", None),
    "packed words": ("_words.shortest_words", None),
    "counts": ("_counted", None),
    "crossed counts": ("_crossed", None),
    "split": ("split_tables", ()),
    "state walk": ("walks", ()),
}
