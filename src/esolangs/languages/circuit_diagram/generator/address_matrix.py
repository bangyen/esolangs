"""One-hot address decoders driving a rectangular lookup on a single XOR net."""

from __future__ import annotations

from itertools import pairwise

_Pin = tuple[int, int]  # rail column, row of its driver


class _Drawing:
    def __init__(self, height: int, width: int) -> None:
        self.grid = [bytearray(b" " * width) for _ in range(height)]
        self.rails: dict[_Pin, tuple[int, int]] = {}

    def glyph(self, x: int, y: int, char: bytes) -> None:
        self.grid[y][x] = char[0]

    def wire(self, x: int, end: int, y: int) -> None:
        self.grid[y][x + 1 : end] = b"-" * (end - x - 1)

    def pin(self, x: int, y: int) -> _Pin:
        self.glyph(x, y, b".")
        return x, y

    def rail(self, pin: _Pin, y: int) -> None:
        x, driver = pin
        if y != driver:
            top, bottom = self.rails.get(pin, (driver, driver))
            self.rails[pin] = min(top, y), max(bottom, y)
        self.pin(x, y)

    def tap(self, pin: _Pin, end: int, y: int) -> _Pin:
        x, _ = pin
        self.rail(pin, y)
        self.wire(x, end, y)
        return self.pin(end, y)

    def render(self) -> str:
        for (x, _), (top, bottom) in self.rails.items():
            for row in range(top + 1, bottom):
                line = self.grid[row]
                if line[x] == ord(" "):
                    line[x] = ord("|")
                elif line[x] == ord("-"):
                    line[x] = ord("=")
        return "\n".join(line.rstrip().decode("ascii") for line in self.grid)


class AddressMatrix:
    """Race the occupied rectangle before allocating its grid."""

    prefix = ""

    def __init__(
        self, table: str, used: list[int], inputs: int, *, extra_row_bit: bool = False
    ) -> None:
        """Locate the last programmed column of a nonconstant projected table."""
        self.table = table
        self.used = used
        self.inputs = inputs
        self.row_bits = (len(used) + 1) // 2 + int(extra_row_bit)
        column_bits = len(used) - self.row_bits
        self.columns = 1 << column_bits
        self.bit = "0" if table.count("1") > len(table) // 2 else "1"
        self.active = [
            c for c in range(self.columns) if self.bit in table[c :: self.columns]
        ]
        self.start = 9 * len(used) + 7
        self.ycol = inputs + column_bits + 3
        self.yrow = self.ycol + 4 * self.columns + self.row_bits
        self.output = self.yrow + 4 * (1 << self.row_bits) + 1

    def bounds(self) -> tuple[int, int]:
        """Return the occupied height and width, including the output colon."""
        return self.output + 1, self.start + 5 * self.active[-1] + 7

    def render(self) -> str:
        """Draw the decoders and the shared return bus."""
        drawing = _Drawing(*self.bounds())
        literals: list[tuple[_Pin, _Pin]] = []
        for port in range(self.inputs):
            drawing.glyph(0, port, b"-")
        for j, port in enumerate(self.used):
            x, y = 5 + 9 * j, port
            drawing.wire(0, x, y)
            raw = drawing.pin(x, y)
            drawing.wire(x, x + 2, y)
            drawing.glyph(x + 2, y, b"~")
            literals.append((drawing.pin(x + 3, y), raw))

        # Delay the true root until the input complements have arrived.
        y = self.inputs + 1
        drawing.glyph(0, y, b"(")
        drawing.wire(0, 2, y)
        drawing.glyph(2, y, b"~")
        root = drawing.pin(3, y)

        def decode(start: int, stop: int, base: int) -> list[_Pin]:
            signals = [root]
            for level in range(start, stop):
                gate = 11 + 9 * level
                remaining = stop - level - 1
                children = []
                for k in range(2 * len(signals)):
                    row = base + (4 * k << remaining) - remaining
                    drawing.tap(signals[k // 2], gate - 1, row + 1)
                    drawing.tap(literals[level][k % 2], gate - 1, row - 1)
                    drawing.glyph(gate, row, b"a")
                    children.append(drawing.pin(gate + 1, row))
                signals = children
            return signals

        cols = decode(self.row_bits, len(literals), self.ycol)
        rows = decode(0, self.row_bits, self.yrow)
        # The inward rail leaves two columns between its taps and the
        # previous cell's return dots, which join diagonally at distance one.
        rails = {
            c: drawing.tap(cols[c], self.start + 5 * c + 1, self.ycol + 4 * c)
            for c in self.active
        }
        # One NAND complements the XOR of all programmed cells.
        gate_type = b"A" if self.bit == "0" else b"a"
        for r, driver in enumerate(rows):
            row_pin = driver
            y = self.yrow + 4 * r
            for c, bit in enumerate(
                self.table[r * self.columns : (r + 1) * self.columns]
            ):
                if bit == self.bit:
                    x = self.start + 5 * c
                    row_pin = drawing.tap(row_pin, x + 2, y)
                    drawing.tap(rails[c], x + 2, y + 2)
                    drawing.glyph(x + 3, y + 1, gate_type)
                    gate_type = b"a"
                    # All drivers in this column share its return rail.
                    drawing.rail((x + 4, self.output), y + 1)
        returns = [self.start + 5 * c + 4 for c in self.active]
        for x in returns:
            drawing.pin(x, self.output)
        for x, end in pairwise(returns):
            drawing.wire(x, end, self.output)
        end = returns[-1] + 2
        drawing.wire(returns[-1], end, self.output)
        drawing.glyph(end, self.output, b":")
        return drawing.render()
