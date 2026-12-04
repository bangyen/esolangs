"""Named witnesses for Bleh's source and machine bounds."""

from esolangs.languages.bleh.tests.formulas import workspace_witness


def resource_tables(n: int) -> tuple[str, ...]:
    """Reach the largest diagram or select the fixed-length packed route."""
    if n <= 4:
        small = ("10", "1001", "11100100", "1110100110000110")
        return small[n - 1], workspace_witness(n)
    return (workspace_witness(n),)
