"""Named witnesses for the generated resource bounds."""

from esolangs.languages.back.tests.formulas import witness
from tests.proofs._witness_builders import _back_worst


def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    tables = _back_worst(n)
    if n == 10:
        table = witness(n)
        # Repeat a six-level comb within the third quarter. The five-level
        # fold keeps both extents, while the six-level fold widens at the skip.
        quarter = len(table) // 4
        start = 2 * quarter
        half = table[start : start + quarter // 2]
        tables += (table[:start] + half * 2 + table[start + quarter :],)
    return tables
