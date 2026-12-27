"""The simplest 1 + i generator: a tree of function literals to the last input.

A leaf reads that input and leaves it, its complement or a constant.
"""

_LEAVES = {"00": "B$iic+", "01": "B", "10": "B::+<", "11": "B$ici*"}


def plain(table: str) -> str:
    return _node(table) + "p"


def _node(rows: str) -> str:
    if len(rows) == 2:
        return _LEAVES[rows]
    half = len(rows) // 2
    return f"[{_node(rows[:half])}][{_node(rows[half:])}]B?"


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": ("essential_inputs", lambda _, n: list(range(n))),
    "shared subtrees": ("_agree", False),
    "stacked fours": ("_stacked", None),
    "relative words": ("_RELATIVE", False),
    "signed sums": ("_summed", None),
    "state walk": ("_walked", None),
}
