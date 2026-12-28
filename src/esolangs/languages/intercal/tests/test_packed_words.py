"""Execute the word lookup alone, with every input read and with some ignored."""

import random

import pytest

from esolangs.languages.intercal.descriptor import PAIR, TEMPLATE_CHAR
from esolangs.languages.intercal.generator import _words
from esolangs.languages.intercal.interpreter import run
from tests.support.generator_support import run_filled


@pytest.mark.medium
@pytest.mark.parametrize(
    ("n", "kept"),
    [
        (1, (0,)),
        (4, (0, 1, 2, 3)),
        (5, tuple(range(5))),
        (8, tuple(range(8))),
        # Ignored before the first mask, within both masks and last.
        (9, (1, 2, 4, 5, 7)),
        (9, (1, 2, 3, 5, 6, 7)),
    ],
)
def test_words_execute_every_row(n: int, kept: tuple[int, ...]) -> None:
    size = 1 << len(kept)
    table = format(random.Random(n).getrandbits(size), f"0{size}b")
    program = _words(table, n, kept).source
    for row in range(1 << n):
        index = int("".join(f"{row:0{n}b}"[slot] for slot in kept), 2)
        assert run_filled(run, program, [PAIR] * n, row, n, TEMPLATE_CHAR) == (
            "I\n" if table[index] == "1" else "_\n\n"
        )


@pytest.mark.medium
def test_shared_words_execute_every_row() -> None:
    """Two 32-row words, each four times: their selects are defined once."""
    rng = random.Random(8)
    first, second = (format(rng.getrandbits(32), "032b") for _ in range(2))
    table, n = (first + second + second + first) * 2, 8
    program = _words(table, n, range(n), shared=True).source
    assert program.count('<-"#') == 2
    assert len(program) < len(_words(table, n, range(n)).source)
    for row in range(1 << n):
        assert run_filled(run, program, [PAIR] * n, row, n, TEMPLATE_CHAR) == (
            "I\n" if table[row] == "1" else "_\n\n"
        )
