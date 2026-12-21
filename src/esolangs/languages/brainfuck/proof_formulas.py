"""Resource bounds of the brainfuck generator."""

from typing import NamedTuple

from esolangs.generation.raw_index import PRINT, add, raw_bias, read
from esolangs.generation.two_counters import TOP_LEVEL, chunk_inputs
from esolangs.languages.brainfuck.lookup import SUMMED, WIDEST

#: Steps in a read or print past its characters: its loop's other five passes.
_LOOPED = 60


class LookupBounds(NamedTuple):
    """Upper bounds for a lookup."""

    chars: int
    steps: int
    tape: int
    pointer: int


def counter_bounds(n: int) -> LookupBounds:
    """Price the two-counter lookup with every input essential.

    A cell's level moves at most 2 a chunk and 1 over all of the chunks
    (test_level_moves_stay_under_their_price).
    """
    chunk = chunk_inputs(n)
    chunks, cells = 1 << chunk, 1 << (n - 1 - chunk)
    away = cells + 2
    # Every input but the count's is reduced at once, and those share one fix.
    chars = len(read()) * (n - chunk + 1) + 10 * (chunk - 2) + 26
    chars += len(PRINT) + 2 * (n - 1 - chunk) + 5 * cells + 4 * away + 68
    chars += cells + 1 + (chunks - 1) * (cells + 5) + 2 * cells + 9
    chars += cells * (2 * chunks + 1)
    # All runs at most once but the reads and print and the loops adding up the
    # count, copying it to the counters and moving the level out.
    count = (1 << (chunk - 1)) - 1
    loops = _LOOPED * (n - chunk + 3) + 6 * 255 * (chunk - 2)
    loops += count * (2 * cells + 8) + TOP_LEVEL * (2 * away + 3)
    # A level takes three bits and others one, but for a byte read or printed
    # and its loop's count; the raw bytes are gone before the levels.
    length = chunk - 2 + 2 * cells + 5
    return LookupBounds(chars, chars + loops, length + 2 * cells + 7, length)


def _walk_steps(stride: int) -> int:
    """Return the most steps moving up to 255 strides."""
    return 1 + 255 * (stride + 3) + (2 * stride + 3) * 255 * 127


def gapped_bounds(n: int, halvings: int) -> LookupBounds:
    """Price the lookup over ``n`` inputs, ``2^halvings`` pairs to a gap.

    The four ways to turn the levels round -1..2 cost a pair four units
    between them, so one costs its pairs at most one each.
    """
    group = 1 << halvings
    stride = group + 1
    moves = max(0, n - 1 - halvings - SUMMED)
    lead = n - 1 - halvings - moves
    far = stride << moves
    pairs = 1 << (n - 1)
    layout = 2 * pairs + pairs // group - 1
    fix = sum(map(len, raw_bias(lead, 0)))
    halves = sum(
        len(read(stride)) + 3 + 9 * half + 4 * half * half
        for half in (group >> rank + 1 for rank in range(halvings))
    )
    decoder = 2 + 3 + 4 * 2 + 4 + 2 * 3
    chars = layout + fix + (lead + 25) + (3 * far + 7) + halves
    chars += len(read(stride)) + 6 + 2 + decoder + len(add(48, stride)) + 1
    chars += moves * (len(read(stride)) + 3) + far - stride
    # Each cell and sum stays in a byte; the fix and ignored last bytes loop too.
    steps = chars + _walk_steps(far) + lead * 11 * 255 + 600
    steps += (moves + halvings + 2) * 6 * (2 * stride + 11)
    steps += sum(
        half * 255 * (2 * half + 5)
        for half in (group >> i + 1 for i in range(halvings))
    )
    # A cell of the layout may be negative, and the walk may wrap round.
    away = 256 * far
    right = pairs + pairs // group + stride + 2
    tape = 8 * pairs + pairs // group + stride + 2 + away + 3 * 7
    return LookupBounds(chars, steps, tape, max(away, right))


def lookup_bounds(n: int) -> list[LookupBounds]:
    """Return every lookup's bounds from two inputs."""
    found = [
        gapped_bounds(n, halvings)
        for halvings in range(min(WIDEST.bit_length(), n - 1))
    ]
    return [*found, counter_bounds(n)] if n >= 8 else found


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Return the shortest lookup's bound, or the exhaustive maximum."""
    if n <= 4:
        return {"F": (37, 83, 144, 154)[n - 1]}
    return {"F": min(lookup.chars for lookup in lookup_bounds(n))}


def step_terms(n: int, _: str) -> dict[str, int]:
    """Return the slowest lookup's bound."""
    return {"E": max(lookup.steps for lookup in lookup_bounds(max(n, 3)))}


def tape_terms(n: int, _: str) -> dict[str, int]:
    """Return the lookups' largest tape and reach."""
    lookups = lookup_bounds(max(n, 3))
    return {
        "V": max(lookup.tape for lookup in lookups),
        "P": max(lookup.pointer for lookup in lookups),
    }
