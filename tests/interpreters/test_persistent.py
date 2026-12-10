"""The chunked persistent tape behaves as the flat tuple it replaces."""

from __future__ import annotations

import random

import pytest

from esolangs.runtime.persistent import (
    CHUNK,
    Chunked,
    append,
    chunked,
    flatten,
    get,
    length,
    prepend,
    put,
)

#: Histories from this seed on start near a page boundary.
_PAGED = 100


def _random_history(seed: int) -> tuple[list[int], Chunked[int]]:
    """Apply one random mix of appends, prepends and writes to both shapes."""
    rng = random.Random(seed)
    reference: list[int] = []
    tape: Chunked[int] = ()
    if seed >= _PAGED:
        # Nearly a page, so both ends open a new one.
        reference = list(range(CHUNK * CHUNK - 8))
        tape = chunked(reference)
    for _ in range(rng.randint(0, 3 * CHUNK + 5)):
        roll = rng.random()
        value = rng.randint(0, 9)
        if roll < 0.3:
            reference.append(value)
            tape = append(tape, value)
        elif roll < 0.5:
            reference.insert(0, value)
            tape = prepend(tape, value)
        elif reference:
            index = rng.randrange(len(reference))
            reference[index] = value
            tape = put(tape, index, value)
    return reference, tape


# Seed 1 stays in one chunk; 5 and 6 grow to three; the last spans three pages.
@pytest.mark.parametrize("seed", [1, 5, 6, 101])
def test_every_history_reads_back_as_the_list(seed: int) -> None:
    """Flatten, length and every index agree with a list after any history."""
    reference, tape = _random_history(seed)
    assert flatten(tape) == tuple(reference)
    assert length(tape) == len(reference)
    for index, expected in enumerate(reference):
        assert get(tape, index) == expected


# Seed 1 stays in one chunk; 5 and 6 grow to three; the last spans three pages.
@pytest.mark.parametrize("seed", [1, 5, 6, 101])
def test_the_chunk_invariant_holds(seed: int) -> None:
    """Every chunk and page but the first and last is full; none is empty."""
    _reference, tape = _random_history(seed)
    assert all(len(page) == CHUNK for page in tape[1:-1])
    assert len(tape) >= 3 or seed < _PAGED
    chunks = [chunk for page in tape for chunk in page]
    assert all(len(chunk) == CHUNK for chunk in chunks[1:-1])
    assert all(chunks)
    assert all(tape)


def test_reads_past_the_end_raise() -> None:
    """The end is an error, as it is for a tuple, and so is a negative index."""
    tape = chunked(range(CHUNK + 3))
    with pytest.raises(IndexError):
        get(tape, CHUNK + 3)
    with pytest.raises(IndexError):
        put(tape, CHUNK + 3, 0)
    with pytest.raises(IndexError):
        get(prepend((), 1), 1)
    with pytest.raises(IndexError):
        get((), 0)
    # A tuple would read a negative index from the end; a tape has no end
    # to count from, since its last chunk is partial.
    with pytest.raises(IndexError):
        get(tape, -1)


def test_a_write_shares_every_untouched_chunk() -> None:
    """The point of the shape: a write rebuilds one chunk and one page."""
    tape = chunked(range(2 * CHUNK * CHUNK))
    written = put(tape, CHUNK + 1, -1)
    assert written[1] is tape[1]
    assert [i for i in range(CHUNK) if written[0][i] is not tape[0][i]] == [1]
    assert flatten(written)[CHUNK + 1] == -1


def test_the_tape_is_a_hashable_value() -> None:
    """States hold the tape, and states are hashed and compared."""
    one = append(chunked(range(5)), 9)
    other = put(chunked(range(6)), 5, 9)
    assert one == other
    assert hash(one) == hash(other)
