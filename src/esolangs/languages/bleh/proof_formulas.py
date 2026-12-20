"""Command and written-state bounds over the literal's width."""

from esolangs.languages.bleh.packed import block_bits


def literal_terms(n: int, _: str) -> dict[str, int]:
    """Return the answers one literal spans."""
    return {"K": 1 << block_bits(n)}
