"""Resource bounds of the brainfuck generator."""

from typing import NamedTuple

from esolangs.generation.two_counters import TOP_LEVEL
from esolangs.languages.brainfuck.lookup import counter_widths, suffix_bits


class CounterBounds(NamedTuple):
    """Upper bounds for the two-counter lookup."""

    chars: int
    steps: int
    tape: int
    pointer: int


def counter_bounds(n: int, split: tuple[int, int, int]) -> CounterBounds:
    """Price the two-counter lookup with every input essential.

    ``split`` is its inputs that fork, count chunks and pick a cell.

    A cell's level moves at most 2 a chunk and 1 over all of a chain's
    chunks (test_level_moves_stay_under_their_price).
    """
    forks, chunk, cell = split
    chains, chunks, cells = 1 << forks, 1 << chunk, 1 << cell
    away = cells + 2
    chain = cells + 1 + (chunks - 1) * (cells + 5) + 2 * cells + 9
    chain += cells * (2 * chunks + 1)
    chars = 49 * n + 10 * (chunk - 2) + 4 * cells + 13
    chars += 2 * cell + cells - 1 + 4 * away + 4 + 100
    if forks:
        # A fork is 15 characters, less the first one's leading move.
        chars += 2 * forks + (chunk - 3 + 2 * forks) + forks - 1
        chain += chunk - 2
    # One chain runs.  All else runs at most once but the loops adding up the
    # count, copying it to the counters and moving the level out.
    steps = chars + 15 * forks + chain
    chars += 15 * (chains - 1) + chains * chain
    count = (1 << (chunk - 1)) - 1
    loops = sum(6 * ((1 << i) - 1) for i in range(1, chunk - 1))
    loops += count * (2 * cells + 8) + TOP_LEVEL * (2 * away + 3)
    # A level takes three bits, a byte read or printed six and others one.
    length = 2 * forks + chunk - 2 + 2 * cells + 5
    return CounterBounds(chars, steps + loops, length + 2 * cells + 5, length)


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Price the full prefix, pair codes of both polarities and the decoder."""
    if n <= 3:
        return {"F": (109, 186, 286)[n - 1]}
    if n == 4:  # Too few pairs to balance the polarities: 3 under the formula.
        return {"F": 374}
    k = suffix_bits(n)
    rows = 1 << n
    word = 7 * rows // 4 + 15 * (rows >> k) + 54 * n - 3 * k + (2 << k) + 71
    return {
        "F": min(word, counter_bounds(n, counter_widths(n)).chars) if n >= 8 else word
    }


def step_terms(n: int, _: str) -> dict[str, int]:
    """Return the larger step bound of the word and two-counter lookups."""
    k = suffix_bits(n)
    word = 65 * n - 14 * k + 4 * (1 << k) + 91
    steps = max(word, counter_bounds(n, counter_widths(n)).steps) if n >= 8 else word
    return {"E": steps}


def tape_terms(n: int, _: str) -> dict[str, int]:
    """Return the larger tape and pointer bounds of the two lookups."""
    k = suffix_bits(n)
    w = 1 << k
    tape, pointer = 9 * w // 2 - 3 * k + 3 * n + 6, 2 * n - 2 * k + w + max(n - k, 4)
    if n >= 8:
        counted = counter_bounds(n, counter_widths(n))
        tape, pointer = max(tape, counted.tape), max(pointer, counted.pointer)
    return {"K": k, "W": w, "V": tape, "P": pointer}
