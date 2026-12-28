"""unsquare generator tests."""

import random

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
    def test_one_push_and_one_pop_two_rows(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Size is the table plus its addressing, not a tree over it."""
        # The state walk is shorter on these narrow tables; off for the pins.
        monkeypatch.setattr(boolean, "_walked", lambda *_: None)
        # The table's inputs interchange in two classes; this pins the lookup.
        monkeypatch.setattr(boolean, "signed_sums", lambda _lookup: [])
        # A loop sums the halving reads on these; off, the pins are per read.
        monkeypatch.setattr(boolean, "_LOOPED", False)
        for n in range(2, 11):
            table = "".join("01"[(row * row) % 3 % 2] for row in range(2**n))
            size = len(boolean.unsquare(table))
            d = max(0, (n - 4) // 2)
            nodes = 17 * 2**d - 15 if d else 0
            around = nodes + 2 ** (n - 1 - d) + 10 * (n - 1 - d) + 36
            # A cell is a push and at most one step before it.
            assert 2 ** (n - 1) <= size - around <= 2**n, n

    def test_a_loop_sums_a_halving_run_past_an_ignored_read(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The reads after an ignored one sum in a loop too, and every row holds."""
        rng = random.Random(0)
        inner = "".join(rng.choice("01") for _ in range(2**7))
        # Input 3 of 8 ignored: weights 64, 32, 16, 0, 8, 4, 2, 1.
        table = "".join(inner[row >> 5 << 4 | row & 15] for row in range(2**8))
        program = boolean.unsquare(table)
        assert program.index(boolean._HORNER) > program.index("<AiA")
        assert self._rows(table) == list(table)
        monkeypatch.setattr(boolean, "_LOOPED", False)
        assert len(program) < len(boolean.unsquare(table))
