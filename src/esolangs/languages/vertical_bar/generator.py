"""Vertical bar Boolean generator: a table on the tape, read at a weighted offset.

A read takes two rows.  The table's complement is written one cell an index,
the index 0 cell last, parking the pointer just above it: row 0 writes the first
half and turns down, and row 1 writes the rest leftward and wraps round into the
detours, which are laid out turned 180 degrees.  Each input with
weight ``w`` then writes its bit and tests it; a 1 turns into the other
row, which runs back, moves the pointer ``w`` cells down, and turns back
just before the test, now reading 0.  The pointer ends one cell
above its table cell, so the scratch it wrote never covers the cell read.

The last ``?`` reads the complement: a 1 turns onto a ``0`` and loops in
that column; a 0 passes into a ``?1?`` over ``?1?`` square, which it
enters by writing 1.  Either loop keeps the pointer still, on the answer.
Every cell is written before it is read, so the answers do not depend on
the tape's unstated starting value.

The dump at the repeat is the whole configuration; every tape cell but the
answer's ends 0, so the tape prints ``Tape: [0]`` or ``Tape: [1]``.  The
program counter where a row enters its last loop varies by row, and no
program can make it not ([answer_shape] final_dumps).  Before the last read a fixed
sweep (:func:`_sweep`) clears the cells on both sides of the one read and comes
back, as far as the table reaches, three characters a cell.  Its two
candidates, each route drawn with both: the detours clear the cells they pass
(``0<`` for ``<``), so the sweep need clear only the cells not yet passed; or
they move as before and the sweep clears both sides.  The tree clears each
input after its node, and the walk each mark and input it leaves.

The weights are those of a sum of either sign that decides the table (n=12
majority 284 cells, 2026-12-26).  A long table is read in pages: inputs pick the
one page, which writes its rows, and the other detours are packed into bands the
grid's width (:func:`_banded`; n=8 random 1,168 -> 952 cells, 2026-12-26).  From
seven inputs a page of 32 rows can be one grid row, climbed by one of two stems
that step on each other's rows (:func:`_rowpages`; n=8 random 952 -> 840 cells,
n=9 1,496 -> 1,400, 2026-12-29).

A decision tree folded square (:func:`_tree`) serves small tables, and balances
the rows.

A walk's state is a row of the grid (:mod:`.walk`; n=12 two adjacent ones
480 cells).

Size:
    O(T) cells: 168 at n=4 parity, 3,536 at n=10 random 1847; n=4 parity: 166 chars.
"""

from collections.abc import Callable, Sequence
from functools import cache, partial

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
from esolangs.languages.vertical_bar.descriptor import PAIR
from esolangs.languages.vertical_bar.walk import grid_walk

_INPUT = InputSlot(1, PAIR)
_COMPLEMENT = str.maketrans("01", "10")


def _layout(truth_table: str) -> TemplateLayout:
    """Return the tree, a read or the walk, whichever covers the least area."""
    n = _validate_truth_table(truth_table)
    drawn = [_tree(truth_table)]
    for used in readings(truth_table, n):
        table = read_at(truth_table, used, n)
        summed = signed_sum(table, len(used))
        if summed is not None:
            weights = [0] * n
            for i, weight in zip(used, summed.weights, strict=True):
                weights[i] = weight
            drawn.extend(
                _drawn(weights, summed.outputs, clear=clear) for clear in (True, False)
            )
        drawn.extend(
            layout
            for route in (_banded, _rowpages)
            for clear in (True, False)
            if (layout := route(table, used, n, clear=clear)) is not None
        )
        if (walk := grid_walk(table, used, n, _INPUT)) is not None:
            drawn.append(layout_fragments(walk))
    return min(drawn, key=lambda layout: grid_rank(layout.source))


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
    top.append("<??1?" + writes[0])
    bottom.append(" 0?1?")
    width = sum(map(len, top))
    # The writes fold: row 0 runs its half rightward and ``1?`` turns down into
    # row 1, which runs the rest leftward and wraps into the detours, turned
    # 180 degrees.  The ``1`` lands on a cell the next write covers.
    first = writes[: (len(table) + 1) & ~1]
    folded = writes[len(first) :][::-1].rjust(len(first) + 1) + "?"
    rotated = (part[::-1] if isinstance(part, str) else part for part in top[::-1])
    row0 = first + "1?" + "".join(bottom).ljust(width)[::-1]
    return layout_fragments((row0.rstrip(), "\n", folded, *rotated))


