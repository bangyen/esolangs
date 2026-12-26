"""The simplest Inject generator: one loop that halves the table by each input.

An input is written into the command that drops the first character on a one;
every other character then stays, so row r stands at its bits' reversal.
"""

_CODE = r"""L;
readto c
inject c=(.+)/inject t=^.{\1}/
c;
c;
inject t=(.).?/\1
skipif c
L;
send t
t;
TABLE
t;"""


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    rows = (table[int(f"{at:0{n}b}"[::-1], 2)] for at in range(len(table)))
    return _CODE.replace("TABLE", "".join(rows))


ROUTES = {
    # A constant ignores every input.
    "ignored inputs": ("readings", lambda _, n: [list(range(n))]),
    "packed rows": ("_SIZES", ()),
    "state walk": ("machine", None),
}
