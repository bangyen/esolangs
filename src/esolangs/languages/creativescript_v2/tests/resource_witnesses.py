"""Full-support table attaining the literal and divisor widths."""

from decimal import Decimal

from tests.support.witness_tables import unfoldable_or


def resource_tables(n: int) -> tuple[str, ...]:
    """Only the zero row is false; the last row selects the largest divisor.

    From n=7 OR's one run folds, so a zero a block keeps the literal whole.
    From n=9 a longest shipped fold is added.
    """
    tables = ("0" + "1" * ((1 << n) - 1), unfoldable_or(n))
    if n == 9:
        # A two-block top stretch just above 10**140 over six one blocks:
        # its digits cancel against the literal's, leaving 14 fold lines.
        top = -(-(10**140) // 2**384)
        return (*tables, f"{top * 2**384 + 2**384 - 1:0512b}"[::-1])
    if n >= 10:
        return (*tables, _longest_fold(n))
    return tables


def _longest_fold(n: int) -> str:
    """A top one-run over 64-row stretch and zero-run blocks worth R lines.

    X = D - 3 = 192q + r: q stretch/zero pairs, one more zero run (86 <= r)
    or stretch (106 <= r), then one zero-run doubling per 11 characters left.
    The lowest stretch holds 2 and the rest 1, so every input is essential;
    row 0 lies below T/2 rows of body, so no background mask applies.
    """
    total = 1 << n
    q, r = divmod(Decimal(2**total - 1).adjusted() - 2, 192)
    if r < 86:
        seq, spare = ["Z", "S"] * q, r
    elif r < 106:
        seq, spare = ["Z", "S"] * q + ["Z"], r - 86
    else:
        seq, spare = ["S"] + ["Z", "S"] * q, r - 106
    zeros = [i for i, kind in enumerate(seq) if kind == "Z"]
    width = [1] * len(seq)
    for j in range(spare // 11):
        width[zeros[j % len(zeros)]] *= 2
    lowest = max(i for i, kind in enumerate(seq) if kind == "S")
    blocks = [
        "0" * 64 * w if kind == "Z" else ("01" if i == lowest else "1").ljust(64, "0")
        for i, (kind, w) in enumerate(zip(seq, width, strict=True))
    ]
    body = "".join(reversed(blocks))
    return body + "1" * (total - len(body))
