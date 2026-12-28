"""The simplest ``_@/"`` generator: input i moves the data pointer ``2 << i``.

A read test turns the pointer down at a 0 and leaves it diagonal at a 1, and
the move ends on a row where a second test and seven turns join the headings.
The last input picks a half of the table, three columns apart; a lone input
starts two rows higher, so it moves five.
"""

from esolangs.generation.projection import reflected_table


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    moves = [f",|{'^' * (2 << i)}|" for i in range(n - 1)]
    last = 3 if moves else 5
    code = "~" + ("~" * 7).join([*moves, f",|{'^' * last}._"])
    half = 1 << (n - 1)
    # The first input moves least: it is the column's lowest bit.
    answers = reflected_table(table, n)
    cells = [" "] * (2 * half - 1 + last)
    cells[1] = "0"
    cells[:-last:2] = answers[:half]
    cells[last::2] = answers[half:]
    marks = "0 " * half
    return "\n".join([code, "".join(cells), marks.rstrip(), f" {marks[:-1]}"])


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": ("essential_inputs", lambda _table, n: list(range(n))),
    "four rows of answers": ("_climbed", ...),
    "four rows a letter": ("_lettered", ...),
    "four code rows": ("FOUR_CODE_ROWS", False),
    "two letter bands": ("TWO_BANDS", False),
    "state walk": ("machine", None),
}
