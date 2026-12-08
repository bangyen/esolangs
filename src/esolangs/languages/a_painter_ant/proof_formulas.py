"""Command and workspace bounds from significant source."""


def source_terms(_: int, program: str) -> dict[str, int]:
    """Count significant source characters."""
    return {"S": len("".join(program.split()))}


def workspace_terms(_: int, program: str) -> dict[str, int]:
    """Price the first pass's painted cells and two passes of control."""
    length = source_terms(0, program)["S"]
    width = (2 * length).bit_length()
    paints = program.count("P") + program.count("p")
    return {"W": paints * (width + 5) + 4 * width + 20}