def _text(part: _Part) -> tuple[str, str]:
    """Join a part's two rows, a slot being a ``$``."""
    top, bottom = part
    return "".join(p if isinstance(p, str) else "$" for p in top), "".join(bottom)


#: A detour: its place in the pages' read order, its top row and the one under it.
type _Item = tuple[int, str, str]

#: A band's turn down to the next, leftward over its row above, and the last
#: band's end: a 0 turns up into a leaf as the tree's; a 1 is written by the square.
#: The end first clears the scratch cell, which a bend set to 1 where no detour
#: follows it (1111001011111111 answered rows 4, 5 and 7 wrong, 2026-12-26).
_BEND = ("1?", "??")
_ENDING = ("0?  ? <??1?", " ?10?0 ??1?")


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
    if len(used) < n:
        return None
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
        least = max(size + 4, pages + sum(len(top) for _, top, _ in head) + 4)
        # From here band 1 holds every detour, two bands are the fewest, and a wider
        # grid only grows.
        most = max(least, sum(len(top) for _, top, _ in items) + len(sweep) + 16)
        # A band holds less than the width, so the bands' rows hold every detour
        # and the sweep twice over.
        laid = 2 * (sum(len(top) for _, top, _ in items) + len(sweep))
        for width in range(least, most + 1):
            # Two bands at least: no wider grid of these pages is smaller.
            if best and max(width * 6, laid + width * 2) + width * 2 * pages >= area:
                break
            bands = _bands(items, width)
            if bands is not None:
                bands = _swept(bands, sweep, partial(_band_room, width), -1)
            if bands is None or (best and width * (2 + len(bands) + pages) * 2 >= area):
                continue
            if drawn := _band_grid(table, width, head, bands):
                best, area = drawn, grid_rank(drawn.source)[0]
    return best


def _bands(items: Sequence[_Item], width: int) -> list[list[_Item]] | None:
    """Pack ``items`` first fit, longest first, into the fewest bands that hold them.

    Band 1 holds ``width`` - 4 cells, band 2 as many and each later one a cell
    more, less a bend's 2, or on the last band the ending's 11.
    """
    ranked = sorted(items, key=lambda item: -len(item[1]))
    for many in range(2, len(items) + 2):
        ends = [0, *[len(_BEND[0])] * (many - 2), len(_ENDING[0])]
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


def _band_room(width: int, at: int, end: tuple[str, str]) -> int:
    """Return what band ``at`` (from 0) of :func:`_band_grid` holds before ``end``.

    Bands after the second step over the pages' column, which ``end`` with its
    margin may cost as much again.
    """
    if at == 1:
        return width - 4 - len(end[0])
    return width - 3 - len(end[0]) - (4 + len(end[0]))


@cache
def _on_read(sweep: str) -> frozenset[int]:
    """Return the lengths of ``sweep``'s prefixes that end on the cell read."""
    at, ends = 0, set()
    for length, char in enumerate(sweep, 1):
        at += (char == ">") - (char == "<")
        if at == -1:
            ends.add(length)
    return frozenset(ends)


def _swept[T](
    bands: Sequence[Sequence[tuple[T, str, str]]],
    sweep: str,
    room: Callable[[int, tuple[str, str]], int],
    blank: T,
    *,
    turned: bool = False,
) -> list[list[tuple[T, str, str]]] | None:
    """Run ``sweep`` after the last band's detours, in pieces over new bands.

    ``room`` gives what band ``at`` holds before an end.  A piece after a bend
    starts with a ``0``, clearing the bend's 1, and no piece ends with the pointer
    on the cell read, one below where the sweep starts.  ``turned`` turns the
    pieces, as the page routes turn their detours.
    """
    out = [list(band) for band in bands]
    on_read = _on_read(sweep)
    done, prefix = 0, ""
    while True:
        at = len(out) - 1
        used = sum(len(top) for _, top, _ in out[at])
        if len(prefix) + len(sweep) - done <= room(at, _ENDING) - used:
            take = len(sweep) - done
        else:
            take = min(room(at, _BEND) - used - len(prefix), len(sweep) - done - 1)
            while take > 0 and done + take in on_read:
                take -= 1
            if take <= 0:
                # A full band ends at the bend; an empty one holds nothing more.
                if not out[at]:
                    return None
                out.append([])
                prefix = "0"
                continue
        piece = prefix + sweep[done : done + take]
        if turned:
            piece = piece.translate(_TURNED)
        out[at].append((blank, piece, " " * len(piece)))
        done += take
        if done == len(sweep):
            return out
        out.append([])
        prefix = "0"


