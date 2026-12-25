"""The simplest Monotonic Boolfuck generator: a full decision tree."""

from esolangs.languages.monotonic_boolfuck.generator import _LEAF, _READ


def plain(table: str) -> str:
    def node(span: str) -> str:
        if len(span) == 1:
            return _LEAF[span]
        middle = len(span) // 2
        return f"{_READ}[>>{node(span[middle:])}>]>[>{node(span[:middle])}>]"

    return ("1>" + node(table)).replace("><", "")


ROUTES = {
    "constants": ("constant_span_test", lambda _table: lambda *_span: False),
    "ignored inputs": (
        "_test",
        lambda zero, one: f"{_READ}[>>{one}>]>[>{zero}>]",
    ),
    "signed weights": ("signed_sum", None),
    "words of rows": ("_words", ...),
    "state walk": ("walk", None),
}
