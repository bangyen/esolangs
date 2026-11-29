"""Witnesses for pd.NA's exact execution bound."""


def resource_tables(n: int) -> tuple[str, ...]:
    """AND: the all-ones row takes every tree test and every division."""
    return ("0" * ((1 << n) - 1) + "1",) if n >= 2 else ()
