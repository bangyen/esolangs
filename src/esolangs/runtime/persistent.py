"""A persistent tape: an immutable sequence whose writes cost a chunk, not the tape.

A flat-tuple write ``(*cells[:i], v, *cells[i + 1:])`` copies the whole
tape, and the boolean corpus writes Theta(T) times to Theta(T) cells, so
execution grew Theta(T^2): x2.5 per added input at nine inputs for one
language and x2.6/x2.5/x2.5 for three more, against a linear x2.0.  Stored as
pages of fixed-size chunks, a write copies one chunk, one page and the page
index, and every untouched chunk is the *same object*, which also makes
Brent's snapshot equality compare by identity.  With one index over all
chunks a 2^16-cell write still copied 2,048 entries, and a 16-input row took
14 times a 14-input one; pages make it 64.

Invariant: every chunk but the tape's first and last holds exactly
:data:`CHUNK` items, those two hold one to :data:`CHUNK`; every page but the
first and last holds :data:`CHUNK` chunks, those two one to :data:`CHUNK`;
an empty tape is ``()``.  Indexing pads the first chunk on the fly, so a
prepend never re-chunks.
"""

from __future__ import annotations

from collections.abc import Iterable

#: Items per chunk, and chunks per page.  A power of two so the index splits
#: with a shift and a mask; 32 puts the crossover with a flat tuple near
#: sixty cells, below every boolean program's tape.
CHUNK = 32
_SHIFT = CHUNK.bit_length() - 1
_MASK = CHUNK - 1

type Page[T] = tuple[tuple[T, ...], ...]
type Chunked[T] = tuple[Page[T], ...]


def split[T](items: tuple[T, ...]) -> Page[T]:
    """Cut a tuple into runs of :data:`CHUNK`."""
    return tuple(items[i : i + CHUNK] for i in range(0, len(items), CHUNK))


def chunked[T](items: Iterable[T]) -> Chunked[T]:
    """Build a chunked tape from a sequence."""
    return split(split(tuple(items)))


def flatten[T](tape: Chunked[T]) -> tuple[T, ...]:
    """Return the tape as one flat tuple, for the views that report it."""
    return tuple(item for page in tape for chunk in page for item in chunk)


def length[T](tape: Chunked[T]) -> int:
    """Return how many items the tape holds."""
    if not tape:
        return 0
    first, last = tape[0], tape[-1]
    chunks = len(first)
    if len(tape) > 1:
        chunks += (len(tape) - 2) * CHUNK + len(last)
    elif chunks == 1:
        return len(first[0])
    return (chunks - 2) * CHUNK + len(first[0]) + len(last[-1])


def _locate[T](tape: Chunked[T], index: int) -> tuple[int, int, int]:
    """Split ``index`` into (page, chunk, offset), padding the first chunk."""
    if index < 0:
        raise IndexError(index)
    first = tape[0]
    pad = CHUNK - len(first[0])
    padded = index + pad
    chunk, inner = padded >> _SHIFT, padded & _MASK
    if chunk < len(first):
        # The first chunk is stored without its padding, so its offsets
        # shift back down; every later chunk is full and its offsets stand.
        return 0, chunk, inner if chunk else inner - pad
    chunk -= len(first)
    return 1 + (chunk >> _SHIFT), chunk & _MASK, inner


def get[T](tape: Chunked[T], index: int) -> T:
    """Return the item at ``index``; raises :class:`IndexError` past the end."""
    if 0 <= index < len(tape[0][0]):
        return tape[0][0][index]
    page, chunk, inner = _locate(tape, index)
    return tape[page][chunk][inner]


def put[T](tape: Chunked[T], index: int, value: T) -> Chunked[T]:
    """Return the tape with ``index`` set to ``value``.

    ``index`` must be inside the tape; growth is :func:`append` and
    :func:`prepend`.
    """
    if 0 <= index < len(tape[0][0]):
        at = outer = 0
        inner = index
    else:
        at, outer, inner = _locate(tape, index)
    page = tape[at]
    chunk = page[outer]
    if inner >= len(chunk):
        raise IndexError(index)
    chunk = (*chunk[:inner], value, *chunk[inner + 1 :])
    page = (*page[:outer], chunk, *page[outer + 1 :])
    return (page,) if len(tape) == 1 else (*tape[:at], page, *tape[at + 1 :])


def append[T](tape: Chunked[T], value: T) -> Chunked[T]:
    """Return the tape one item longer at the right end."""
    if tape:
        page = tape[-1]
        if len(page[-1]) < CHUNK:
            return (*tape[:-1], (*page[:-1], (*page[-1], value)))
        if len(page) < CHUNK:
            return (*tape[:-1], (*page, (value,)))
    return (*tape, ((value,),))


def prepend[T](tape: Chunked[T], value: T) -> Chunked[T]:
    """Return the tape one item longer at the left end, ``value`` at index 0."""
    if tape:
        page = tape[0]
        if len(page[0]) < CHUNK:
            return (((value, *page[0]), *page[1:]), *tape[1:])
        if len(page) < CHUNK:
            return (((value,), *page), *tape[1:])
    return (((value,),), *tape)
