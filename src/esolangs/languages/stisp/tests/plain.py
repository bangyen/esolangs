"""The simplest Stisp generator: an equation a row that answers 1, a default 0."""


def plain(table: str) -> str:
    n = len(table).bit_length() - 1

    def head(atoms: list[str]) -> str:
        return atoms[0] if n == 1 else f"({' '.join(atoms)})"

    rows = [
        f"{head(list(f'{row:0{n}b}'))}->s[]=1;"
        for row, answer in enumerate(table)
        if answer == "1"
    ]
    return f"{''.join(rows)}x->s[]=0;{head(['$'] * n)}->s[]"


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": ("essential_inputs", lambda _table, n: list(range(n))),
    "shared indexer": ("_indexed", ...),
    "state walk": ("machine", None),
    "walk catch-alls": ("WALK_CATCH_ALLS", False),
    "five-row atoms": ("FIVE_ROW_ATOMS", False),
    "two-row atoms": ("TWO_ROW_ATOMS", False),
}
