"""Boolean image masks as one integer per row, with no third-party arrays.

Almost everything done to a Line drawing is a whole-image bitwise step (erode,
redraw-and-compare) or a single-pixel probe from the walker.  Each row is one
Python ``int`` -- bit ``x`` set means pixel ``(y, x)`` is ink -- so a row-wide
AND is one operation.  A probe reads the row's bytes instead (:meth:`Mask.ink`):
``(row >> x) & 1`` copies the row, 35,800 bits on a 14-input drawing.

Against numpy, on the largest canvas the test suite builds (a 5-input decision
tree, 3600x2600), eroding via row bitmasks and scanning for the upscale factor
both finish in under 10ms, against 0.01s and 0.37s for numpy -- the scale scan
wins because it stops at the first non-uniform block instead of materialising a
padded copy per candidate.  Single-pixel reads measured identical to numpy's.

:class:`Mask` mimics the small slice of the ndarray API this codebase used --
``mask.shape``, ``mask[y, x]``, ``mask.any()``, ``.sum()`` -- so the walker in
``lattice.py`` reads as it did before.
"""

from __future__ import annotations

import operator
from collections.abc import Callable, Iterable, Iterator

from esolangs.runtime.source_hints import syntax_error


class Mask:
    """A 2-D boolean image, one row bitmask per scanline."""

    __slots__ = ("_bytes", "_row_bytes", "height", "rows", "width")

    def __init__(self, height: int, width: int, rows: list[int] | None = None) -> None:
        """Create a ``height`` x ``width`` mask, blank unless ``rows`` is given."""
        self.height = height
        self.width = width
        self.rows = [0] * height if rows is None else rows
        self._row_bytes = (width + 7) >> 3
        self._bytes: list[bytes | None] | None = None

    @property
    def shape(self) -> tuple[int, int]:
        """``(height, width)``, matching the ndarray attribute it replaces."""
        return self.height, self.width

    def __getitem__(self, index: tuple[int, int]) -> bool:
        """Read pixel ``(y, x)``."""
        y, x = index
        return bool((self.rows[y] >> x) & 1)

    def ink(self, y: int, x: int) -> bool:
        """Whether ``(y, x)`` is on the canvas and set."""
        if not (0 <= y < self.height and 0 <= x < self.width):
            return False
        cache = self._bytes
        if cache is None:
            cache = self._bytes = [None] * self.height
        row = cache[y]
        if row is None:
            row = cache[y] = self.rows[y].to_bytes(self._row_bytes, "little")
        return bool(row[x >> 3] >> (x & 7) & 1)

    def __setitem__(self, index: tuple[int, int], value: bool) -> None:
        """Set pixel ``(y, x)``."""
        y, x = index
        if self._bytes is not None:
            self._bytes[y] = None
        if value:
            self.rows[y] |= 1 << x
        else:
            self.rows[y] &= ~(1 << x)

    def any(self) -> bool:
        """Whether any pixel is set."""
        return any(self.rows)

    def sum(self) -> int:
        """How many pixels are set."""
        return sum(row.bit_count() for row in self.rows)

    def __eq__(self, other: object) -> bool:
        """Whether ``other`` is a mask with the same shape and same pixels."""
        if not isinstance(other, Mask):
            return NotImplemented
        return self.shape == other.shape and self.rows == other.rows

    def __hash__(self) -> int:  # pragma: no cover - masks are mutable
        """Refuse to hash: masks are mutable."""
        raise TypeError("Mask is mutable and not hashable")

    def copy(self) -> Mask:
        """Return an independent copy sharing no state with this one."""
        return Mask(self.height, self.width, list(self.rows))

    def _check(self, other: Mask) -> None:
        if self.shape != other.shape:
            raise syntax_error(
                f"mask shapes differ: {self.shape} vs {other.shape}",
                "use masks with identical height and width",
            )

    def _combine(self, other: Mask, op: Callable[[int, int], int]) -> Mask:
        """Apply ``op`` row by row with a same-shaped mask."""
        self._check(other)
        return Mask(
            self.height,
            self.width,
            [op(a, b) for a, b in zip(self.rows, other.rows, strict=True)],
        )

    def __and__(self, other: Mask) -> Mask:
        """Pixelwise AND with a same-shaped mask."""
        return self._combine(other, operator.and_)

    def __or__(self, other: Mask) -> Mask:
        """Pixelwise OR with a same-shaped mask."""
        return self._combine(other, operator.or_)

    def __xor__(self, other: Mask) -> Mask:
        """Pixelwise XOR with a same-shaped mask."""
        return self._combine(other, operator.xor)

    def __invert__(self) -> Mask:
        """Flip every pixel, staying inside the canvas width.

        Python ints are unbounded and two's-complement, so a bare ``~`` would
        produce a negative number with infinitely many leading ones; masking
        against the row width keeps each row a plain non-negative bit set.
        """
        full = (1 << self.width) - 1
        return Mask(self.height, self.width, [~row & full for row in self.rows])

    def nonzero(self) -> Iterator[tuple[int, int]]:
        """Yield ``(y, x)`` for every set pixel, in row-major order.

        Blank rows cost nothing.  An inked row is written once as binary
        text, low bit first, and its set bits found by ``str.find``: clearing
        bits from the int instead costs a whole-row operation per pixel.
        """
        for y, row in enumerate(self.rows):
            if not row:
                continue
            bits = bin(row)[:1:-1]
            x = bits.find("1")
            while x >= 0:
                yield y, x
                x = bits.find("1", x + 1)

    def bounds(self) -> tuple[int, int, int, int] | None:
        """Ink's bounding box as ``(top, left, bottom, right)``, or ``None``.

        Bottom and right are inclusive.  Costs one pass over the row list
        plus a couple of bit operations per non-empty row, independent of how
        much blank canvas surrounds the drawing.
        """
        top = bottom = None
        left = self.width
        right = -1
        for y, row in enumerate(self.rows):
            if not row:
                continue
            if top is None:
                top = y
            bottom = y
            low = (row & -row).bit_length() - 1
            left = min(left, low)
            right = max(right, row.bit_length() - 1)
        if top is None or bottom is None:
            return None
        return top, left, bottom, right

    def crop(self, top: int, left: int, height: int, width: int) -> Mask:
        """Cut out the ``height`` x ``width`` sub-mask cornered at ``(top, left)``."""
        keep = (1 << width) - 1
        rows = [(self.rows[y] >> left) & keep for y in range(top, top + height)]
        return Mask(height, width, rows)

    def subsample(self, step: int, off_y: int = 0, off_x: int = 0) -> Mask:
        """Take every ``step``-th pixel, starting from ``(off_y, off_x)``."""
        rows = []
        for y in range(off_y, self.height, step):
            row = self.rows[y] >> off_x
            # Binary digits reverse x order; select from the low bit first.
            bits = f"{row:b}"[::-step]
            rows.append(int(bits[::-1], 2))
        width = max(0, (self.width - off_x + step - 1) // step)
        return Mask(len(rows), width, rows)

    def erode(self) -> Mask:
        """Keep only ink whose whole 8-neighborhood is also ink.

        Exactly ``distance_transform_edt(mask) > sqrt(2)``: a pixel with any
        non-ink 8-neighbor lies within sqrt(2) of background, one without does
        not.  Three row ANDs plus two shifts per scanline.
        """
        full = (1 << self.width) - 1
        rows = []
        for y in range(self.height):
            band = self.rows[y]
            band &= self.rows[y - 1] if y else 0
            band &= self.rows[y + 1] if y + 1 < self.height else 0
            rows.append(band & (band << 1) & (band >> 1) & full)
        return Mask(self.height, self.width, rows)

    @classmethod
    def from_pixels(
        cls, height: int, width: int, pixels: Iterable[tuple[int, int]]
    ) -> Mask:
        """Build from the set pixels; one write each, not one row copy each."""
        rows: dict[int, bytearray] = {}
        for y, x in pixels:
            row = rows.get(y)
            if row is None:
                row = rows[y] = bytearray(width + 7 >> 3)
            row[x >> 3] |= 1 << (x & 7)
        mask = cls(height, width)
        for y, row in rows.items():
            mask.rows[y] = int.from_bytes(row, "little")
        return mask

    @classmethod
    def from_rows(cls, rows: list[list[bool]] | list[str]) -> Mask:
        """Build from a list of rows, each a bool sequence or a '.#' string.

        Only used by tests and by callers building a mask literally; the real
        pipeline goes through :func:`from_grey`.
        """
        height = len(rows)
        width = len(rows[0]) if height else 0
        packed = []
        for row in rows:
            value = 0
            for x, cell in enumerate(row):
                if cell is True or cell == "#":
                    value |= 1 << x
            packed.append(value)
        return cls(height, width, packed)


def from_grey(grey: list[bytearray] | tuple[bytes, ...], threshold: int = 128) -> Mask:
    """Threshold greyscale rows into an ink mask (ink = darker than mid-grey)."""
    height = len(grey)
    width = len(grey[0]) if height else 0
    rows = []
    patterns: dict[bytes, int] = {}
    levels = None
    for row in grey:
        key = bytes(row)
        value = patterns.get(key)
        if value is None:
            if key:
                if levels is None:
                    levels = bytes(
                        49 if level < threshold else 48 for level in range(256)
                    )
                value = int(key[::-1].translate(levels), 2)
            else:
                value = 0
            if len(patterns) < 1024:
                patterns[key] = value
        rows.append(value)
    return Mask(height, width, rows)
