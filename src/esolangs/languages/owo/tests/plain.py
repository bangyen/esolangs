"""The simplest OwO generator: four rows a chunk, every input read."""

from esolangs.languages.owo.generator import _READ, _chunked


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    return _chunked(table, [_READ] * n) + ">.!"


ROUTES = {
    "ignored inputs": ("essential_inputs", lambda _table, n: list(range(n))),
    "raised index": ("_rows", None),
    "signed weights": ("signed_sum", None),
    "state walk": ("machine", None),
}
