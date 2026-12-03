"""Command and written-state bounds for the short read alias."""


def execution_terms(_: int, program: str) -> dict[str, int]:
    """Mark the flat constant and packed block routes."""
    return {
        "C": int("main:={" in program),
        "D": int(program.startswith("^:std::io=a;r:=")),
    }
