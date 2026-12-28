"""The least /// program, and the optimizations over it."""


def plain(table: str) -> str:
    """Rewrite each row that answers 1, its bits as a and b, from 0 to 1."""
    n = len(table).bit_length() - 1
    rules = ""
    for row, bit in enumerate(table):
        if bit == "1":
            letters = "".join("ab"[row >> k & 1] for k in reversed(range(n)))
            rules += f"/{letters}0/1/"
    return rules + "/a///b//" + "$" * n + "0"


def _literal(bits: str) -> tuple[str, str]:
    from esolangs.languages.slashes.generator import _entries

    return "", "".join(_entries()[int(bit)] for bit in bits)


def _repeated(count: int, sweep: str) -> tuple[str, str]:
    return "", sweep * count


ROUTES: dict[str, tuple[str, object]] = {
    "constants": ("constant_output", None),
    "ignored inputs": ("readings", lambda _, n: [list(range(n))]),
    "unary row": ("_rows", None),
    "needed sweeps": ("_sweeps", lambda bits: len(bits) - 1),
    "sweep macro": ("_macro", _repeated),
    "nested runs": ("_run", lambda count: ("", "S" * count)),
    "shared subtrees": ("_shared", _literal),
    "six-entry names": ("_sixes", _literal),
    "signed weights": ("signed_lookups", []),
    "one-character entries": ("_SHORT_ENTRIES", False),
}
