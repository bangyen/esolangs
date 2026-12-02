"""Worst-case packed source and written-workspace witnesses."""

from esolangs.languages.stisp._packed import PackedLookup


def workspace_witness(n: int) -> str:
    """Named cofactor combinations exposing exactly 2n ASCII head bytes."""
    if not 1 <= n <= 7:
        raise ValueError("workspace attainers are proved at n=1..7")
    if n <= 2:
        return "".join(str(row.bit_count() & 1) for row in range(1 << n))
    majority = "".join(str(int(row.bit_count() >= 2)) for row in range(8))
    parity = "".join(str(row.bit_count() & 1) for row in range(8))
    if n == 3:
        return majority
    if n == 4:
        return parity * 2
    if n == 5:
        return (majority + "0" * 7 + "1") * 2
    if n == 6:
        return (majority + majority.translate(str.maketrans("01", "10"))) * 4
    return (majority + parity) * 8


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Finite maxima through five, then the length of the fixed lookup."""
    small = (24, 45, 81, 142, 223, 262, 442, 588, 1060)
    return {"F": small[n - 1] if n <= len(small) else PackedLookup.tail(n).size()}
