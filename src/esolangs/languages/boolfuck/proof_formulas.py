"""Snapshot-bit bounds."""

#: The lookup's return and print: back over the block, then the answer byte.
_PRINT = ";[+];;;+;;+;;"


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """Distinguish the symmetric counter, the drain-only prefix and a lookup.

    A lookup returns over ``2^K + 1`` cells before printing: ``K`` is its
    walked input count.
    """
    source = "".join(program.split())
    symmetric = source.startswith("+>" * n + "<" * n + "[,,,,,,,,>]")
    lookup = source.endswith(_PRINT)
    back = len(source.removesuffix(_PRINT).rstrip("+")) - len(
        source.removesuffix(_PRINT).rstrip("+").rstrip("<")
    )
    return {
        "C": int(not symmetric and not lookup and source.startswith("," * (8 * n))),
        "S": int(symmetric),
        "Q": int(lookup),
        "K": (back - 1).bit_length() - 1 if lookup else 0,
    }


def lookup_terms(n: int, _program: str) -> dict[str, int]:
    """Return a full lookup's branched and walked input counts."""
    branched = max(0, (n - 3) // 2)
    return {"B": branched, "M": n - branched}
