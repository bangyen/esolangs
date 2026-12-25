"""unsquare generator tests."""

import pytest

from esolangs.languages.unsquare import generator as boolean
from tests.generators.boolean_runners import _runner

run_unsquare = _runner("unsquare")


class TestUnsquare:
    """The table lives on the stack; the reads pop down to the answer."""

    @staticmethod
    def _rows(table: str) -> list[str]:
        """Every row of ``table`` as the generated program answers it."""
        n = (len(table) - 1).bit_length()
        program = boolean.unsquare(table)
        return [
            run_unsquare(program, list(format(row, f"0{n}b"))) for row in range(2**n)
        ]

    @pytest.mark.medium
    def test_one_push_and_one_pop_a_row(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Size is the table plus its addressing, not a tree over it."""
        # The state walk is shorter on these narrow tables; off for the pins.
        monkeypatch.setattr(boolean, "_walked", lambda *_: None)
        # The table's inputs interchange in two classes; this pins the lookup.
        monkeypatch.setattr(boolean, "signed_sums", lambda _lookup: [])
        for n in range(2, 11):
            table = "".join("01"[(row * row) % 3 % 2] for row in range(2**n))
            size = len(boolean.unsquare(table))
            d = max(0, (n - 3) // 2)
            assert size == 2**n + 2 ** (n - d) + 16 * (2**d - 1) + 8 * (n - d) + 26, n
