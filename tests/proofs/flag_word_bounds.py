"""Octet charges in the shared flag-tree competitors of the word lookups."""

from itertools import product

from esolangs.generation.shared_flag import FlagDialect, _FlagTree
from tests.support.witness_tables import balanced_octets


def check_octet_tours(dialect: FlagDialect, minimum: int, longest: int) -> None:
    """Count the surviving octet tours for every possible nibble and pair deferral."""
    totals = []
    maximum = 0
    for nibble, pair in product((None, *range(1, 15)), (None, 1, 2)):
        total = 0
        for value in balanced_octets():
            table = f"{value:08b}"
            blocks = []
            for depth, pattern in ((1, nibble), (2, pair)):
                span = 8 >> depth
                for row in range(0, 8, span):
                    if int(table[row : row + span], 2) == pattern:
                        blocks.append((depth, row))
                        break
            tree = _FlagTree(
                table,
                3,
                (0, 1, 2),
                6,
                tuple(blocks),
                tuple(d for d, _ in blocks),
                dialect,
                binary_leaves=False,
                fold_zero=True,
                pos=1,
                analysis=None,
            )
            tree.node(0, 0)
            assert tree.pos == 1
            maximum = max(maximum, tree.count)
            total += tree.count
        totals.append(total)
    assert min(totals) == minimum
    assert maximum == longest
