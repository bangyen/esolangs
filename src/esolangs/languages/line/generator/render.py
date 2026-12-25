"""Draw Line programs as pixels: a canvas, its arrowhead and a plan of both.

Line (https://esolangs.org/wiki/Line) has no text format: the wiki defines
each instruction as a hand-drawn curve and is tagged "Unimplemented".  A
program is drawn like the wiki's examples -- straight runs, corners, a diagonal
kink per instruction (:mod:`.layout`), a filled arrowhead cursor.
"""

from __future__ import annotations

import itertools
from collections.abc import Callable, Iterable
from dataclasses import dataclass

from .layout import _turn_left

type Point = tuple[int, int]

# One grid unit in pixels; roughly the wiki's own scale per straight run.
_UNIT = 20
#: Blank pixels around the ink.
_MARGIN = 3


class Canvas:
    """An 8-bit greyscale raster with the two drawing primitives Line needs.

    Bresenham and a scanline fill over one ``bytearray`` per row, the shape
    :mod:`png` writes.  What matters is that :mod:`extract` reads it back:
    strokes exactly 1px (:func:`extract.detect_scale`), the arrowhead the
    only region surviving erosion, inside :data:`extract._FILL_RATIO_RANGE`.
    """

    def __init__(self, width: int, height: int, colour: int = 255) -> None:
        """Create a ``width`` x ``height`` canvas filled with ``colour``."""
        self.width = width
        self.height = height
        self.pixels = [bytearray([colour]) * width for _ in range(height)]

    def line(self, points: list[tuple[float, float]], colour: int = 0) -> None:
        """Stroke a 1px-wide polyline through ``points`` given as ``(x, y)``."""
        for (x0, y0), (x1, y1) in itertools.pairwise(points):
            self._segment(round(x0), round(y0), round(x1), round(y1), colour)

    def _segment(self, x0: int, y0: int, x1: int, y1: int, colour: int) -> None:
        """Bresenham's line algorithm, plotting one pixel per step."""
        height, width = self.height, self.width
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        step_x = 1 if x0 < x1 else -1
        step_y = 1 if y0 < y1 else -1
        error = dx + dy
        while True:
            if 0 <= y0 < height and 0 <= x0 < width:
                self.pixels[y0][x0] = colour
            if x0 == x1 and y0 == y1:
                return
            doubled = 2 * error
            if doubled >= dy:
                error += dy
                x0 += step_x
            if doubled <= dx:
                error += dx
                y0 += step_y

    def polygon(self, points: list[tuple[float, float]], colour: int = 0) -> None:
        """Fill the polygon through ``points`` given as ``(x, y)``.

        Scanline fill plus a stroked outline, so a thin triangle stays connected.
        """
        height, width = self.height, self.width
        ys = [y for _, y in points]
        for row in range(max(0, int(min(ys))), min(height, int(max(ys)) + 2)):
            centre = row + 0.5
            crossings = []
            for (x0, y0), (x1, y1) in itertools.pairwise([*points, points[0]]):
                if (y0 > centre) != (y1 > centre):
                    crossings.append(x0 + (centre - y0) / (y1 - y0) * (x1 - x0))
            crossings.sort()
            for left, right in zip(crossings[::2], crossings[1::2], strict=False):
                start = max(0, round(left))
                stop = min(width, round(right) + 1)
                if stop > start:
                    self.pixels[row][start:stop] = bytes([colour]) * (stop - start)
        self.line([*points, points[0]], colour)


def _tip(unit: int) -> int:
    """Pixels the arrowhead reaches from its centre."""
    return round(unit * 0.35)


def _arrowhead(
    draw: Canvas,
    y: float,
    x: float,
    heading: tuple[int, int],
    unit: int = _UNIT,
) -> None:
    """Draw the filled triangular cursor marker at (y, x), pointing ``heading``."""
    hy, hx = heading
    ly, lx = _turn_left(heading)
    size = unit * 0.35
    back = size * 0.6
    tip = (x + hx * size, y + hy * size)
    base_l = (x - hx * back + lx * back, y - hy * back + ly * back)
    base_r = (x - hx * back - lx * back, y - hy * back - ly * back)
    draw.polygon([tip, base_l, base_r], colour=0)


@dataclass(frozen=True, slots=True)
class CanvasPlan:
    """A checked layout with its area before pixel allocation."""

    draw: Callable[[], Canvas]
    width: int
    height: int

    @property
    def area(self) -> int:
        """Number of pixels in the planned canvas."""
        return self.width * self.height

    def __call__(self) -> Canvas:
        """Rasterize the checked strokes."""
        return self.draw()


def stroke_plan(
    box: tuple[int, int, int, int],
    strokes: Callable[[], Iterable[list[Point]]],
    unit: int,
) -> CanvasPlan:
    """Plan ``strokes`` within ``box``, the arrowhead facing down at (0, 0)."""
    tip = _tip(unit)
    top = _MARGIN - min(-tip, box[0])
    left = _MARGIN - min(-tip, box[2])
    height = max(tip, box[1]) + top + _MARGIN + 1
    width = max(tip, box[3]) + left + _MARGIN + 1

    def rasterize() -> Canvas:
        canvas = Canvas(width, height)
        for stroke in strokes():
            canvas.line([(x + left, y + top) for y, x in stroke])
        _arrowhead(canvas, top, left, (1, 0), unit)
        return canvas

    return CanvasPlan(rasterize, width, height)


def _check_unit(unit: int) -> None:
    """Require integer half-units and a cursor large enough for extraction."""
    if isinstance(unit, bool) or not isinstance(unit, int) or unit < 8 or unit % 2:
        raise ValueError("Line unit must be an even integer of at least 8 pixels")
