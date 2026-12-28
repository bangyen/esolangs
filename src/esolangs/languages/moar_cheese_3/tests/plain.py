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


def _no_pairs(
    tokens: list[str], _names: list[str]
) -> tuple[dict[str, tuple[str, str]], list[str]]:
    return {}, list(tokens)


def _every_set(
    _found: object, sets: list[dict[str, int]], _init: object
) -> list[dict[str, int]]:
    return sets


ROUTES = {
    "constants": ("_constant", None),
    "ignored inputs": ("essential_inputs", _every_input),
    "queued lookup": ("_lookup", None),
    "named runs": ("_RUNS", (1,)),
    "state walk": ("_walk", None),
    "stopped passes": ("_stop", None),
    "re-pair": ("_repair", _no_pairs),
    "self-loops unset": ("_unset_loops", _every_set),
    "inherited sets": ("_drop_inherited", _every_set),
    "inlined states": ("_inlined", set()),
    "answer in the queue": ("_REGISTERS", (None,)),
}
