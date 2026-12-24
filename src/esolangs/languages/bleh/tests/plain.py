"""The simplest Bleh generator: a full decision tree under a lazy selector.

``s`` reads an input and gives the argument it picks, so only that half reads on.
"""


def plain(table: str) -> str:
    def tree(entries: str) -> str:
        half = len(entries) // 2
        return f"s({tree(entries[:half])},{tree(entries[half:])})" if half else entries

    return (
        "^:std::io=z;s:x,y=u(z::next(),x,y);"
        f'u:"0",x,_=x:"1",_,x=x;main:=z::debug {tree(table)};'
    )


ROUTES = {
    "packed lookup": ("packed", None),
    "counts": ("_counted", None),
    "split": ("split_tables", ()),
    "state walk": ("machine", None),
}
