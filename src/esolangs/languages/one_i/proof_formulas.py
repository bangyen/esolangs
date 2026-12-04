"""Straight-line programs run each command once."""


def execution_terms(_: int, program: str) -> dict[str, int]:
    """Flag a program with no ``?``: nothing is invoked, so it takes L steps.

    The counted route is straight-line; so are constants and short tails.
    """
    return {"F": int("?" not in program)}
