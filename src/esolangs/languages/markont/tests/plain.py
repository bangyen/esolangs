"""The simplest Markont template: a bid where the answer changes, every input read.

The sale at the row's digits takes the bids above it, and one block pops the
rest by twos, so O ends at their parity; the sale's copies left rest as asks,
which asks above every row's and a market buy a pass empty with the bids.  The
first block runs again after the loop: its head empties the book left at O's
answer, and A's bid halts on the market ask its first run left.
"""


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    starts = [at for at in range(1, len(table)) if table[at] != table[at - 1]]
    top = 2 * 10**n
    out = (
        f"when(O<2){{BUY 1 O LIMIT {top} SELL 1 O LIMIT 1 SELL 1 O LIMIT 0"
        " BUY 1 O MARKET BUY 1 A LIMIT 0 "
        if starts
        else "when(A<1){"
    )
    out += "BUY 1 O LIMIT 2 SELL 1 O LIMIT 0"
    out += "".join(f" BUY 1 O LIMIT {int(f'{at:0{n}b}0')}" for at in starts)
    out += (
        f" SELL {len(starts)} O LIMIT {'$' * n}1"
        if starts
        else " BUY 0 O LIMIT " + "$" * n
    )
    out += " BUY 1 O LIMIT 2" * (table[0] == "1")
    out += " BUY 1 O LIMIT 1 BUY 1 O LIMIT 0"
    out += (
        f" SELL {2 + (table[0] == '1')} O LIMIT {top} SELL 2 A MARKET}}"
        if starts
        else " BUY 1 A LIMIT 1 SELL 1 A LIMIT 0}"
    )
    return out + f"when(O>1){{{'BUY 2 O MARKET ' * bool(starts)}SELL 2 O LIMIT 0}}"


ROUTES = {
    "ignored inputs": ("readings", lambda _, n: [list(range(n))]),
}
