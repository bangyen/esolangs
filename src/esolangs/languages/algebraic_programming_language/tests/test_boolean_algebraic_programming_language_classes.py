"""APL's counted route over classes of interchangeable inputs."""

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
    """Two classes of six are 72 characters, against 619 uncounted."""
    table = _classed((0,) * 6 + (1,) * 6)
    assert len(esolangs.generate("Algebraic Programming Language", table).source) == 72
    for owners in ((0, 0, 0, 1, 1, 1), (1, 0, 0, 1, None, 0, 1), (None, 0, 1, 1, 0)):
        table, n = _classed(owners), len(owners)
        artifact = esolangs.generate("Algebraic Programming Language", table)
        for r in range(1 << n):
            bits = [r >> (n - 1 - i) & 1 for i in range(n)]
            assert artifact.evaluate(bits).answer == table[r], (owners, r)
