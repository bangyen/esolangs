"""The simplest CreativeScript v2 generator: the table shifted by the row."""


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    lines = [f"set! N {int(table[::-1], 2)}", "set! one 1", "set! two 2"]
    lines += ["in! p", "add! p one p"]
    lines += ["in! t", "add! t one t", "mul! p p p", "mul! p t p"] * (n - 1)
    return "\n".join([*lines, "div! N p N", "mod! N two N", "out! N"])


ROUTES = {
    "ignored inputs": ("essential_inputs", lambda _, n: list(range(n))),
    "counted sums": ("counted_lookups", ()),
}
