"""Executed command and snapshot-bit bounds."""


def execution_terms(n: int, program: str) -> dict[str, int]:
    """The EXIT rule fires on the tick after its time threshold."""
    ticks = 2 * n if program.startswith("T=") else int(program.rsplit(">=", 1)[1]) + 1
    return {"E": ticks}
