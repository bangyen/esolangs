"""The popcount profile tests read a symmetric table by."""

from esolangs.generation.lookup import constant_output, symmetric_outputs


def counted_outputs(table: str, n: int) -> str | None:
    """Return the popcount profile of a nonconstant symmetric table, or None."""
    if constant_output(table) is not None:
        return None
    return symmetric_outputs(table, n)
