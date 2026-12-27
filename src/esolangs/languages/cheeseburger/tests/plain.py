"""The simplest cheeseburger generator: a cell a row, indexed by binary weights."""

from esolangs.languages.cheeseburger.generator import _lookup


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    weights = tuple(1 << i for i in reversed(range(n)))
    return _lookup(table, n, [*range(n)], weights, 0, 0)


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": ("essential_inputs", lambda _table, n: list(range(n))),
    "windows of four answers": ("_BITS", 0),
    "windows of eight answers": ("_WIDE", 0),
    "blocks in use overlapped": ("_OVERLAP", False),
    "windows of 16 and 32 answers": ("_OVERLAPPED", ()),
    "chunks": ("_named", lambda _inputs: 0),
    "shared subtrees": ("_repeated", lambda _chunks: set()),
    "signed weights": ("signed_sum", None),
}
