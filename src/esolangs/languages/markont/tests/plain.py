"""The simplest Markont template: the inputs are a price's digits, a block a row.

The blocks stand from the last row to the first, so the first active one is the
row's; it trades O at 1 or not, and halts.
"""


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    out = "when(B<1){BUY 1 B LIMIT 1" + "$" * n + " SELL 1 B LIMIT 0}"
    for row in reversed(range(len(table))):
        body = "BUY 1 O MARKET SELL 1 O MARKET"
        if table[row] == "1":
            body = "SELL 1 O LIMIT 1 BUY 2 O MARKET"
        elif not row:
            # O starts at 0.
            break
        out += f"when(B>{int(f'1{row:0{n}b}') - 1}){{{body}}}"
    return out


def _each(table: str, size: int) -> list[tuple[int, str]]:
    return [
        (at, table[at * size : (at + 1) * size]) for at in range(len(table) // size)
    ]


ROUTES = {
    "ignored inputs": ("readings", lambda _, n: [list(range(n))]),
    "shared subtrees": ("_runs", _each),
    "packed rows": ("_packed", ...),
    "every input a slot, halting by itself": ("_halted", ...),
    "sixteen rows from eight digits": (
        "_row_inputs",
        lambda digits: {min(digits, (digits + 7).bit_length() - 1)},
    ),
    "eight counts a run": ("_SLOT_INPUTS", 0),
    "signed weights": ("signed_lookups", ()),
    "state walk": ("walk", None),
}
