"""The simplest INTERCAL generator: a literal for every sixteen answers.

The last four inputs build a mask in ``.1`` with the bit of the answer set.
Each input before them makes a checkerboard, all ones but bit zero for a 1, that
leaves one of two mingled words.
"""


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    low = min(n, 4)
    high = n - low
    statements = [
        f""":{j} <- '"#65535$#0"~"V#65534$'#1$@@'"'""" for j in range(high, 0, -1)
    ]
    mask = "#1"
    for level in range(low):
        mask = f"""'"{mask}$#0"~"?#{2**2**level - 1}$@@"'"""
    statements.append(f".1 <- {mask}")

    def pick(rows: str, level: int) -> str:
        if not level:
            return f"#{int(rows, 2)}"
        half = len(rows) // 2
        zero, one = pick(rows[:half], level - 1), pick(rows[half:], level - 1)
        return f"""'"{one}${zero}"~:{level}'"""

    statements += [f'READ OUT "{pick(table, high)}~.1"', "GIVE UP"]
    # A fifth must be polite.
    polite = -(-len(statements) // 5)
    return "\n".join(
        ("PLEASE " if i < polite else "DO ") + statement
        for i, statement in enumerate(statements)
    )


ROUTES: dict[str, tuple[str, object]] = {
    "constants": ("constant_output", None),
    "ignored inputs": ("essential_inputs", lambda _table, n: list(range(n))),
    "counts": ("_counted", None),
    "state walk": ("machine", None),
}
