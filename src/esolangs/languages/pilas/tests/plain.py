"""The simplest Pilas generator found: a decision tree with two rows a leaf."""


def plain(table: str) -> str:
    """Return the full tree; a leaf reads the last input and prints an answer."""
    zero = "6:+:+:+"
    leaves = {
        "00": f",:-{zero}.+",
        "01": ",.",
        "10": f"{zero}:+1+,-.",
        "11": f",:-{zero}1+.+",
    }

    def tree(rows: str) -> str:
        if len(rows) == 2:
            return leaves[rows]
        half = len(rows) // 2
        arms = tree(rows[:half]), tree(rows[half:])
        return f",{zero}-:{{{arms[0]}2+1}}1-:{{{arms[1]}1+1}}1-+"

    # Nothing is left to fold the last 0 into.
    return tree(table).removesuffix("+") + "\n0{0}"


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": ("_ignores", False),
    "row pairs": ("stored_lookup", ...),
    "count loop": ("lookup._counted", (0,)),
    "state walk": ("looped_walk", ...),
    "horner count": ("horner_lookup", None),
}
