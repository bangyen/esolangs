"""Circlefuck's weighted count over classes of interchangeable inputs."""

import pytest

import esolangs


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
    """Two classes of six are 113 characters, 139 before one weighted sum."""
    table = _classed((0,) * 6 + (1,) * 6)
    assert len(esolangs.generate("Circlefuck", table).source) == 113
    for owners in ((0, 0, 0, 1, 1, 1), (1, 0, 0, 1, None, 0, 1), (None, 0, 1, 1, 0)):
        table, n = _classed(owners), len(owners)
        artifact = esolangs.generate("Circlefuck", table)
        for r in range(1 << n):
            bits = [r >> (n - 1 - i) & 1 for i in range(n)]
            assert artifact.evaluate(bits).answer == table[r], (owners, r)
