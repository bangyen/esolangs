"""The simplest INTERCAL generator: a literal for every sixteen answers.

Five inputs at a time, from the last back, build a mask with one bit set.  The
first takes one bit of two mingled literals, and each next one of 32 such bits.
"""


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    sizes = [min(5, n - at) for at in range(0, n, 5)]
    statements = []
    for number in range(len(sizes), 0, -1):
        mask = "#1"
        for level in range(sizes[number - 1]):
            change = f"?#{2**2**level - 1}$@@" if level < 4 else "V#65534$'#1$@@'"
            mask = f"""'"{mask}$#0"~"{change}"'"""
        statements.append(f":{number}<-{mask}")

    def mingled(parts: list[tuple[str, int]]) -> tuple[str, int]:
        """Mingle expressions, the first the highest; quotes alternate by depth."""
        if len(parts) == 1:
            (text, depth), quote = parts[0], "'\""[parts[0][1] % 2]
            return (f"{quote}{text}{quote}" if depth else text), depth
        (odd, depth), (even, _) = mingled(parts[::2]), mingled(parts[1::2])
        quote = "\"'"[depth % 2]
        return f"{quote}{odd}${even}{quote}", depth + 1

    def pick(rows: str, number: int) -> tuple[str, int]:
        size = sizes[number - 1]
        # The fifth input's 1 is the mask's higher place, the others' 0.
        order = [at ^ (size == 5) for at in range(1 << size)]
        if number == 1:
            bits = "".join(rows[at] for at in order)
            words = [bits[::2], bits[1::2]] if size == 5 else [bits]
            text, depth = mingled([(f"#{int(word, 2)}", 0) for word in words])
        else:
            span = len(rows) >> size
            text, depth = mingled(
                [pick(rows[at * span : (at + 1) * span], number - 1) for at in order]
            )
        return f"{text}~:{number}", depth + 1

    statements += [f"READ OUT {pick(table, len(sizes))[0]}", "GIVE UP"]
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
