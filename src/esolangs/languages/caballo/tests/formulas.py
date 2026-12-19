"""Caballo's source-size cap where the tree and the lookup race."""

#: The most the shorter of the two takes, from scripts/caballo/race.c.
_RACE = {5: 222, 6: 401, 7: 746, 8: 1417, 9: 2751, 10: 5398}


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """R: the race's cap, 0 at the inputs it was not run for."""
    return {"R": _RACE.get(n, 0)}
