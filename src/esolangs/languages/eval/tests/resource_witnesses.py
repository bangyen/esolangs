"""Named witnesses for the generated resource bounds."""

from random import Random

from esolangs.generation.helpers import permute_truth_table
from esolangs.languages.eval.generator import _PAIRS
from scripts.docs.evidence import dense
from tests.support.witness_tables import parity


def _parity_flipped(n: int) -> str:
    """Parity with row 2 flipped: not symmetric, so it keeps the literal table."""
    table = parity(n)
    return table[:2] + "10"[int(table[2])] + table[3:]


def _dear_pairs(n: int) -> str:
    """No entry repeats the one above, and half are dear in either coding.

    The sequence is otherwise random, so no diagram shares its subtables.
    Row 2^n - 1 answers 0: it runs every command of the last pick.
    """
    entries = 1 << (n - 1)
    rows = {value: pair for pair, value in _PAIRS.items()}
    for seed in range(1 << n):
        rng, above, excess = Random(seed), None, 0
        pairs = [""] * entries
        for i in range(entries):
            forced = abs(excess) == entries - i
            above = rng.choice(
                [
                    value
                    for value in rows
                    if value != above
                    and not (forced and (value in (0, 1)) == (excess > 0))
                ]
            )
            excess += 1 if above in (0, 1) else -1
            pairs[i ^ (i >> 1)] = rows[above]
        table = permute_truth_table("".join(pairs), tuple(reversed(range(n))))
        if table[-1] == "0":
            return table
    raise AssertionError("no seed answers 0 on the last row")


def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    return (dense(n), _parity_flipped(n), _dear_pairs(n)) if n >= 4 else ()
