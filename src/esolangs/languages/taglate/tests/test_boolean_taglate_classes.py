"""Taglate's crossed counts: two classes of interchangeable inputs."""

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
def test_two_classes_side_by_side_cross_their_counts() -> None:
    """Two classes of six are 155 characters, against 919 halved."""
    table = _classed((0,) * 6 + (1,) * 6)
    assert len(esolangs.generate("Taglate", table).source) == 155
    for owners in (
        (0, 0, 0, 0, 1, 1, 1, 1),
        (1, 1, 1, 0, None, 0, 0, 0),
        (None, 0, 0, 0, 0, None, 1, 1, 1),
    ):
        table, n = _classed(owners), len(owners)
        artifact = esolangs.generate("Taglate", table)
        # The countdown over the leaves.
        assert "gyjf" in artifact.source
        for r in range(1 << n):
            bits = [r >> (n - 1 - i) & 1 for i in range(n)]
            assert artifact.evaluate(bits).answer == table[r], (owners, r)
