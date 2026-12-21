"""Exact prices for the selector banks, upper ones for the register banks."""

from collections.abc import Callable
from functools import partial

from esolangs.languages.iebel._banks import (
    Banks,
    bank_layout,
    selector_lines,
    suffix_bits,
)
from esolangs.languages.iebel._registers import (
    WORD,
    bank_bits,
    held_registers,
    register_lookup,
)
from esolangs.runtime.memory import format_integer


def _width_sum(count: int, address: Callable[[int], int]) -> int:
    """Count address digits by locating each decimal cut in a sorted layer."""
    total = count
    cut = 10
    last = address(count - 1)
    while cut <= last:
        low, high = 0, count
        while low < high:
            mid = (low + high) // 2
            if address(mid) < cut:
                low = mid + 1
            else:
                high = mid
        total += count - low
        cut *= 10
    return total


def _right_child(layout: Banks, depth: int, rank: int) -> int:
    return layout.address(depth + 1, 2 * rank + 1, layout.full_decoder_lines)


def _word_address(start: int, children: int, rank: int) -> int:
    # Before rank, every diagonal multiple of children+1 saves a jump.
    return start + 3 * rank - (rank + children) // (children + 1)


def bank_price(layout: Banks) -> int:
    """Price a complete word alphabet, counting each physical line once."""
    total = sum(len(line) + 1 for line in selector_lines(layout.selectors))
    for depth in range(layout.height):
        nodes = 1 << depth
        total += 12 * nodes + _width_sum(nodes, partial(_right_child, layout, depth))

    tests = sum(len(str(4 + i)) for i in range(layout.selectors - 1)) + 1
    total += (tests + layout.selectors * (4 + layout.word_digits)) << layout.height
    total += 28  # two print/halt pairs
    start = layout.decoder_start + 4
    child_digits = sum(
        len(format_integer(layout.decoder_start + delta)) for delta in (0, 2)
    )
    for level in range(layout.suffix):
        children = 1 << (1 << level)
        words = children**2
        total += (
            7 * words + 5 * (2 * words - children) + (2 * children - 1) * child_digits
        )
        if level + 1 < layout.suffix:
            child_digits = _width_sum(words, partial(_word_address, start, children))
            start += 3 * words - children
    return total - 1


def _corrections(n: int) -> int:
    """Most steps from a byte to the nearest literal naming an empty register."""
    full = {*range(1, (1 << bank_bits(n)) + 1), *held_registers(n)}
    free = [v for v in range(1, 256) if v not in full]
    return max(min(abs(v - word) for v in free) for word in range(1, 256))


def _plain(n: int) -> list[str]:
    """A program of equal words, each a three-digit load with no correction."""
    return register_lookup(f"{200:08b}"[::-1] * (1 << (n - 3)), n).split("\n")


def _count_down(word: int, shift: int) -> int:
    """Commands from the first halving through the halt."""
    steps = 0
    while shift:
        pairs, odd = divmod(word, 2)
        # Each pair takes six; the test that finds zero, then the shift's test.
        steps += 6 * pairs + 2 + 2 * odd
        # One step of the shift, the copy back (zero wraps round) and the jump.
        steps += 1 + 3 * (pairs or 256) + 1
        word, shift = pairs, shift - 1
    pairs, odd = divmod(word, 2)
    return steps + 6 * pairs + 4 + 2 * odd


def register_steps(n: int) -> int:
    """Both ends of the longest path: every load stepped and the dearest word."""
    select = bank_bits(n)
    height = n - select - 3
    size = 1 << select
    decode = max(
        3 * (word or 256) + _count_down(word, shift)
        for word in range(256)
        for shift in range(8)
    )
    # Setup, reads and tests; the loads and two jumps; the bit and its weights.
    walk = 2 + 2 * height + size * (1 + _corrections(n)) + 1 + 2 * select + 1
    return walk + 1 + 6 + 7 + decode


def register_bits(n: int) -> int:
    """Registers at their peaks, the line reached and the bytes read."""
    select = bank_bits(n)
    height = n - select - 3
    # 256 registers at a bit each; a byte adds 7, an ASCII digit 5, a shift 2.
    registers = 256 + 7 * ((1 << select) + 3) + 5 * (1 + height + select + 1) + 2
    lines = len(_plain(n)) + ((1 << n) // WORD) * _corrections(n) + (1 << height)
    return registers + lines.bit_length() + n.bit_length()


def size_terms(n: int, _: str) -> dict[str, int]:
    return {"F": bank_price(bank_layout(n, suffix_bits(n))) if n >= 7 else 0}


def execution_terms(n: int, _: str) -> dict[str, int]:
    return {"E": max(other_steps(n), register_steps(n)) if n >= 6 else 0}


def other_steps(n: int) -> int:
    """The longest run of the chains and, from seven inputs, the word banks."""
    if n < 7:
        return 3 * n + 2
    layout = bank_layout(n, suffix_bits(n))
    return max(3 * n + 2, 2 * n + layout.suffix + layout.selectors + 5)


def workspace_terms(n: int, _: str) -> dict[str, int]:
    return {"V": max(other_bits(n), register_bits(n)) if n >= 6 else 0}


def other_bits(n: int) -> int:
    """Peak written bits of the chains and, from seven inputs, the word banks."""
    if n < 7:
        return n + 275
    layout = bank_layout(n, suffix_bits(n))
    registers = 270 + (layout.selectors + 3).bit_length()
    return registers + n.bit_length() + layout.full_lines.bit_length()