def _band(
    items: Sequence[tuple[object, str, str]],
    end: tuple[str, str],
    width: int,
    start: int,
    held: int,
) -> tuple[str, str]:
    """Lay ``items`` and ``end`` leftward from column ``start``, two rows.

    Column ``held`` stays blank: an item steps over it, and ``end`` with a margin
    clears it whole.  ``held`` -1 holds none.
    """
    path = under = ""
    for _, top, low in items:
        for char, below in zip(top, low, strict=True):
            if (start - len(path)) % width == held:
                path, under = path + " ", under + " "
            path, under = path + char, under + below
    margin = range(-1, len(end[0]) + 2)
    while held in {(start - len(path) - at) % width for at in margin}:
        path, under = path + " ", under + " "
    return path + end[0], under + end[1]


def _band_grid(
    table: str, width: int, head: Sequence[_Item], bands: Sequence[Sequence[_Item]]
) -> TemplateLayout | None:
    """Draw the pages and bands ``width`` wide, or None where a band would not fit."""
    pages = 1 << len(head)
    size = len(table) // pages
    height = 2 * (1 + len(bands) + pages)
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

    # As in :func:`_drawn`: half the strip on row 0, the rest back along row 1.
    strip = _writes("1" * (pages - 1) + "0")
    put(0, 0, strip[:pages] + "1?")
    put(1, pages + 1, "?" + strip[pages:], -1)
    head_top = "".join(top for _, top, _ in head)
    put(1, -1, head_top + "1?", -1, head)
    put(0, -1, "".join(low for *_, low in head), -1)
    stem = width - len(head_top) - 2
    up = stem + 1
    first, *others = bands
    put(3, up, "1")
    put(2, up, "?" + "".join(top for _, top, _ in first), 1, first)
    put(3, up + 1, "".join(low for *_, low in first))
    put(2, stem - 1, "1?")
    start = stem - 1
    for at, band in enumerate(others, 1):
        # The turn down of the band above lands on a ``?`` over this one's start;
        # every band after the first that heads left steps over column ``up``.
        end = _ENDING if at == len(others) else _BEND
        path, under = _band(band, end, width, start, -1 if at == 1 else up)
        if len(path) >= width:
            return None
        put(2 * at + 3, start + 1, "?")
        put(2 * at + 3, start, path, -1, band)
        put(2 * at + 2, start, under, -1)
        start = (start - len(path) + 1) % width
    if any(grid[row][up] != " " for row in range(4, 2 * len(bands) + 2)):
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
    width = 70
    reads: list[_RowItem] = [
        (("strip", w), *_text(_reads([w], clear=clear)))
        for w in (half >> i for i in range(1, front))
    ]
    items: list[_RowItem] = []
    for w in (16, 8, 4, 2, 1):
        top, low = _text(_reads([w], clear=clear))
        items.append((("page", w), top.translate(_TURNED), low.translate(_TURNED)))
    ignored = [i for i in range(n) if i not in used]
    # The ignored inputs' slots go where their ranks fall, which the head's
    # width moves: lay it again until the head stays the same.
    head = reads
    for _ in range(len(ignored) + 2):
        laid = _rowpage_bands(head, items, half, width)
        if laid is None:
            return None
        b, room, packed = laid
        placed = _place_ignored(reads, packed, ignored, width)
        if placed is None:
            return None
        if placed[0] == head:
            break
        head = placed[0]
    else:
        return None
    packed = placed[1]
    if any(
        sum(len(top) for _, top, _ in band) > room(at, _BEND)
        for at, band in enumerate(packed)
    ):
        return None
    head_top = "".join(top for _, top, _ in head)
    a = b + 2
    # The page lies on cells 0 to -31 and the strip on 0 to half - 1, read
    # from -31 to 0; the turned sweep clears below and above the cell read.
    sweep = _sweep(half + 32, 1 if clear else 32)
    bands = _swept(packed, sweep, room, None, turned=True)
    if bands is None:
        return None
    height = 2 * len(bands) + 2 * half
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
    put(0, 0, strip[:half] + "1?")
    put(1, half + 1, "?" + strip[half:], -1)
    # The stem pick: a 1 climbs at a; a 0 writes the 1 that turns it at b.
    put(1, -1, head_top + "$?1?", -1, [*(role for role, *_ in head), ("stem", 0)])
    put(0, -1, "".join(low for *_, low in head), -1)
    # B's stem steps first on row 0; the exits, a's at b - 1 and b's at b - 3, turn
    # left on row 1, where a's 0 passes b's turn.
    put(0, b, "<")
    put(0, b - 1, "1 1", -1)
    put(1, b - 1, "?0?", -1)
    path, under = _band(bands[0], _BEND, width, b - 4, -1)
    put(1, b - 4, path, -1, [role for role, *_ in bands[0]])
    put(0, b - 4, under, -1)
    start = b - 4 - len(path) + 1
    ending = (_ENDING[0].translate(_TURNED), _ENDING[1].translate(_TURNED))
    for at, band in enumerate(bands[1:], 1):
        end = ending if at == len(bands) - 1 else _BEND
        path, under = _band(band, end, width, start, -1)
        if len(path) >= width:
            return None
        put(2 * at + 1, start + 1, "?")
        put(2 * at + 1, start, path, -1, [role for role, *_ in band])
        put(2 * at, start, under, -1)
        start = (start - len(path) + 1) % width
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
        # end; B rows hold the 0 that a's exit passes there.
        if page % 2:
            put(height - 1 - page, a, "?" + data + "01?<")
        else:
            put(height - 1 - page, b, "?" + data + " 1? 0")
    lead, *rest = "\n".join(
        ["".join(grid[0]), *("".join(row).rstrip() for row in grid[1:])]
    ).split("$")
    return layout_fragments(
        (lead, *(token for text in rest for token in (_INPUT, text)))
    )


