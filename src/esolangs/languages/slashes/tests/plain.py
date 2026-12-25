"""The least /// program, and the optimizations over it."""

from esolangs.generation.projection import WeightedLookup


def plain(table: str) -> str:
    """Rewrite each row that answers 1, its bits as a and b, from 0 to 1."""
    n = len(table).bit_length() - 1
    rules = ""
    for row, bit in enumerate(table):
        if bit == "1":
            letters = "".join("ab"[row >> k & 1] for k in reversed(range(n)))
            rules += f"/{letters}0/1/"
    return rules + "/a///b//" + "$" * n + "0"


def _every_input(table: str, n: int) -> WeightedLookup:
    return WeightedLookup(tuple(1 << (n - 1 - i) for i in range(n)), table)


def _literal(bits: str) -> tuple[str, str]:
    return "", "".join(("qA", "qB")[int(bit)] for bit in bits)


def _repeated(count: int) -> tuple[str, str]:
    from esolangs.languages.slashes.generator import _SWEEP

    return "", _SWEEP * count


ROUTES: dict[str, tuple[str, object]] = {
    "constants": ("constant_output", None),
    "ignored inputs": ("input_weights", _every_input),
    "unary row": ("_rows", None),
    "needed sweeps": ("_sweeps", lambda bits: len(bits) - 1),
    "sweep macro": ("_macro", _repeated),
    "nested runs": ("_run", lambda count: ("", "S" * count)),
    "shared subtrees": ("_shared", _literal),
    "six-entry names": ("_sixes", _literal),
    "signed weights": ("signed_lookups", []),
}
