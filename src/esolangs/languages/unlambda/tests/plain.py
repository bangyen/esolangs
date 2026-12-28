"""The simplest Unlambda generator: each read drops its place in the row's outputs."""

_TWICE = "``s``s`kski"


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    reads = [
        "``" + f"``s`k{_TWICE}" * (k - 1) + _TWICE + "``@i```c`?1`sc`skk"
        for k in range(n - 1, 0, -1)
    ]
    outputs = "".join("." + bit for bit in table)
    return "`" * len(table) + "".join(reads) + "```@i```c`?1`sc`skk``si`kv" + outputs


def _every_input(_table: str, n: int) -> list[int]:
    return list(range(n))


ROUTES = {
    "ignored inputs": ("essential_inputs", _every_input),
    "weighted sums": ("signed_lookups", []),
    "quad list": ("_quad_list", ...),
    "looped index": ("_looped_index", None),
    "state walk": ("machine", None),
}
