"""Vertical bar Boolean generator: a table on the tape, read at a weighted offset.

A read takes two rows.  The table's complement is written one cell an index,
the index 0 cell last, parking the pointer just above it: the start turns onto
row 1, whose right end writes them leftward, on into the detours, which are laid
out turned 180 degrees.  Each input with
weight ``w`` then writes its bit and tests it; a 1 turns into the other
row, which runs back, moves the pointer ``w`` cells down, and turns back
just before the test, now reading 0.  The pointer ends one cell
above its table cell, so the scratch it wrote never covers the cell read.

The corner (:mod:`.corner`) reads the complement and turns it into the answer in
one of two loops, which keep the pointer still.  Every cell is written before it
is read, so the answers do not depend on the tape's unstated starting value.

The dump at the repeat is the whole configuration, and an answer's is one text at
every table and n: the corner is the same two rows at the grid's top left in every
program, and every tape cell but the answer's ends 0.  Before the last read a fixed
sweep (:func:`_sweep`) clears the cells on both sides of the one read and comes
back, as far as the table reaches, three characters a cell.  Its two
candidates, each route drawn with both: the detours clear the cells they pass
(``0<`` for ``<``), so the sweep need clear only the cells not yet passed; or
they move as before and the sweep clears both sides.  The walk clears each mark
and input it leaves.

The weights are those of a sum of either sign that decides the table (n=12
majority 284 cells, 2026-12-26).  A long table is read in pages: inputs pick the
one page, which writes its rows, and the other detours are packed into bands the
grid's width (:func:`_banded`; n=8 random 1,168 -> 952 cells, 2026-12-26).  From
seven inputs a page of 32 rows can be one grid row, climbed by one of two stems
that step on each other's rows (:func:`_rowpages`; n=8 random 952 -> 840 cells,
n=9 1,496 -> 1,400, 2026-12-29).

A walk's state is a row of the grid (:mod:`.walk`; n=12 two adjacent ones
700 cells).

Size:
    O(T) cells: 180 at n=4 parity, 4,200 at n=10 random 1847; n=4 parity: 181 chars.
"""

from collections.abc import Callable, Sequence
from functools import cache, lru_cache
from typing import NamedTuple

from esolangs.generation.grid import grid_rank
from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.projection import (
    read_at,
    readings,
    signed_sum,
)
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import (
    InputSlot,
    TemplateLayout,
    TemplateToken,
    layout_fragments,
)
from esolangs.generation.token_balance import rendered_side
from esolangs.languages.vertical_bar.corner import CORNER, CORNER_LOW
from esolangs.languages.vertical_bar.descriptor import PAIR
from esolangs.languages.vertical_bar.walk import grid_walk

_INPUT = InputSlot(1, PAIR)
_COMPLEMENT = str.maketrans("01", "10")


def _layouts(truth_table: str) -> list[TemplateLayout]:
    """Draw the table by every route that reads it."""
    n = _validate_truth_table(truth_table)
    drawn: list[TemplateLayout] = []
    for used in readings(truth_table, n):
        table = read_at(truth_table, used, n)
        # The row number always decides the table; a sum may with fewer outputs.
        sums = [([1 << i for i in reversed(range(len(used)))], table)]
        if (summed := signed_sum(table, len(used))) is not None:
            sums.append((list(summed.weights), summed.outputs))
        for signed, outputs in sums:
            weights = [0] * n
            for i, weight in zip(used, signed, strict=True):
                weights[i] = weight
            drawn.extend(
                _drawn(weights, outputs, clear=clear) for clear in (True, False)
            )
        drawn.extend(
            layout
            for route in (_banded, _rowpages)
            for clear in (True, False)
            if (layout := route(table, used, n, clear=clear)) is not None
        )
        if (walk := grid_walk(table, used, n, _INPUT)) is not None:
            drawn.append(layout_fragments(walk))
    return drawn


