"""The simplest im a queue generator: the whole table as one word."""

from esolangs.languages.im_a_queue.generator import _word


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    weights = [1 << at for at in reversed(range(n))]
    return "1$" * n + _word(table, weights)


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": ("essential_inputs", lambda _table, n: list(range(n))),
    "rows of words": ("_high", lambda _inputs: 0),
    "positive weights": ("signed_sum", None),
    "state walk": ("machine", None),
}
