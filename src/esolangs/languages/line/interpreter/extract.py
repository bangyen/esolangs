"""Extract a Line program from a rendered PNG.

Counterpart to :mod:`render`; every segment is one of 8 directions.
This module loads and normalizes an image to a 1px-stroke mask
(:func:`load_binary`, :func:`crop_to_content`, :func:`normalize_scale`),
finds the arrowhead (:func:`find_cursor`), classifies each walked
stroke's kinks (:func:`classify_ops`) and checks the walk covered the
ink (:func:`coverage_gap`).  The walk itself is :mod:`lattice`'s
star-probe: a 4-way crossing is not a local per-pixel question.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from itertools import pairwise
from math import gcd

from esolangs.raster import png
from esolangs.runtime._validate import check_scale
from esolangs.runtime.source_hints import syntax_error

from . import lattice
from . import mask as mask_module
from .lattice import _DIRS, _ink, flatten
from .mask import Mask


def load_binary(path: str) -> Mask:
    """Load a PNG as a boolean ink mask (True = black/foreground).

    Thresholded at mid-grey.  PNG only; another format is refused with a
    message saying to convert it.
    """
    with open(path, "rb") as handle:
        data = handle.read()
    if data[:3] == b"\xff\xd8\xff":
        raise syntax_error(
            f"{path} is a JPEG; Line drawings must be PNG. JPEG is lossy and "
            "its block quantization erases pixels out of 1px strokes -- "
            "convert with e.g. `sips -s format png in.jpg --out out.png`, "
            "and see render()'s `scale` for drawings that must survive a "
            "lossy pipeline.",
            "export the drawing as a lossless PNG with connected dark strokes",
        )
    try:
        grey = png.read_grey(data)
    except Exception as exc:
        # Wrap the bare ``zlib.error``/``struct.error`` ``read_grey`` raises
        # on bad input in a syntax error with a hint.
        raise syntax_error(
            f"cannot read {path}: {exc}",
            "check that the path points to a readable PNG drawing",
        ) from exc
    return mask_module.from_grey(grey)


def crop_to_content(mask: Mask, margin: int = 2) -> Mask:
    """Crop ``mask`` to its ink's bounding box.

    ``margin`` blank pixels stay on every side so :func:`find_cursor`'s
    erosion sees real background.  One pass over row bitmasks
    (:meth:`mask.Mask.bounds`); nothing downstream reads absolute
    positions.  Raises :class:`ValueError` on a blank mask.
    """
    bounds = mask.bounds()
    if bounds is None:
        raise syntax_error(
            "image contains no ink",
            (
                "draw dark connected paths and one filled arrowhead cursor "
                "on a light background"
            ),
        )
    y0, x0, y1, x1 = bounds
    height, width = mask.shape
    top, bottom = max(0, y0 - margin), min(height, y1 + 1 + margin)
    left, right = max(0, x0 - margin), min(width, x1 + 1 + margin)
    return mask.crop(top, left, bottom - top, right - left)


def detect_scale(mask: Mask) -> int:
    """Return the largest uniform grid anchored to the ink's top-left."""
    bounds = mask.bounds()
    if bounds is None:
        return 1
    top, left, bottom, right = bounds
    scale = gcd(bottom - top + 1, right - left + 1)
    previous = mask.rows[top] >> left
    for y in range(top, bottom + 1):
        row = mask.rows[y] >> left
        if row != previous:
            scale = gcd(scale, y - top)
        previous = row
        x = 0
        while row:
            blank = (row & -row).bit_length() - 1
            row >>= blank
            x += blank
            scale = gcd(scale, x)
            ink = (row ^ (row + 1)).bit_length() - 1
            x += ink
            row >>= ink
            scale = gcd(scale, x)
            if scale == 1:
                return 1
    return scale


