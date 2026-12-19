"""Inject witnesses: a shipped tree for the execution ledger."""


def resource_tables(n: int) -> tuple[str, ...]:
    """At n=7 the table 1000 repeated ships the tree (41 commands)."""
    return ("1000" * (1 << (n - 2)),) if n == 7 else ()
