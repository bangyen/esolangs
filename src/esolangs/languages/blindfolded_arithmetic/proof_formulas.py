"""The length of a straight-line program."""


def execution_terms(_: int, program: str) -> dict[str, int]:
    """E: each assignment runs once."""
    return {"E": program.count("=")}
