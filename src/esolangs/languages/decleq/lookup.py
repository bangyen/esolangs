"""Read-only word pages addressed by native decrement-and-copy instructions."""

from collections.abc import Iterator, Sequence
from functools import lru_cache

from esolangs.runtime.memory import format_integer

_POINTER = 3
_SCRATCH = 4


def word_bits(n: int) -> int:
    """Use the larger dictionary once its payload saving amortizes it."""
    return 8 if n < 21 else 16


@lru_cache(maxsize=2)
def dictionary(width: int) -> tuple[tuple[int, ...], tuple[int, ...]]:
    """Map every word to the end of its window in a binary de Bruijn cycle."""
    digits = [0] * (width + 1)
    cycle: list[int] = []

    def necklaces(pos: int, period: int) -> None:
        if pos > width:
            if width % period == 0:
                cycle.extend(digits[1 : period + 1])
            return
        digits[pos] = digits[pos - period]
        necklaces(pos + 1, period)
        if digits[pos] == 0:
            digits[pos] = 1
            necklaces(pos + 1, pos)

    necklaces(1, 1)
    # Five cells precede the cycle. Raw ASCII 48/49 must address 1/2 so a
    # decrement branches on the input bit without the tree's 47 passes.
    # A cycle shorter than that repeats until it reaches cell 49.
    period = len(cycle)
    start = (cycle.index(1) - 1 - (48 - 5)) % period
    cycle = cycle[start:] + cycle[:start]
    cycle = (cycle * (45 // period + 2))[: max(period + width - 1, 45)]
    mask = (1 << width) - 1
    pointers = [0] * (mask + 1)
    word = 0
    for offset, bit in enumerate(cycle):
        word = ((word << 1) | bit) & mask
        if offset >= width - 1 and not pointers[word]:
            pointers[word] = 5 + offset + 2
    return tuple(bit + 1 for bit in cycle), tuple(pointers)


class Lookup:
    """The decoder and directory addresses, independent of the word literals."""

    def __init__(self, n: int, inputs: Sequence[int], width: int = 0) -> None:
        """Lay out code for the retained inputs and price the physical addresses."""
        self.width = width or word_bits(n)
        low = self.width.bit_length() - 1
        size = 1 << len(inputs)
        page_bits = min(len(inputs) - low, (4 * n - 1).bit_length())
        self.page = 1 << page_bits
        high = len(inputs) - low - page_bits
        self.groups = 1 << high
        self.start = 5 + len(dictionary(self.width)[0])
        code: list[int] = []

        def pc() -> int:
            return self.start + len(code)

        def guard(rank: int, skip: int) -> None:
            code[3 * inputs[rank] + 1] = pc()
            code.extend((0, _SCRATCH, pc() + 3 * (skip + 1)))

        def select(rank: int, bits: int) -> None:
            for j in range(bits):
                steps = 1 << (bits - j - 1)
                guard(rank + j, steps)
                code.extend((_POINTER, _POINTER, 0) * steps)

        for _ in range(n):
            code.extend((-1, _SCRATCH, pc() + 3))
        root_operand = len(code)
        for i in range(high):
            dest = pc() + 9 if i + 1 < high else _POINTER
            code.extend((0, dest, 0))
            guard(i, 1)
            code.extend((dest, dest, 0))
        if high:
            code.extend((_POINTER, pc() + 3, 0, 0, _POINTER, 0))
        else:
            code.extend((0, _POINTER, 0))

        select(high, page_bits)
        code.extend((_POINTER, pc() + 3, 0, 0, _POINTER, 0))
        select(high + page_bits, low)
        # Patch the test's first operand to the selected dictionary cell.
        out = pc()
        zero_char = out + 18
        one_char = zero_char + 1
        self.root = one_char + 1
        self.payload = self.root + 2 * self.groups - 1
        self.halt = self.payload + size // self.width
        code.extend((_POINTER, out + 3, 0))
        code.extend((0, _SCRATCH, out + 12))
        code.extend((-2, one_char, out + 9))
        code.extend((0, 0, self.halt))
        code.extend((-2, zero_char, out + 15))
        code.extend((0, 0, self.halt))
        code.extend((48, 49))
        code[root_operand] = self.root
        self.code = code
        self.entry = (0, 0, self.start, 0, 0)
        self.exit = (one_char, one_char, self.halt)

    def directory(self) -> Iterator[range]:
        """Each pointer run names adjacent children or the high ends of pages."""
        count = 1
        while count < self.groups:
            first = self.root + 2 * count + 1 + (2 * count == self.groups)
            yield range(first, first + 2 * count, 2)
            count *= 2
        first = self.payload + self.page + 1
        yield range(first, first + self.page * self.groups, self.page)

    def emit(self, table: str) -> str:
        """Store reversed pages and words so a set address bit decrements."""
        bits, pointers = dictionary(self.width)
        cells = [*self.entry, *bits, *self.code]
        for run in self.directory():
            cells.extend(run)
        for lo in reversed(range(0, len(table), self.width)):
            word = int(table[lo : lo + self.width][::-1], 2)
            cells.append(pointers[word])
        cells.extend(self.exit)
        return " ".join(map(format_integer, cells))
