"""The simplest Bruijndejx generator: a full decision tree of ``?`` reads."""

from esolangs.languages.bruijndejx.generator import _BRANCH, _LEAF


def plain(table: str) -> str:
    def node(span: str) -> str:
        if len(span) == 1:
            return _LEAF[int(span)]
        middle = len(span) // 2
        return f"{node(span[middle:])}{node(span[:middle])}Q:"

    return _BRANCH + node(table)


ROUTES = {
    "ignored inputs": ("_read", "{1}{0}Q:".format),
    "shared subtrees": ("_repeated", lambda _parents: []),
    "state walk": ("machine", None),
}
