"""The simplest Whitespace generator: divide the table by two to the row number."""

NAMES = str.maketrans("stl", " \t\n")

READ = "sls tssl sls tltt sls ttt ssstl tsss tssl"
SHOW = "tsts ssstsl tstt tlst lll"


def plain(table: str) -> str:
    """Push the table, its first row the lowest bit, then a power that starts at 1.

    An input squares the power, is stored at it and read back, and multiplies it
    by one more than the input.  In the text, ``s``, ``t`` and ``l`` are a
    space, a tab and a line feed.
    """
    n = len(table).bit_length() - 1
    number = int(table[::-1], 2)
    literal = f"{number:b}".replace("0", "s").replace("1", "t") if number else ""
    text = f"sss{literal}l ssstl" + READ * n + SHOW
    return text.replace(" ", "").translate(NAMES)


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": ("readings", lambda _, n: [list(range(n))]),
    "subroutines": ("_repeated", []),
    "weighted sums": ("_summed", None),
    "walk": ("machine", None),
}
