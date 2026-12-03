"""Workspace terms for the lazy selector graph."""


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """Bound crossed pairs and the width of the last allocated node address."""
    pairs = (n - 1) // 2
    nodes = 5553 + 70 * n + 253 * pairs
    return {"K": pairs, "B": (len(program) + nodes - 1).bit_length()}
