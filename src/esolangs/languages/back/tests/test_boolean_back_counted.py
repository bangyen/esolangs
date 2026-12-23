"""Back's counted route: sizes, every row, and the answer cell."""

import esolangs
from esolangs.generation.grid import grid_area


def _symmetric(profile: str, n: int, used: tuple[int, ...]) -> str:
    return "".join(
        profile[sum(r >> (n - 1 - i) & 1 for i in used)] for r in range(1 << n)
    )


def test_a_symmetric_table_counts_its_zeros_in_two_rows() -> None:
    """Majority of 12 is 100 cells; the comb drew 2,009."""
    majority = _symmetric("0" * 7 + "1" * 6, 12, tuple(range(12)))
    assert grid_area(esolangs.generate("Back", majority).source) == 100
    for profile, n, used in (
        ("0110100", 6, (0, 1, 2, 3, 4, 5)),
        ("1001", 6, (0, 3, 5)),
        ("011", 7, (2, 6)),
    ):
        table = _symmetric(profile, n, used)
        artifact = esolangs.generate("Back", table)
        assert artifact.source.count("\n") == 1
        for r in range(1 << n):
            result = artifact.evaluate([r >> (n - 1 - i) & 1 for i in range(n)])
            assert result.answer == table[r]
            # The answer is cell n, the last.
            assert len(result.observation.output.split()) == n + 1
