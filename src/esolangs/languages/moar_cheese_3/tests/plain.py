"""The simplest moar cheese :3 generator: a full tree of nested definitions."""


def plain(table: str) -> str:
    def tree(entries: str) -> str:
        half = len(entries) // 2
        if not half:
            return f"({entries})"
        return f"n({tree(entries[:half])}) y({tree(entries[half:])})"

    return tree(table) + " $" * (len(table).bit_length() - 1)


def _every_input(_table: str, n: int) -> list[int]:
    return list(range(n))


ROUTES = {
    "constants": ("_constant", None),
    "ignored inputs": ("essential_inputs", _every_input),
    "queued lookup": ("_lookup", None),
    "named runs": ("_RUNS", (1,)),
    "state walk": ("_walk", None),
}
