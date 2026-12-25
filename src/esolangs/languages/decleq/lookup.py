"""Read-only word pages addressed by native decrement-and-copy instructions."""

from collections.abc import Iterator, Sequence

from esolangs.runtime.memory import format_integer

_POINTER = 3
_SCRATCH = 4


#: Rows a word holds, and the inputs that pick one of them.
_WORD, _LOW = 4, 2


def _cycle() -> tuple[str, list[int]]:
    """Return a cycle holding every word and where to enter it for each.

    A word is entered two cells past its last bit.
    """
    period = 1 << _WORD
    cycle = "0" * (_WORD - 1)
    while len(cycle) < period + _WORD - 1:
        word = cycle[1 - _WORD :] + "1"
        cycle += "0" if word in cycle else "1"
    # Five cells precede it.  Raw ASCII 48/49 must address 1/2, so that a
    # decrement branches on the input bit without the tree's 47 passes: the
    # cycle repeats up to cell 49.
    start = (cycle.index("01") - (48 - 5)) % period
    cycle = (cycle[:period] * 5)[start : start + 45]
    words = (f"{word:0{_WORD}b}" for word in range(period))
    return cycle, [5 + cycle.index(word) + _WORD + 1 for word in words]


_CYCLE, _POINTERS = _cycle()


class Lookup:
    """The decoder and directory addresses, independent of the word literals."""

    def __init__(self, n: int, inputs: Sequence[int]) -> None:
        """Lay out code for the retained inputs and price the physical addresses."""
        size = 1 << len(inputs)
        page_bits = min(len(inputs) - _LOW, (4 * n - 1).bit_length())
        self.page = 1 << page_bits
        high = len(inputs) - _LOW - page_bits
        self.groups = 1 << high
        self.start = 5 + len(_CYCLE)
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
        select(high + page_bits, _LOW)
        # Patch the test's first operand to the selected dictionary cell.
        out = pc()
        zero_char = out + 18
        one_char = zero_char + 1
        self.root = one_char + 1
        self.payload = self.root + 2 * self.groups - 1
        self.halt = self.payload + size // _WORD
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
        cells = [*self.entry, *(int(bit) + 1 for bit in _CYCLE), *self.code]
        for run in self.directory():
            cells.extend(run)
        for lo in reversed(range(0, len(table), _WORD)):
            word = int(table[lo : lo + _WORD][::-1], 2)
            cells.append(_POINTERS[word])
        cells.extend(self.exit)
        return " ".join(map(format_integer, cells))
