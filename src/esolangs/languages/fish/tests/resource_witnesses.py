"""Named witnesses for the generated resource bounds."""

from tests.proofs._witnesses import _low_one


def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    half = 1 << (n - 1) if n else 0
    # A constant half steers from n=9 over an all-essential live half.
    fold = "".join(str(i.bit_count() & 1) for i in range(half)) + "1" * half
    # A constant quarter steers from n=10 when neither half is constant.
    quarter = half // 2
    live = "".join(str(i.bit_count() & 1) for i in range(3 * quarter))
    return (_low_one(n), fold, *(("1" * quarter + live,) if n >= 2 else ()))
