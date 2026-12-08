"""Command and workspace bounds from significant source."""


def source_terms(_: int, program: str) -> dict[str, int]:
    """Count significant source characters."""
    return {"S": len("".join(program.split()))}
