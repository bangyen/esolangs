"""Execute the word lookup alone, with every input read and with some ignored."""

import random

import pytest

from esolangs.languages.intercal.descriptor import PAIR, TEMPLATE_CHAR
from esolangs.languages.intercal.generator import _inlined, _narrow, _words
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
        # Ignored between a pair, and after a single.
        (8, (0, 2, 3, 4, 5, 6, 7)),
        (8, (0, 1, 2, 4, 5, 6, 7)),
    ],
)
def test_words_execute_every_row(n: int, kept: tuple[int, ...]) -> None:
    size = 1 << len(kept)
    table = format(random.Random(n).getrandbits(size), f"0{size}b")
    program = _words(table, n, kept)
    for row in range(1 << n):
        index = int("".join(f"{row:0{n}b}"[slot] for slot in kept), 2)
        assert run_filled(
            run, _narrow(program).source, [PAIR] * n, row, n, TEMPLATE_CHAR
        ) == ("I\n" if table[index] == "1" else "_\n\n")


@pytest.mark.medium
def test_shared_words_execute_every_row() -> None:
    """Two 32-row words, each four times: their selects are defined once."""
    rng = random.Random(8)
    first, second = (format(rng.getrandbits(32), "032b") for _ in range(2))
    table, n = (first + second + second + first) * 2, 8
    program = _words(table, n, range(n), shared=True)
    assert program.source.count('<-"#') == 2
    assert len(program.source) < len(_words(table, n, range(n)).source)
    for row in range(1 << n):
        assert run_filled(
            run, _narrow(program).source, [PAIR] * n, row, n, TEMPLATE_CHAR
        ) == ("I\n" if table[row] == "1" else "_\n\n")


@pytest.mark.medium
@pytest.mark.parametrize(
    ("n", "kept"),
    [
        (6, tuple(range(6))),
        (9, tuple(range(9))),
        # Ignored before the first mask and between the two.
        (8, (1, 2, 3, 4, 5, 7)),
        (12, tuple(range(12))),
    ],
)
def test_inlined_words_execute_every_row(n: int, kept: tuple[int, ...]) -> None:
    """The last mask, read in READ OUT, takes the last inputs after the others."""
    size = 1 << len(kept)
    table = format(random.Random(n).getrandbits(size), f"0{size}b")
    program = _inlined(table, n, kept, shared=n == 9)
    assert program is not None
    assert program.source.count("<-") == -(-len(kept) // 5) - 1 + n - len(kept)
    rows = range(1 << n) if n < 12 else random.Random(n).sample(range(1 << n), 64)
    for row in rows:
        index = int("".join(f"{row:0{n}b}"[slot] for slot in kept), 2)
        assert run_filled(
            run, _narrow(program).source, [PAIR] * n, row, n, TEMPLATE_CHAR
        ) == ("I\n" if table[index] == "1" else "_\n\n")


def test_inlined_words_need_two_masks_and_no_input_ignored_late() -> None:
    table = format(random.Random(0).getrandbits(128), "0128b")
    assert _inlined(table[:32], 5, range(5)) is None
    assert _inlined(table[:64], 7, (0, 1, 2, 3, 4, 5)) is None
    assert _inlined(table, 8, (0, 1, 2, 3, 4, 5, 7)) is None
    assert _inlined(table[:64], 7, (0, 1, 3, 4, 5, 6)) is not None