def _layout(truth_table: str) -> TemplateLayout:
    """Return the layout that covers the least area."""
    return min(_layouts(truth_table), key=lambda layout: grid_rank(layout.source))


#: Top-row code and, under it, its row-0 columns.
type _Part = tuple[list[TemplateToken], list[str]]


def _detour(test: TemplateToken, body: str) -> _Part:
    """Test ``test``'s cell and, on a 1, run ``body`` in the other row.

    ``body`` is any code of odd length, free of turns, that ends ``0``,
    ``>1``: the return path steps back onto the 0 and passes the test.
    """
    pad = "><" * ((len(body) - 1) // 2)
    return [test, ">0?<" + pad + "?"], ["   ?" + body[::-1] + "?"]


def _reads(weights: Sequence[int], *, clear: bool = True) -> _Part:
    """Read the inputs, the last first: rotated, the slots read left to right.

    Where ``clear``, each move clears the cell it leaves, and the next input's
    ``>0`` the 1 above the last landing: only the last detour leaves a 1.
    """
    top: list[TemplateToken] = []
    bottom = []
    for weight in reversed(weights):
        if not weight:
            # An ignored input's write is overwritten; the 0 keeps slots apart.
            top += [_INPUT, "0"]
            bottom.append("  ")
            continue
        # Down ``weight``, clear the landing cell, and set the one above for
        # the two turns back.  An odd body gets a ``?`` that reads the cleared
        # cell.  A negative weight goes up on a 1, then down either way.  With
        # ``clear`` each cell passed is cleared, the body is odd as it stands,
        # and a negative weight's way down first clears the 1 its body set.
        span = abs(weight)
        if clear:
            body = ("0" + "<>"[weight < 0]) * span + "0>1"
        else:
            body = "<>"[weight < 0] * span + "0" + "?" * (span % 2) + ">1"
        over, under = _detour(_INPUT, body)
        top += over
        bottom += under
        if weight < 0:
            top.append((">0<" + "0<" * span) if clear else "<" * span)
            bottom.append(" " * (len(top[-1])))
    return top, bottom


def _writes(table: str) -> str:
    """Write ``table``'s complement: entry i ends i + 1 cells below the pointer."""
    return ">".join(table[::-1].translate(_COMPLEMENT)) + ">"


def _sweep(below: int, above: int, kept: int = 1) -> str:
    """Clear around the cells read, and come back to the pointer.

    The pointer's cell and the ``above`` over it, and the ``below`` under the
    ``kept`` beneath it: those, the ones read, stay.
    """
    return (
        "0"
        + ">0" * above
        + "<" * above
        + "<" * (kept + 1)
        + "0<" * below
        + ">" * (below + kept + 1)
    )


def _drawn(weights: Sequence[int], table: str, *, clear: bool = True) -> TemplateLayout:
    """Write ``table`` ahead of a detour an input, and read the cell they reach.

    The table lies on cells 0 to T - 1 and the cell read on one of them; the
    sweep clears the T - 1 under it, and over it the one the last detour set or,
    without ``clear``, every cell up to T + 1 and a negative weight's climb.
    """
    top, bottom = _reads(weights, clear=clear)
    writes = _writes(table)
    over = max([-w for w in weights if w < 0], default=0)
    sweep = _sweep(len(table) - 1, 1 if clear else len(table) + over)
    top.append(sweep)
    bottom.append(" " * len(sweep))
    # Row 1 runs leftward from the right end, where the start's 1 sends the counter:
    # the writes, the reversed detours, the sweep and the corner.
    path = [writes, *top, CORNER]
    low = " " * len(writes) + "".join(bottom) + CORNER_LOW
    rotated = (part[::-1] if isinstance(part, str) else part for part in path[::-1])
    return layout_fragments((low[:0:-1] + "1", "\n", *rotated))


def _text(part: _Part) -> tuple[str, str]:
    """Join a part's two rows, a slot being a ``$``."""
    top, bottom = part
    return "".join(p if isinstance(p, str) else "$" for p in top), "".join(bottom)


#: A detour: its place in the pages' read order, its top row and the one under it.
type _Item = tuple[int, str, str]

#: A band's turn down to the next, leftward over its row above; the last band's
#: goes down a lane, round the grid's bottom, to row 1 and the corner.
_BEND = ("1?", "??")


def _banded(
    table: str, used: Sequence[int], n: int, *, clear: bool = True
) -> TemplateLayout | None:
    """Write the one page the first inputs pick, the other detours in bands.

    Row 1 reads the first inputs into a strip, a stem climbs to the row pair of
    the page they pick, which writes its rows, and the pages leave up column
    stem + 1.  The other detours, each as long as its weight, are packed first
    fit into two-row bands the grid's width: band 1 runs right on rows 2 and 3,
    each later one left on the next pair, from the column the last turned down
    in.  The sweep follows the last detour, in pieces over more bands; it clears
    the page, on cells 0 to its size - 1, and the strip.  None where an input
    is ignored: the reading of every input draws it.
    """
    return _banded_table(table, n, clear=clear) if len(used) == n else None


@lru_cache(maxsize=256)
def _banded_table(table: str, n: int, *, clear: bool) -> TemplateLayout | None:
    """:func:`_banded` of a table that reads every input, kept for the next call.

    A table is drawn once at every width and balance, the same drawing each time.
    """
    best, area = None, 0
    # Square pages first: the smallest grid, whose area stops the other widths.
    for front in sorted(range(1, n - 1), key=lambda front: abs(2 * front - n)):
        pages = 1 << front
        size = len(table) >> front
        weights = [pages >> i for i in range(1, front + 1)]
        weights += [size >> i for i in range(1, n - front + 1)]
        detours = [
            (at, *_text(_reads([weight], clear=clear)))
            for at, weight in enumerate(weights)
        ]
        head, items = detours[:front], detours[front:]
        above = (1 if pages <= size else pages) if clear else max(size, pages)
        sweep = _sweep(size - 1, above)
        # Row 1 holds the corner, the lane's turn, the stem's, the head and the strip.
        row1 = len(CORNER) + 4 + sum(len(top) for _, top, _ in head) + 2 * pages
        least = max(size + 5, row1)
        # From here band 1 holds every detour, two bands are the fewest, and a wider
        # grid only grows.
        most = max(least, sum(len(top) for _, top, _ in items) + len(sweep) + 16)
        # A band holds less than the width, so the bands' rows hold every detour
        # twice over.
        laid = 2 * sum(len(top) for _, top, _ in items)
        for width in range(least, most + 1):
            # Two bands at least: no wider grid of these pages is smaller.
            if best and max(width * 6, laid + width * 2) + width * 2 * pages >= area:
                break
            bands = _bands(items, width)
            if bands is None or (best and width * (1 + len(bands) + pages) * 2 >= area):
                continue
            drawn = _band_grid(table, width, head, bands, sweep, area if best else None)
            if drawn and (best is None or grid_rank(drawn.source)[0] < area):
                best, area = drawn, grid_rank(drawn.source)[0]
    return best


def _bands(items: Sequence[_Item], width: int) -> list[list[_Item]] | None:
    """Pack ``items`` first fit, longest first, into the fewest bands that hold them.

    Band 1 holds ``width`` - 4 cells, band 2 as many and each later one a cell
    more, less a bend's 2.
    """
    ranked = sorted(items, key=lambda item: -len(item[1]))
    for many in range(2, len(items) + 2):
        ends = [0, *[len(_BEND[0])] * (many - 1)]
        rooms = [width - 4 - end for end in ends[:2]]
        rooms += [width - 3 - end for end in ends[2:]]
        if min(rooms) < 0:
            return None
        bands: list[list[_Item]] = [[] for _ in rooms]
        for item in ranked:
            for band, room in zip(bands, rooms, strict=True):
                if sum(len(top) for _, top, _ in band) + len(item[1]) <= room:
                    band.append(item)
                    break
            else:
                break
        else:
            return bands
    return None


@cache
def _on_read(sweep: str) -> frozenset[int]:
    """Return the lengths of ``sweep``'s prefixes that end on the cell read."""
    at, ends = 0, set()
    for length, char in enumerate(sweep, 1):
        at += (char == ">") - (char == "<")
        if at == -1:
            ends.add(length)
    return frozenset(ends)


def _run(
    laid: tuple[str, str],
    items: Sequence[tuple[object, str, str]],
    width: int,
    start: int,
    held: int,
) -> tuple[str, str]:
    """Lay ``items`` leftward after ``laid``, two rows from column ``start``.

    Column ``held`` stays blank: an item steps over it.  ``held`` -1 holds none.
    """
    path, under = list(laid[0]), list(laid[1])
    for _, top, low in items:
        for char, below in zip(top, low, strict=True):
            if (start - len(path)) % width == held:
                path.append(" ")
                under.append(" ")
            path.append(char)
            under.append(below)
    return "".join(path), "".join(under)


def _bent(laid: tuple[str, str], width: int, start: int, held: int) -> tuple[str, str]:
    """End ``laid`` in a bend that clears column ``held`` whole, with a margin."""
    path, under = laid
    pad = _bend_pad(len(path), width, start, held)
    return path + " " * pad + _BEND[0], under + " " * pad + _BEND[1]


def _bend_pad(length: int, width: int, start: int, held: int) -> int:
    """Return the blanks a bend after ``length`` cells needs to clear ``held``."""
    if not 0 <= held < width:
        return 0
    # The bend and its margin cover ``before`` + 1 cells left of the next one, and
    # one right of it.
    before = len(_BEND[0]) + 1
    if width <= before + 3:
        pad, margin = 0, range(-1, before + 1)
        while held in {(start - length - pad - at) % width for at in margin}:
            pad += 1
        return pad
    gap = (start - length - held) % width
    gap = -1 if gap == width - 1 else gap
    return gap + 2 if gap <= before else 0


def _built(
    band: tuple[str, str], added: Sequence[str], count: int, pad: int
) -> tuple[str, str]:
    """``band`` with the first ``count`` of ``added``, ``pad`` blanks and a bend."""
    path, under = band
    path += "".join(added[:count]) + " " * pad + _BEND[0]
    return path, under + " " * (count + pad) + _BEND[1]


class _Laid(NamedTuple):
    """Bands laid leftward: each one's start column and two rows, and the lane.

    ``rest`` runs on row 1 from the lane to the corner: what the sweep has left.
    """

    rows: list[tuple[int, str, str]]
    lane: int
    rest: str


def _lay(
    bands: Sequence[Sequence[tuple[object, str, str]]],
    sweep: str,
    width: int,
    start: int,
    held: tuple[int, int],
    lanes: Sequence[int],
    landing: str = "",
    *,
    turned: bool = False,
) -> _Laid | None:
    """Lay ``bands`` and the sweep after them, each band from where the last bent.

    ``held`` is the column the first band keeps blank, and the later ones'.  The
    last bend's 1 is on a lane, which goes down to row 1; what the sweep has left
    must fit there, after ``landing``.  A piece after a bend starts with a ``0``,
    clearing the bend's 1, and no piece ends with the pointer on the cell read, one
    below where the sweep starts.  ``turned`` turns the sweep, as the page routes
    turn their detours, and steps back above the cell read.
    """
    on_read = _on_read(sweep)
    after = ">>" if turned else ""
    shown = sweep.translate(_TURNED) if turned else sweep
    open_lanes = frozenset(lanes)
    rows: list[tuple[int, str, str]] = []
    done, prefix, at = 0, "", 0

    while True:
        items = bands[at] if at < len(bands) else ()
        column = held[at > 0]
        limit = width - (3 if at == 0 else 1)
        band = _run(("", ""), items, width, start, column)
        if at < len(bands) - 1:
            path, under = _bent(band, width, start, column)
            if len(path) > limit:
                return None
        else:
            # Each take adds one character to the band, then tries the bend: the
            # band's text is kept as its length and the characters added, and
            # built only for the take that is kept.
            added: list[str] = []
            length = len(band[0])
            fits = None
            chars = [prefix, *shown[done:].ljust(width)[: width - 1]]
            fixed, corner = len(landing) + len(after), len(CORNER) + 1
            for take, char in enumerate(chars):
                if char:
                    if (start - length) % width == column:
                        added.append(" ")
                        length += 1
                    added.append(char)
                    length += 1
                spent = done + take
                if spent in on_read:
                    continue
                pad = _bend_pad(length, width, start, column)
                if length + pad + len(_BEND[0]) > limit:
                    break
                lane = (start - length - pad) % width
                rest = fixed + max(len(sweep) - spent, 0)
                if lane in open_lanes and rest <= lane - corner:
                    rows.append((start, *_built(band, added, len(added), pad)))
                    return _Laid(rows, lane, landing + shown[spent:] + after)
                if spent < len(sweep):
                    fits = take, len(added), pad
            if fits is None or (not fits[0] and not items):
                return None
            take, count, pad = fits
            path, under = _built(band, added, count, pad)
            done += take
            prefix = "0"
        rows.append((start, path, under))
        start = (start - len(path) + 1) % width
        at += 1


def _put_corner(put: Callable[..., None], width: int) -> None:
    """Draw the corner on rows 0 and 1, and the 1 the counter starts on."""
    put(1, len(CORNER) - 1, CORNER, -1)
    put(0, len(CORNER) - 1, CORNER_LOW, -1)
    put(0, width - 1, "1")


def _band_grid(
    table: str,
    width: int,
    head: Sequence[_Item],
    bands: Sequence[Sequence[_Item]],
    sweep: str,
    bound: int | None = None,
) -> TemplateLayout | None:
    """Draw the pages and bands ``width`` wide, or None where a band would not fit.

    None too where the grid would cover ``bound`` cells or more.
    """
    pages = 1 << len(head)
    size = len(table) // pages
    strip = _writes("1" * (pages - 1) + "0")
    head_top = "".join(top for _, top, _ in head)
    stem = width - len(strip) - len(head_top) - 2
    up = stem + 1
    first, *others = bands
    # A lane's column is blank in the pages and right of the corner.
    lanes = [
        lane
        for lane in range(len(CORNER) + 1, stem)
        if (lane - stem) % width > size + 3
    ]
    laid = _lay(others, sweep, width, stem - 1, (-1, up), lanes)
    if laid is None:
        return None
    height = 2 * (2 + len(laid.rows) + pages)
    if bound is not None and width * height >= bound:
        return None
    grid = [[" "] * width for _ in range(height)]
    #: Each slot's row, column and place in the read order.
    slots: list[tuple[int, int, int]] = []

    def put(
        row: int, column: int, text: str, step: int = 1, at: Sequence[_Item] = ()
    ) -> None:
        places = (place for place, *_ in at)
        for offset, char in enumerate(text):
            cell = (column + step * offset) % width
            if char == "$":
                slots.append((row, cell, next(places)))
            if char != " ":
                grid[row][cell] = char

    # Row 1 from the right end, where the start's 1 turns the counter: the strip,
    # the head and the climb's turn; the corner is at the left.
    _put_corner(put, width)
    put(1, -1, strip + head_top + "1?", -1, head)
    put(0, -1 - len(strip), "".join(low for *_, low in head), -1)
    put(3, up, "1")
    put(2, up, "?" + "".join(top for _, top, _ in first), 1, first)
    put(3, up + 1, "".join(low for *_, low in first))
    put(2, stem - 1, "1?")
    for at, (start, path, under) in enumerate(laid.rows, 1):
        # The turn down of the band above lands on a ``?`` over this one's start;
        # every band after the first that heads left steps over column ``up``.
        put(2 * at + 3, start + 1, "?")
        put(2 * at + 3, start, path, -1, others[at - 1] if at <= len(others) else ())
        put(2 * at + 2, start, under, -1)
    put(1, laid.lane, "?0" + laid.rest, -1)
    if any(grid[row][up] != " " for row in range(4, 2 * len(laid.rows) + 4)):
        return None
    # Slot k of the template is input k: the inputs take the read order's places
    # in the order the grid's rows read them.
    places = [place for *_, place in sorted(slots)]
    rows = read_at(
        table, sorted(range(len(places)), key=places.__getitem__), len(places)
    )
    for page in range(pages):
        # The fewest steps down the strip are the most to its 1.
        begin = len(rows) - (page + 1) * size
        writes = _writes(rows[begin : begin + size])
        low = height - 1 - 2 * page
        put(low - 1, stem, "?0" + writes[:size] + "1?")
        put(low, stem + size + 3, "?" + writes[size:] + "1?<", -1)
    lead, *rest = "\n".join(
        ["".join(grid[0]), *("".join(row).rstrip() for row in grid[1:])]
    ).split("$")
    return layout_fragments(
        (lead, *(token for text in rest for token in (_INPUT, text)))
    )


#: Detour code turned to read cells above the pointer, as the pages turn it.
_TURNED = str.maketrans("<>", "><")


def _rowpages(
    table: str, used: Sequence[int], n: int, *, clear: bool = True
) -> TemplateLayout | None:
    """Write the one page of 32 rows the head's inputs pick, one grid row a page.

    As :func:`_banded`, a strip and the next inputs pick a page, but each page
    is a single row 70 wide, and its rows alternate two kinds, each climbed by a
    stem of its own: one input picks the stem, and a kind's every other cell, a
    ``<``, is the other stem's step.  A page writes its cells downward, so the
    detours after it are turned.  Each kind leaves down one column, through a
    ``0`` on the other kind's rows; the two columns meet on row 1, run a band
    left between the strip and the stems, and one on rows 2 and 3, and further
    bands over the pages take what does not fit, then the turned sweep, which
    clears the page on cells 0 to -31 and the strip.  An ignored input's slot is
    a write the next one overwrites, put where its rank falls in the grid's
    row-major order.  None below seven inputs read, where the pages are not 32
    rows.
    """
    m = len(used)
    if m < 7:
        return None
    front = m - 5
    half = 1 << front - 1
    reads: list[_RowItem] = [
        (("strip", w), *_text(_reads([w], clear=clear)))
        for w in (half >> i for i in range(1, front))
    ]
    items: list[_RowItem] = []
    for w in (16, 8, 4, 2, 1):
        top, low = _text(_reads([w], clear=clear))
        items.append((("page", w), top.translate(_TURNED), low.translate(_TURNED)))
    ignored = [i for i in range(n) if i not in used]
    # The first inputs' slots, where ignored, go on the lane's landing, left of all
    # others.  The rest go where their ranks fall, which the head's width moves: lay
    # it again until the head stays the same.
    first = sum(at == i for at, i in enumerate(ignored))
    ranks = [i - first for i in ignored[first:]]
    head = reads
    for _ in range(len(ignored) + 2):
        found = _rowpage_bands(head, items, half, len(_IGNORED[1]) * len(ranks))
        if found is None:
            return None
        b, width, packed = found
        placed = _place_ignored(reads, packed, ranks, half)
        if placed is None:
            return None
        if placed[0] == head:
            break
        head = placed[0]
    else:
        return None
    packed = placed[1]
    head_top = "".join(top for _, top, _ in head)
    a = b + 2
    # The page lies on cells 0 to -31 and the strip on 0 to half - 1, read
    # from -31 to 0; the turned sweep clears below and above the cell read.
    sweep = _sweep(half + 32, 1 if clear else 32)
    # The columns the pages leave blank, right of the corner.
    lanes = range(len(CORNER) + 1, b - 3)[-(width - _ROW_WIDTH) - 1 :]
    landing = _IGNORED[1] * first
    laid = _lay(packed, sweep, width, b - 4, (-1, -1), lanes, landing, turned=True)
    if laid is None:
        return None
    height = 2 * (1 + len(laid.rows)) + 2 * half
    grid = [[" "] * width for _ in range(height)]
    slots: list[tuple[int, int, tuple[str, int]]] = []

    def put(
        row: int,
        column: int,
        text: str,
        step: int = 1,
        at: Sequence[tuple[str, int] | None] = (),
    ) -> None:
        # A sweep's piece has no slot.
        roles = (role for role in at if role is not None)
        for offset, char in enumerate(text):
            cell = (column + step * offset) % width
            if char == "$":
                slots.append((row, cell, next(roles)))
            if char != " ":
                grid[row][cell] = char

    strip = _writes("1" * (half - 1) + "0")
    # Row 1 from the right end: the strip, the head and the stem pick: a 1 climbs
    # at a; a 0 writes the 1 that turns it at b.
    _put_corner(put, width)
    put(1, -1, strip, -1)
    after = -1 - len(strip)
    put(1, after, head_top + "$?1?", -1, [*(role for role, *_ in head), ("stem", 0)])
    put(0, after, "".join(low for *_, low in head), -1)
    # B's stem steps first on row 0; the exits, a's at b - 1 and b's at b - 3, pass
    # rows 0 and 1 and turn left on row 3, where a's 0 passes b's turn.
    put(0, b, "<")
    put(2, b - 1, "1 1", -1)
    put(3, b - 1, "?0?", -1)
    for at, (start, path, under) in enumerate(laid.rows):
        if at:
            put(2 * at + 3, start + 1, "?")
        items_at = packed[at] if at < len(packed) else ()
        put(2 * at + 3, start, path, -1, [role for role, *_ in items_at])
        put(2 * at + 2, start, under, -1)
    put(1, laid.lane, "?0" + laid.rest, -1, [("none", 0)] * first)
    # Slot k of the template is input k, in the grid's row-major order.
    roles = [role for *_, role in sorted(slots)]
    if [at for at, (kind, _) in enumerate(roles) if kind == "none"] != ignored:
        return None
    read = [role for role in roles if role[0] != "none"]
    pages = [["0"] * 32 for _ in range(2 * half)]
    for at, answer in enumerate(table):
        steps = {"strip": 0, "stem": 0, "page": 0}
        for place, (kind, weight) in enumerate(read):
            steps[kind] += (at >> m - 1 - place & 1) * (weight or 1)
        # The strip's fewest steps are the most climbed; the last cell written
        # comes first.
        climbed = half - 1 - steps["strip"]
        pages[2 * climbed + steps["stem"]][31 - steps["page"]] = answer
    for page, line in enumerate(pages):
        data = "".join(f"{1 - int(cell)}<" for cell in line)
        # A rows end on the 0 that b's exit passes, and hold b's step past the
        # end; B rows hold the 0 that a's exit passes there.  Both leave the lanes.
        blank = " " * (width - _ROW_WIDTH + 1)
        if page % 2:
            put(height - 1 - page, a, "?" + data + blank + "01?<")
        else:
            put(height - 1 - page, b, "?" + data + " 1" + blank + "? 0")
    lead, *rest = "\n".join(
        ["".join(grid[0]), *("".join(row).rstrip() for row in grid[1:])]
    ).split("$")
    return layout_fragments(
        (lead, *(token for text in rest for token in (_INPUT, text)))
    )


#: The least width of :func:`_rowpages`: a page's row, and a column for the lane.
_ROW_WIDTH = 71
type _RowItem = tuple[tuple[str, int] | None, str, str]


def _rowpage_bands(
    head: Sequence[_RowItem], items: Sequence[_RowItem], half: int, spare: int
) -> tuple[int, int, list[list[_RowItem]]] | None:
    """Pack the page detours first fit into the bands, each with ``spare`` left over.

    Returns the B stem's column, the grid's width and the bands.
    """
    # The stems: a is the A kind's, b the B kind's, which has the bottom row.  The
    # lane, at b - 4, is right of the corner.
    taken = 2 * half + sum(len(top) for _, top, _ in head) + 4
    width = max(_ROW_WIDTH, taken + len(CORNER) + 5)
    b = width - taken

    def room(at: int) -> int:
        return width - (4 if at == 0 else 2) - len(_BEND[0]) - spare

    packed: list[list[_RowItem]] = [[], []]
    for item in sorted(items, key=lambda item: -len(item[1])):
        if len(item[1]) > room(1):
            return None
        for at, band in enumerate(packed):
            if sum(len(top) for _, top, _ in band) + len(item[1]) <= room(at):
                band.append(item)
                break
        else:
            packed.append([item])
    return b, width, packed


#: An ignored input's slot: its write is overwritten, before the next write or
#: an end that writes first.
_IGNORED: _RowItem = (("none", 0), "$0", "  ")


def _place_ignored(
    strip: Sequence[_RowItem],
    packed: Sequence[Sequence[_RowItem]],
    ignored: list[int],
    half: int,
) -> tuple[list[_RowItem], list[list[_RowItem]]] | None:
    """Put a slot for each ignored input where its rank falls in row-major order.

    Each in turn takes the first place, in the head or a band, that gives it its
    rank and keeps the ones before; None where no place does.
    """
    head = list(strip)
    bands = [list(band) for band in packed]
    for done in range(len(ignored)):
        for line in (head, *bands):
            for e in range(len(line) + 1):
                line.insert(e, _IGNORED)
                order = _slot_order(head, bands, half)
                if [at for at, role in enumerate(order) if role[0] == "none"] == (
                    ignored[: done + 1]
                ):
                    break
                del line[e]
            else:
                continue
            break
        else:
            return None
    return head, bands


def _slot_order(
    head: Sequence[_RowItem], bands: Sequence[Sequence[_RowItem]], half: int
) -> list[tuple[str, int]]:
    """The roles of :func:`_rowpages`' slots in row-major order, as it lays them.

    Row 1 holds the head leftward from the strip, then the stem, and band k from 0
    is row 2k + 3: leftward from b - 4, a later one from where the last ended,
    round the row.
    """
    taken = 2 * half + sum(len(top) for _, top, _ in head) + 4
    width = max(_ROW_WIDTH, taken + len(CORNER) + 5)
    slots: list[tuple[int, int, tuple[str, int]]] = []

    def lay(row: int, start: int, line: Sequence[_RowItem]) -> int:
        offset = 0
        for role, top, _ in line:
            for char in top:
                if char == "$" and role is not None:
                    slots.append((row, (start - offset) % width, role))
                offset += 1
        return offset

    lay(1, width - 1 - 2 * half, [*head, (("stem", 0), "$", " ")])
    start = width - taken - 4
    for at, band in enumerate(bands):
        path = lay(2 * at + 3, start, band) + len(_BEND[0])
        start = (start - path + 1) % width
    return [role for *_, role in sorted(slots)]


def vertical_bar(truth_table: str) -> str:
    """Return the program with every input 0 (the template's zero fill)."""
    return _layout(truth_table).source.replace("$", PAIR[0])


def vertical_bar_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)


def vertical_bar_balance_request(request: BalanceRequest) -> TemplateLayout:
    """The squarest of the layouts, the shortest of those as square."""

    def score(layout: TemplateLayout) -> tuple[int, int]:
        rows = layout.source.split("\n")
        return rendered_side(max(map(len, rows)), len(rows)), len(layout.source)

    return min([request.template_source(), *_layouts(request.table)], key=score)
