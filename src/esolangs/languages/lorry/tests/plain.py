"""The simplest Lorry generator: a unary row index and a guard a row."""


def _test(k: int) -> str:
    return "-" * 2 * k + ">" * k + "-" + "<" * k


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    out = []
    for k in range(1, n + 1):
        w = 1 << n - k
        if (k, w) != (1, 1):
            out.append(_test(k) + "[" + "-" * (w + 2) + ">" + "+" * w + "<]")
    # An answer's change rides the trip past its row.
    guards = {"00": "-->-<[", "11": "-->-<[", "01": "----->->+<<[", "10": "--->->-<<["}
    before = "0"
    for bit in table[:-1]:
        out.append(guards[before + bit])
        before = bit
    out.append({"01": "----->>+<<", "10": "---->>-<<+"}.get(before + table[-1], ""))
    return "".join(out) + "]" * (len(table) - 1) + _test(2) + "[-->+]"


def _positive(projected: object) -> list[object]:
    from esolangs.generation.projection import signed_sums

    return [found for found in signed_sums(projected) if not found.low]


ROUTES = {
    "ignored inputs": ("essential_inputs", lambda _, n: list(range(n))),
    "unchanged rows": ("_changes", lambda values: list(range(1, len(values)))),
    "chunks": ("_chunked", ...),
    "second low input on the stock loop": ("_SECOND_RIDES", False),
    "answer as a threshold, in place": ("_THRESHOLD", False),
    "low index left in depot 1": ("_WHICH_HOME", False),
    "chunks on every input too": ("_EVERY_INPUT", False),
    "signed weights": ("signed_sums", _positive),
    # Last: both stand in for one function.
    "counted inputs": ("signed_sums", ()),
    "state walk": ("_walk", None),
}