def _blocks_uniform(rows: list[int], k: int) -> bool:
    """Whether every ``k`` x ``k`` block of ``rows`` is all ink or all blank.

    Each group of ``k`` rows collapses to "any set" and "all set" per column
    with two row-wide ops; the columns are uniform iff those agree, and the
    blocks iff the row equals its block-leading bits spread ``k`` wide.  Every
    test is a whole-row integer op, so the cost is per row, not per block.
    """
    if k == 1:
        return True
    if len(rows) < k:
        # Only a partial group, which cannot be a block, so it must be blank;
        # k may also be far too large to build the masks below.
        return not any(rows)
    block = (1 << k) - 1
    width = max(rows, default=0).bit_length()
    blocks = -(-width // k)
    # Bits 0, k, 2k, ...: the repunit (2^(k*blocks) - 1) / (2^k - 1).
    leads = ((1 << (k * blocks)) - 1) // block
    for y0 in range(0, len(rows), k):
        group = rows[y0 : y0 + k]
        any_set = 0
        all_set = -1
        for row in group:
            any_set |= row
            all_set &= row
        if len(group) < k:
            # A partial bottom group cannot be a block, so it must be blank.
            if any_set:
                return False
            continue
        # Leading bits are k apart, so multiplying by ``block`` cannot carry.
        if any_set != all_set or any_set != (any_set & leads) * block:
            return False
    return True


def normalize_scale(mask: Mask, scale: int | None = None) -> Mask:
    """Downscale ``mask`` to 1px-wide strokes if it was rendered larger.

    One pixel per block of the :func:`detect_scale` grid, recovering the
    exact original for a nearest-neighbour upscale.  The grid is anchored
    to the first ink pixel, since the crop's origin is not aligned to the
    stroke width.
    """
    bounds = mask.bounds()
    if bounds is None:
        return mask
    top, left, _, _ = bounds
    if scale is None:
        scale = detect_scale(mask)
    else:
        check_scale(scale)
        if not _blocks_uniform([row >> left for row in mask.rows[top:]], scale):
            raise syntax_error(
                "scale requires uniform Line pixel squares",
                "use a uniform integer scale when enlarging the drawing",
            )
    if scale <= 1:
        return mask
    # One pixel per block, anchored to the first ink pixel (see
    # detect_scale); every block is uniform, so which pixel does not matter.
    return mask.subsample(scale, top % scale, left % scale)


def _ink_neighbor_count(mask: Mask, y: int, x: int) -> int:
    """How many of (y, x)'s 8 neighbors are ink.

    A stroke interior has exactly 2, a fork a third.
    """
    return sum(
        _ink(mask, y + dy, x + dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx
    )


def _thick_regions(thick: Mask) -> list[Mask]:
    """Return the 8-connected components of ``thick``, largest first."""
    h, w = thick.shape
    seen = Mask(h, w)
    components: list[list[tuple[int, int]]] = []
    for sy, sx in thick.nonzero():
        if seen[sy, sx]:
            continue
        component = []
        frontier = [(sy, sx)]
        seen[sy, sx] = True
        while frontier:
            y, x = frontier.pop()
            component.append((y, x))
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    ny, nx = y + dy, x + dx
                    if _ink(thick, ny, nx) and not seen[ny, nx]:
                        seen[ny, nx] = True
                        frontier.append((ny, nx))
        components.append(component)
    regions = []
    for component in sorted(components, key=len, reverse=True):
        region = Mask(h, w)
        for y, x in component:
            region[y, x] = True
        regions.append(region)
    return regions


@dataclass
class Cursor:
    """The arrowhead's location and blob, isolated from a mask."""

    y: float
    x: float
    blob: Mask  # boolean mask, same shape as the source image


# Ink neighbours in the 3x3 that make a pixel arrowhead body rather than
# path: a stroke interior has exactly 2, the triangle's outline 3+.
_BLOB_NEIGHBOR_MIN = 3

# Deliberate gap between walked pixels and source ink: 2 arrowhead-tip
# corners the blob growth falls a pixel short of (see find_cursor).
_ARROWHEAD_TIP_GAP = 2

# Fraction of its bbox a real arrowhead fills: deliberately wide, to
# reject non-triangles -- a solid square is 1.0, a crossing-stroke sliver
# well under 0.25.  Multiple blobs inside the range are ambiguous.
_FILL_RATIO_RANGE = (0.25, 0.75)


def _fill_ratio(blob: Mask) -> float:
    """Fraction of ``blob``'s own bounding box that is filled."""
    bounds = blob.bounds()
    if bounds is None:
        return 0.0
    top, left, bottom, right = bounds
    return blob.sum() / ((bottom - top + 1) * (right - left + 1))


def _cursor_candidate(mask: Mask, core: Mask) -> Cursor:
    """Grow one eroded component into its full blob and locate its centre."""
    core_pixels = list(core.nonzero())
    cy = sum(y for y, _ in core_pixels) / len(core_pixels)
    cx = sum(x for _, x in core_pixels) / len(core_pixels)

    h, w = mask.shape
    visited = set(core_pixels)
    frontier = list(visited)
    while frontier:
        y, x = frontier.pop()
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dy == 0 and dx == 0:
                    continue
                ny, nx = y + dy, x + dx
                if (ny, nx) in visited:
                    continue
                if (
                    _ink(mask, ny, nx)
                    and _ink_neighbor_count(mask, ny, nx) >= _BLOB_NEIGHBOR_MIN
                ):
                    visited.add((ny, nx))
                    frontier.append((ny, nx))

    blob = Mask(h, w)
    for y, x in visited:
        blob[y, x] = True
    return Cursor(float(cy), float(cx), blob)


def find_cursor(mask: Mask) -> Cursor:
    """Isolate the whole arrowhead shape via erosion + growth.

    The arrowhead is the only multi-pixel-thick region, so :meth:`Mask.erode`
    finds its interior (the largest, so a stray artifact is not taken for the
    cursor).  ``blob`` grows outward from it, admitting a pixel only while it
    is itself blob-like (``_BLOB_NEIGHBOR_MIN``): a plain flood fill would
    swallow the drawing where the tip touches the path, a fixed radius would
    leave the 1px outline and the tips behind.  Exactly one arrowhead-shaped
    blob is required: none raises the shape error, two or more the ambiguity
    error.
    """
    thick = mask.erode()
    if not thick.any():
        raise syntax_error(
            "no cursor (thick/filled region) found in image",
            "add one filled arrowhead cursor touching the path",
        )
    candidates = [_cursor_candidate(mask, core) for core in _thick_regions(thick)]
    low, high = _FILL_RATIO_RANGE
    plausible = [c for c in candidates if low <= _fill_ratio(c.blob) <= high]
    if len(plausible) > 1:
        raise syntax_error(
            f"ambiguous cursor: found {len(plausible)} arrowhead-shaped regions",
            "keep exactly one filled arrowhead cursor",
        )
    if plausible:
        return plausible[0]
    ratio = _fill_ratio(candidates[0].blob)
    raise syntax_error(
        f"largest thick region does not look like an arrowhead "
        f"(fill ratio {ratio:.2f}, expected {low:.2f}-{high:.2f})",
        "draw the cursor as a filled arrowhead at the path entry",
    )


def extract_tree(
    mask: Mask,
    cursor: Cursor,
    *,
    unit: int = lattice.UNIT,
) -> lattice.Stroke:
    """Walk a Line image's full path tree from the cursor.

    The start heading is the one pointing from the cursor toward the path.
    Delegates to :func:`lattice.walk_tree`.
    """
    stripped = mask & ~cursor.blob
    fcy, fcx = cursor.y, cursor.x
    cy, cx = round(fcy), round(fcx)
    height, width = stripped.shape
    rows = stripped.rows
    max_r = max(cy, height - 1 - cy, cx, width - 1 - cx)
    skipped: set[tuple[int, int]] = set()
    best_d2: float | None = None
    nearest: tuple[int, int] | None = None

    def _check(y: int, x: int) -> None:
        nonlocal best_d2, nearest
        if (y, x) in skipped:
            return
        d2 = (y - fcy) ** 2 + (x - fcx) ** 2
        if best_d2 is not None and d2 >= best_d2:
            return
        component = {(y, x)}
        frontier = [(y, x)]
        while frontier and len(component) <= _ARROWHEAD_TIP_GAP:
            py, px = frontier.pop()
            for dy, dx in _DIRS:
                point = py + dy, px + dx
                if point not in component and stripped.ink(*point):
                    component.add(point)
                    frontier.append(point)
        if len(component) > _ARROWHEAD_TIP_GAP:
            best_d2 = d2
            nearest = (y, x)
        else:
            skipped.update(component)

    for r in range(max_r + 1):
        if best_d2 is not None and max(0, r - 1) ** 2 > best_d2:
            break
        y_lo = max(0, cy - r)
        y_hi = min(height - 1, cy + r)
        x_lo = max(0, cx - r)
        x_hi = min(width - 1, cx + r)
        x_mask = (1 << (x_hi - x_lo + 1)) - 1
        for y in range(y_lo, y_hi + 1):
            row = rows[y]
            if not row:
                continue
            if y == cy - r or y == cy + r:
                slice_bits = (row >> x_lo) & x_mask
                while slice_bits:
                    lsb = slice_bits & -slice_bits
                    _check(y, x_lo + lsb.bit_length() - 1)
                    slice_bits ^= lsb
            else:
                if cx - r >= 0 and stripped.ink(y, cx - r):
                    _check(y, cx - r)
                if cx + r < width and r > 0 and stripped.ink(y, cx + r):
                    _check(y, cx + r)

    if nearest is None:
        raise syntax_error(
            "no path pixels found outside the cursor blob",
            "connect a path extending beyond the cursor",
        )
    offset_y, offset_x = nearest[0] - cursor.y, nearest[1] - cursor.x
    start_heading = max(
        range(8),
        key=lambda index: (
            (offset_y * _DIRS[index][0] + offset_x * _DIRS[index][1])
            / (_DIRS[index][0] ** 2 + _DIRS[index][1] ** 2) ** 0.5
        ),
    )
    return lattice.walk_tree(stripped, nearest, start_heading, unit=unit)


def _direction_runs(vertices: list[lattice.Vertex]) -> list[tuple[int, int]]:
    """Convert walked ``vertices`` into ``(direction_index, pixel_length)`` pairs.

    One per leg, already maximal (:func:`lattice.walk_tree` never emits two
    consecutive vertices sharing a heading); ``length`` is the Chebyshev
    distance -- the pixel count :func:`lattice._walk_segment` advanced
    along that leg.
    """
    runs: list[tuple[int, int]] = []
    for v0, v1 in pairwise(vertices):
        if v0.heading is None:
            raise AssertionError("walker produced a vertex without a heading")
        length = max(abs(v1.y - v0.y), abs(v1.x - v0.x))
        runs.append((v0.heading, length))
    return runs


# Each opcode's kink as (relative_turn, unit_length) pairs (+1/-1 diagonal
# jog, +2/-2 sideways).  Mirrors layout.py's `_OPS` exactly.
# Unit length matters, not just sign: `i`'s middle run is 2 units, which is
# what separates it from `>` `>` back to back with no gap; both start
# `(+1, -2)`.  `+`/`-` are the only entries whose leg length is not fixed
# -- it is the repeat count (see :data:`DEFAULT_UNIT` and layout.py's
# `_op_segments`).
_FIXED_SIGNATURES: dict[tuple[tuple[int, int], ...], str] = {
    ((1, 1), (-2, 1)): ">",
    ((-1, 1), (2, 1)): "<",
    ((1, 1), (-2, 2), (1, 1)): "i",
    ((-2, 1), (1, 2), (-2, 1)): "o",
}
# Longest first, so a greedy scan tries the most specific template.
_FIXED_BY_LENGTH: list[tuple[tuple[tuple[int, int], ...], str]] = sorted(
    _FIXED_SIGNATURES.items(), key=lambda kv: -len(kv[0])
)

# Diagonal-run unit length in the renderer's `_UNIT` grid, doubling as
# `+`/`-`'s repeat count.  `normalize_scale` recovers stroke width, not
# grid unit, so `classify_ops` takes it as a parameter.
DEFAULT_UNIT = lattice.UNIT

# Rounding slack for a run's unit count: wide enough for the +-1px error
# scanned drawings show against the nominal unit, narrow enough that an
# off-grid run is a structural difference.
_UNIT_TOLERANCE = 0.15


@dataclass
class OpCall:
    """One classified opcode, plus where its kink sits in the walked stroke.

    ``index`` is the run the kink's first non-straight leg starts at.
    """

    op: str
    count: int
    index: int


def _round_units(length: int, unit: int) -> int | None:
    """Round a pixel run length to the nearest whole unit count, or ``None``.

    ``None`` is too far from a multiple to trust (:data:`_UNIT_TOLERANCE`);
    0 is a legitimate stray noise pixel.
    """
    units = length / unit
    nearest = round(units)
    if abs(units - nearest) > _UNIT_TOLERANCE:
        return None
    return nearest


def _only_noise_remains(runs: list[tuple[int, int]], start: int, unit: int) -> bool:
    """Whether every run from ``start`` onward is a 0-unit noise pixel.

    Tells a genuine last opcode from one followed only by noise, which
    ``index == len(runs) - 1`` cannot (a fixture ends in one stray pixel).
    """
    return all(_round_units(r_len, unit) == 0 for _, r_len in runs[start:])


def _relative_turn(direction: int, heading: int) -> int:
    """Signed turn from ``heading`` to ``direction``, in -4..3 eighth-turns."""
    return (direction - heading + 4) % 8 - 4


def _read_signature(
    runs: list[tuple[int, int]], start: int, heading: int, unit: int, legs: int
) -> tuple[list[tuple[int, int]], int] | None:
    """Read ``legs`` kink legs from ``runs[start:]`` as (turn, units) pairs.

    A noise run (0 units) can sit between two legs, so ``legs`` legs may
    take more than ``legs`` runs.  Returns the pairs plus the index just
    past the last leg, or ``None`` when a leg runs off the end, goes
    straight, or is off-unit.
    """
    candidate: list[tuple[int, int]] = []
    j = start
    for _ in range(legs):
        while j < len(runs) and _round_units(runs[j][1], unit) == 0:
            j += 1
        if j >= len(runs):
            return None
        k_idx, k_len = runs[j]
        k_turn = _relative_turn(k_idx, heading)
        if k_turn == 0:
            return None
        k_units = _round_units(k_len, unit)
        if k_units is None:
            return None
        candidate.append((k_turn, k_units))
        j += 1
    return candidate, j


def _match_fixed(
    runs: list[tuple[int, int]], start: int, heading: int, unit: int
) -> tuple[str, int] | None:
    """Match a fixed signature at ``runs[start]``, longest template first.

    Returns ``(op, next_index)``, or ``None`` when no template matches.
    """
    for signature, op in _FIXED_BY_LENGTH:
        read = _read_signature(runs, start, heading, unit, len(signature))
        if read is not None and tuple(read[0]) == signature:
            return op, read[1]
    return None


def classify_ops(
    vertices: list[lattice.Vertex], unit: int = DEFAULT_UNIT
) -> list[OpCall]:
    """Identify which opcodes' kinks appear along a walked stroke's ``vertices``.

    Scans :func:`_direction_runs` against a dynamic heading, matching
    ``(relative_turn, unit_length)`` against :data:`_FIXED_SIGNATURES`
    longest first, or a lone ``+``/``-`` leg of any length (its repeat
    count).  A 0-unit run is a noise pixel inside a kink and is skipped;
    an off-unit run is an ordinary corner and updates the heading rather
    than raising -- a branch arm's post-branch corner has exactly that
    shape.  Matching on units matters: two ``>`` back to back share ``i``'s
    ``(+1, -2)`` prefix.  One rejection: a match whose final leg is the
    path's literal last run, since a complete opcode ends with a straight
    run back to its heading; kept though :mod:`lattice` has no merge gap,
    as a property of an incomplete kink.
    """
    runs = _direction_runs(vertices)
    if not runs:
        return []

    # ``heading`` updates at ordinary corners, as layout.py's cursor does
    # between opcodes.  Only a run tested as a kink leg is unit-checked; a
    # run that rounds to 0 (noise) or matches no template updates heading.
    heading = runs[0][0]
    calls: list[OpCall] = []
    ends_at_last_run = False
    i = 0
    while i < len(runs):
        r_idx, r_len = runs[i]
        turn = _relative_turn(r_idx, heading)
        if turn == 0:
            i += 1
            continue
        units = _round_units(r_len, unit)
        if units == 0:
            # A stray noise pixel inside the kink.
            i += 1
            continue
        if units is None:
            # Off-unit turn: an ordinary corner, indistinguishable from a
            # malformed kink from here.
            heading = r_idx
            i += 1
            continue

        matched = _match_fixed(runs, i, heading, unit)
        if matched is not None:
            op, next_i = matched
            calls.append(OpCall(op, 1, i))
            ends_at_last_run = _only_noise_remains(runs, next_i, unit)
            i = next_i
            continue

        if turn in (1, -1):
            calls.append(OpCall("+" if turn == 1 else "-", units, i))
            ends_at_last_run = _only_noise_remains(runs, i + 1, unit)
            i += 1
            continue

        # Ordinary corner or continuation: adopt its direction as heading.
        heading = r_idx
        i += 1

    # A real opcode ends with a straight run back to its entry heading, so
    # a candidate whose last leg is the path's literal last run was a turn
    # cut off at a merge.  Only the last call can hit this.
    if calls and ends_at_last_run:
        calls.pop()
    return calls


def _walked(
    vertex_lists: list[list[lattice.Vertex]], mask: Mask
) -> Iterator[tuple[int, int]]:
    """Yield every walked vertex-to-vertex leg's real ink.

    Re-walks ``mask`` pixel by pixel along each heading (as
    :func:`lattice._walk_segment`) rather than assuming a straight line:
    :func:`lattice._snap` can land a vertex a pixel off, so a straight-line
    replay could stop one short.  Each leg's endpoint vertex is yielded too.
    """
    for vertices in vertex_lists:
        for v0, v1 in pairwise(vertices):
            if v0.heading is None:
                raise AssertionError("walker produced a vertex without a heading")
            dy, dx = _DIRS[v0.heading]
            py, px = v0.y, v0.x
            yield py, px
            while _ink(mask, py + dy, px + dx):
                py, px = py + dy, px + dx
                yield py, px
            yield v1.y, v1.x


def coverage_gap(mask: Mask, cursor: Cursor, stroke: lattice.Stroke) -> int:
    """How many source-image ink pixels ``stroke`` leaves unaccounted for.

    XOR of :func:`_walked` against the source, cursor blob excluded; a
    perfect extraction returns exactly :data:`_ARROWHEAD_TIP_GAP`.  Larger
    means ink was never walked: a severed 1px stroke stops the walker with
    no other symptom.
    """
    height, width = mask.shape
    row_len = (width + 7) >> 3
    drawn: list[bytearray | None] = [None] * height
    ink = mask.ink
    for vertices in flatten(stroke):
        for v0, v1 in pairwise(vertices):
            if v0.heading is None:
                raise AssertionError("walker produced a vertex without a heading")
            dy, dx = _DIRS[v0.heading]
            py, px = v0.y, v0.x
            if 0 <= py < height and 0 <= px < width:
                buf = drawn[py]
                if buf is None:
                    buf = drawn[py] = bytearray(row_len)
                buf[px >> 3] |= 1 << (px & 7)
            while ink(py + dy, px + dx):
                py, px = py + dy, px + dx
                buf = drawn[py]
                if buf is None:
                    buf = drawn[py] = bytearray(row_len)
                buf[px >> 3] |= 1 << (px & 7)
            vy, vx = v1.y, v1.x
            if 0 <= vy < height and 0 <= vx < width:
                buf = drawn[vy]
                if buf is None:
                    buf = drawn[vy] = bytearray(row_len)
                buf[vx >> 3] |= 1 << (vx & 7)
    full = (1 << width) - 1
    m_rows = mask.rows
    c_rows = cursor.blob.rows
    total = 0
    for y in range(height):
        ref = m_rows[y] & (~c_rows[y] & full)
        buf = drawn[y]
        if buf is None:
            total += ref.bit_count()
        else:
            total += (int.from_bytes(buf, "little") ^ ref).bit_count()
    return total


def extract_mask(
    mask: Mask, *, scale: int | None = None, unit: int = DEFAULT_UNIT
) -> lattice.Stroke:
    """Extract a program from ``mask`` with an explicit instruction unit.

    Crops to content, normalizes scale, isolates the cursor, and walks the
    path tree; raises when :func:`coverage_gap` finds unaccounted ink.
    """
    if isinstance(unit, bool) or not isinstance(unit, int) or unit < 1:
        raise ValueError("Line unit must be a positive integer")
    mask = crop_to_content(mask)
    mask = normalize_scale(mask, scale)
    cursor = find_cursor(mask)
    stroke = extract_tree(mask, cursor, unit=unit)
    gap = coverage_gap(mask, cursor, stroke)
    if gap > _ARROWHEAD_TIP_GAP:
        raise syntax_error(
            f"extraction left {gap} source pixels unaccounted for "
            f"(expected at most {_ARROWHEAD_TIP_GAP} for a clean drawing) "
            "-- the image may be corrupted, over-compressed, or otherwise "
            "not a clean drawing",
            (
                "redraw stray or disconnected pixels so every dark stroke "
                "belongs to the cursor or a connected path"
            ),
        )
    return stroke


def extract(path: str, *, unit: int = DEFAULT_UNIT) -> lattice.Stroke:
    """Load a Line image and walk its full path tree, cursor auto-detected.

    :func:`crop_to_content` and :func:`normalize_scale` run first, since
    cursor isolation assumes 1px strokes.  The tree is checked with
    :func:`coverage_gap`, raising :class:`ValueError` on unwalked ink.
    :func:`extract_tree` gives the best-effort tree.
    """
    return extract_mask(load_binary(path), unit=unit)


if __name__ == "__main__":
    import sys

    def _leg_pixels(vertices: list[lattice.Vertex]) -> int:
        return sum(
            max(abs(v1.y - v0.y), abs(v1.x - v0.x)) for v0, v1 in pairwise(vertices)
        )

    def _describe(stroke: lattice.Stroke, indent: str = "") -> None:
        ops = [c.op for c in classify_ops(stroke.vertices)]
        n = len(stroke.vertices)
        print(f"{indent}stroke: {n} vertices, end={stroke.end}, ops={ops}")
        if stroke.zero is not None:
            print(f"{indent}  zero ->")
            _describe(stroke.zero, indent + "    ")
        if stroke.nonzero is not None:
            print(f"{indent}  nonzero ->")
            _describe(stroke.nonzero, indent + "    ")

    result = extract(sys.argv[1])
    _describe(result)
    total = sum(_leg_pixels(vs) for vs in flatten(result))
    print(f"total walked: {total} px")
