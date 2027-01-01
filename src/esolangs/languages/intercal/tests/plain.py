"""The simplest INTERCAL generator: a literal for every sixteen answers.

Five inputs at a time, from the last back, build a mask with one bit set, two
inputs a select.  The first takes one bit of two mingled literals, and each next
one of 32 such bits.  A constant subtree is its answer, and two literals mingled
are one literal.
"""

import re

_SWAP = str.maketrans("'\"", "\"'")


def masked(size: int) -> str:
    """Return the mask of ``size`` inputs as a statement's select, ungrouped."""
    if size == 1:
        return "'#1$#0'~'?#1$#@'"
    mask, level = "#8~'?#3$\"#@$#@\"'", 2
    while level + 1 < size:
        mask = f"""'"'{mask.translate(_SWAP)}'$#0"$#0'~'?#255$"#@$#@"'"""
        level += 2
    if level < size:
        change = f"?#{2**2**level - 1}$#@" if level < 4 else 'V#65534$"#1$#@"'
        mask = f"""'"{mask}"$#0'~'{change}'"""
    return mask


def remarked(expression: str) -> str:
    """Return ``expression`` with each group in the other mark than its parent's.

    The outermost groups are rabbit-ears, as the generator's READ OUT has them.

    A mark opens a group after an operator, at the start, or just inside
    another group (past its unary operator); elsewhere it closes one.
    """
    out, stack, opens = [], [], True
    for char in expression:
        if char in "'\"":
            if opens:
                stack.append("'" if stack and stack[-1] == '"' else '"')
                out.append(stack[-1])
                continue
            out.append(stack.pop())
            continue
        out.append(char)
        if not (opens and char in "?&V"):
            opens = char in "$~"
    return "".join(out)


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    sizes = [min(5, n - at) for at in range(0, n, 5)]
    statements = [
        f":{number}<-{masked(sizes[number - 1])}" for number in range(len(sizes), 0, -1)
    ]

    # A part: its text, quote depth, value if a literal, and its rows' one answer.
    type Part = tuple[str, int, int | None, int | None]

    def mingled(parts: list[Part]) -> Part:
        """Mingle parts, the first the highest; quotes alternate by depth.

        Two literals whose mingle fits 16 bits are that literal.
        """
        if len(parts) == 1:
            (text, depth, value, same), quote = parts[0], "'\""[parts[0][1] % 2]
            return (f"{quote}{text}{quote}" if depth else text), depth, value, same
        odd, even = mingled(parts[::2]), mingled(parts[1::2])
        same = odd[3] if odd[3] == even[3] else None
        if odd[2] is not None and even[2] is not None:
            value = sum(
                (odd[2] >> at & 1) << (2 * at + 1) | (even[2] >> at & 1) << (2 * at)
                for at in range(16)
            )
            if value < 1 << 16:
                return f"#{value}", 0, value, same
        depth = max(odd[1], even[1])
        quote = "\"'"[depth % 2]
        return f"{quote}{odd[0]}${even[0]}{quote}", depth + 1, None, same

    def pick(rows: str, number: int) -> Part:
        size = sizes[number - 1]
        # The fifth input's 1 is the mask's higher place, the others' 0.
        order = [at ^ (size == 5) for at in range(1 << size)]
        if number == 1:
            bits = "".join(rows[at] for at in order)
            words = [bits[::2], bits[1::2]] if size == 5 else [bits]
            parts: list[Part] = [
                (
                    f"#{int(word, 2)}",
                    0,
                    int(word, 2),
                    int(word[0]) if len(set(word)) == 1 else None,
                )
                for word in words
            ]
        else:
            span = len(rows) >> size
            parts = [
                pick(rows[at * span : (at + 1) * span], number - 1) for at in order
            ]
        # Rows that all answer the same are that answer.
        if len({part[3] for part in parts}) == 1 and parts[0][3] is not None:
            return f"#{parts[0][3]}", 0, parts[0][3], parts[0][3]
        text, depth, _, _ = mingled(parts)
        return f"{text}~:{number}", depth + 1, None, None

    # #0$"'a'$#1" is 1 or 5: I or V, one width; the page groups every operator.
    text, depth, _, _ = pick(table, len(sizes))
    quote = "'" if depth else ""
    shown = remarked(f'#0$"{quote}{text}{quote}$#1"')
    statements += [f"READ OUT {shown}", "GIVE UP"]
    # WRITE IN reads input k, ZERO or ONE, into .k, the k-th slot.
    slots = iter(range(1, n + 1))
    statements = [f"WRITE IN {'+'.join(f'.{k}' for k in range(1, n + 1))}"] + [
        re.sub("#@", lambda _: f".{next(slots)}", statement) for statement in statements
    ]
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
    "shared subtrees": ("_SHARED", False),
    "inline mask": ("_INLINE", False),
}
