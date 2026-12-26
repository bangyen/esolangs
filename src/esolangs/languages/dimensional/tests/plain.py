"""The simplest Dimensional generator: a decision tree that prints at its leaves.

``d>`` moves by the bit read along the dimension it names, and ``{`` runs the
child whose coordinate that left at 1.
"""


def plain(table: str) -> str:
    if len(table) == 1:
        return f":{table}."
    half = len(table) // 2
    return f"d>{{!{plain(table[:half])}}}{{1!1{plain(table[half:])}}}"


def _row(rows: str) -> str | None:
    return rows if len(rows) == 1 else None


ROUTES = {
    "constants": ("constant_output", _row),
    "ignored inputs": ("essential_inputs", lambda _, n: list(range(n))),
    "shared subtrees": ("_agree", False),
    "eight rows a byte": ("_packed", None),
    "chained bytes": ("_chained", None),
    "signed sums": ("_summed", None),
}