type _RowItem = tuple[tuple[str, int] | None, str, str]


def _rowpage_bands(
    head: Sequence[_RowItem], items: Sequence[_RowItem], half: int, width: int
) -> tuple[int, Callable[[int, tuple[str, str]], int], list[list[_RowItem]]] | None:
    """Pack the page detours first fit into band 1 and the bands after it.

    Returns the B stem's column, each band's room before an end, and the bands.
    """
    # The stems: a is the A kind's, b the B kind's, which has the bottom row.
    b = width - sum(len(top) for _, top, _ in head) - 4
    # Band 1 runs from b - 4 to the strip's end, each later band a whole row less
    # its end; the sweep follows the detours.

    def room(at: int, end: tuple[str, str]) -> int:
        return (b - 4 - (half + 2) + 1 if at == 0 else width - 2) - len(end[0])

    if room(0, _BEND) < 0:
        return None
    packed: list[list[_RowItem]] = [[], []]
    for item in sorted(items, key=lambda item: -len(item[1])):
        if len(item[1]) > room(1, _BEND):
            return None
        for at, band in enumerate(packed):
            if sum(len(top) for _, top, _ in band) + len(item[1]) <= room(at, _BEND):
                band.append(item)
                break
        else:
            packed.append([item])
    return b, room, packed


#: An ignored input's slot: its write is overwritten, before the next write or
#: an end that writes first.
_IGNORED: _RowItem = (("none", 0), "$0", "  ")


def _place_ignored(
    strip: Sequence[_RowItem],
    packed: Sequence[Sequence[_RowItem]],
    ignored: list[int],
    width: int,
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
                order = _slot_order(head, bands, width)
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
    head: Sequence[_RowItem], bands: Sequence[Sequence[_RowItem]], width: int
) -> list[tuple[str, int]]:
    """The roles of :func:`_rowpages`' slots in row-major order, as it lays them.

    Row 1 holds the head leftward from the last column, then the stem, and band
    1 leftward from b - 4; band k + 1 is row 2k + 1, leftward from where band k
    ended, round the row.
    """
    slots: list[tuple[int, int, tuple[str, int]]] = []

    def lay(row: int, start: int, line: Sequence[_RowItem]) -> int:
        offset = 0
        for role, top, _ in line:
            for char in top:
                if char == "$" and role is not None:
                    slots.append((row, (start - offset) % width, role))
                offset += 1
        return offset

    head_width = lay(1, width - 1, [*head, (("stem", 0), "$", " ")])
    start = width - head_width - 3 - 4
    for at, band in enumerate(bands):
        path = lay(2 * at + 1, start, band) + len(_BEND[0])
        start = (start - path + 1) % width
    return [role for *_, role in sorted(slots)]


