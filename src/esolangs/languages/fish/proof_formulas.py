"""Program-derived terms for the steered constant-half fold."""


def fold_terms(_: int, program: str) -> dict[str, int]:
    """Return D=1 and the fold row's layout for a steered fold, else zeros.

    A fold's first command reads the lead input (``i68*-`` or ``i77*$-``);
    every other route starts with ``0``, ``v`` or ``i~``.  C is the ``;``
    column, K the essential live reads, P the powers' column.
    """
    row = program.split("\n", 1)[0]
    if not row.startswith(("i68*-", "i77*$-")):
        return {"D": 0, "C": 0, "K": 0, "P": 0}
    end = row.index(";")
    powers = "".join(chr(64 + (1 << bit)) for bit in range(6))
    return {
        "D": 1,
        "C": end,
        "K": row[:end].count("2*i+"),
        "P": row.index(powers, end),
    }


def execution_terms(n: int, program: str) -> dict[str, int]:
    """The fold flag and ``;`` column alone."""
    terms = fold_terms(n, program)
    return {"D": terms["D"], "C": terms["C"]}
