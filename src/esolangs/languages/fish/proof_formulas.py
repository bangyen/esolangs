"""Program-derived terms for the steered constant-half and -quarter folds."""


def fold_terms(_: int, program: str) -> dict[str, int]:
    """Return D=1 and the fold row's layout for a steered fold, else zeros.

    A fold's first command reads a lead input (``i68*-`` or ``i77*$-``);
    every other route starts with ``0``, ``v`` or ``i~``.  C is the ``;``
    column, P the powers' column, S the steer's stack peak.
    """
    row = program.split("\n", 1)[0]
    if not row.startswith(("i68*-", "i77*$-")):
        return {"D": 0, "C": 0, "S": 0, "P": 0}
    end = row.index(";")
    powers = "".join(chr(64 + (1 << bit)) for bit in range(6))
    start = row.index(":@") + 2
    entries = _literal(row[start : row.index("68*-$-*+", start)])
    # ``:@N68*`` holds two copies of the live index a - 48, a < N, then N,
    # 6 and 8 over the flag: -48 needs seven bits, N - 49 its own width.
    widest = max(7, max(0, entries - 49).bit_length())
    return {
        "D": 1,
        "C": end,
        "S": 2 * widest + 1 + entries.bit_length() + 3 + 4,
        "P": row.index(powers, end),
    }


def _literal(code: str) -> int:
    """Evaluate a ``_number`` literal: hex digits, ``*`` and ``+``."""
    stack: list[int] = []
    for command in code:
        if command == "*":
            stack.append(stack.pop() * stack.pop())
        elif command == "+":
            stack.append(stack.pop() + stack.pop())
        else:
            stack.append(int(command, 16))
    (value,) = stack
    return value


def execution_terms(n: int, program: str) -> dict[str, int]:
    """The fold flag and ``;`` column alone."""
    terms = fold_terms(n, program)
    return {"D": terms["D"], "C": terms["C"]}