def vertical_bar(truth_table: str) -> str:
    """Return the program with every input 0 (the template's zero fill)."""
    return _layout(truth_table).source.replace("$", PAIR[0])


def vertical_bar_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)


# Tree leaves: write 0 to pass the first ``?``, then a loop whose ``?``s read
# 1.  The run first repeats at the cell after the last write: a 0 leaf
# writes 0 there and 1 after, so the pointer's cell is the leaf's bit.
_LEAVES = {"0": ("0?01?", " ?  ?"), "1": ("0?11?", " ?  ?")}


def _shapes(n: int) -> list[tuple[int, int, bool]]:
    """Height, width and stacking of a subtree over ``h`` inputs, by ``h``.

    Its entry is the node ``?`` at (0, 0), heading right; column -1 holds
    counter-clockwise bends below row 0.  Stacked, the 1-child sits under
    the 0-child; otherwise beside it, under a row-0 corridor.  Each depth
    takes the squarer, so the area grows as T.
    """
    shapes = [(2, 5, False)]
    for _ in range(n):
        height, width, _ = shapes[-1]
        stacked = (2 * height, width + 3, True)
        beside = (height + 1, 2 * width + 7, False)
        shapes.append(min(stacked, beside, key=lambda s: rendered_side(s[1], s[0])))
    return shapes


def _tree(truth_table: str) -> TemplateLayout:
    """A decision tree: input i's bit is read once, so its cell is free scratch.

    The inputs go on cells 0..n-1; each node reads one and moves right.  A
    turn after a read needs only that cell set to 1, and a counter-clockwise
    bend is three ``?``s in a 2x2 block.  The 1-branch turns down at the
    node and is already on a 1.  Each branch clears the cell before it moves
    on (``0>``), so a leaf's bit is the only 1 left.
    """
    n = _validate_truth_table(truth_table)
    shapes = _shapes(n)
    prefix = len(">".join("$" * n)) + n - 1
    height, width, _ = shapes[n]
    grid = [[" "] * (prefix + 1 + width) for _ in range(height)]

    def put(row: int, col: int, text: str) -> None:
        grid[row][col : col + len(text)] = text

    def bend(row: int, col: int) -> None:
        put(row - 1, col - 1, "?")
        put(row, col - 1, "??")

    def place(h: int, row: int, col: int, index: int) -> None:
        if not h:
            for at, line in enumerate(_LEAVES[truth_table[index]]):
                put(row + at, col, line)
            return
        child_height, child_width, _ = shapes[h - 1]
        stacked = shapes[h][2]
        put(row, col, "?0>" if stacked else "?1")
        below = row + (child_height if stacked else 1)
        bend(below + 1, col)
        put(below, col + 1, "0>")
        place(h - 1, below, col + 3, 2 * index + 1)
        if stacked:
            place(h - 1, row, col + 3, 2 * index)
            return
        turn = col + child_width + 4
        put(row, turn, "?")
        bend(row + 2, turn)
        put(row + 1, turn + 1, "0>")
        place(h - 1, row + 1, turn + 3, 2 * index)

    place(n, 0, prefix + 1, 0)
    lines = ["".join(row).rstrip() for row in grid]
    head: list[TemplateToken] = []
    for i in range(n):
        head += [">"] * bool(i) + [_INPUT]
    head.append("<" * (n - 1) + lines[0][prefix:])
    # The start cell runs first: it must be a no-op.
    if len(lines[0]) == max(map(len, lines)):
        head.append(" ")
    return layout_fragments((*head, "\n", "\n".join(lines[1:])))


def vertical_bar_balance_request(request: BalanceRequest) -> TemplateLayout:
    """The default layout or a decision tree folded square, whichever is squarer."""
    default = request.template_source()
    tree = _tree(request.table)

    def score(layout: TemplateLayout) -> tuple[int, int]:
        rows = layout.source.split("\n")
        return rendered_side(max(map(len, rows)), len(rows)), len(layout.source)

    return min(default, tree, key=score)
