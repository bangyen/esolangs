"""Back's weighted count over classes of interchangeable inputs."""

import pytest

import esolangs
from esolangs.generation.grid import grid_area


def _classed(owners: tuple[int | None, ...]) -> str:
    """Return a table of the ones in each class; ``None`` is an ignored input."""
    n = len(owners)
    ones = [
        [sum(r >> (n - 1 - i) & 1 for i in range(n) if owners[i] == c) for c in (0, 1)]
        for r in range(1 << n)
    ]
    return "".join(str(int((3 * a + b * b) % 5 < 2)) for a, b in ones)


@pytest.mark.medium
def test_two_classes_of_inputs_are_counted() -> None:
    """Two classes of six are 920 cells, against 2,993 uncounted."""
    table = _classed((0,) * 6 + (1,) * 6)
    assert grid_area(esolangs.generate("Back", table).source) == 920
    for owners in ((0, 0, 0, 1, 1, 1), (1, 0, 0, 1, None, 0, 1), (None, 0, 1, 1, 0)):
        table, n = _classed(owners), len(owners)
        for options in ({}, {"balance": True}):
            artifact = esolangs.generate("Back", table, **options)
            for r in range(1 << n):
                bits = [r >> (n - 1 - i) & 1 for i in range(n)]
                assert artifact.evaluate(bits).answer == table[r], (owners, r)
