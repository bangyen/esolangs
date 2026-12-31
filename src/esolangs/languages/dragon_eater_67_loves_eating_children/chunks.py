"""!dragon!eater!67!loves!eating!children! lookup: one chunk of answers, rewritten.

The start queue holds Q = [X, items]: X holds as many empty queues as the
chunk's index, and an item answers one row, empty for a 0.  The first chunk is
made from filled items; each loop of a nest drops one from X and, in one turn of
Q, makes the last chunk's items the next one's (:func:`_turn`); X back in front
and empty skips the rest.  The chunk inputs count X in place, each doubling it
and adding its bit (:func:`_count`); the item inputs count Y the same way beside
Q, and one loop rotates Q by Y, so the answer is Q's front item; the cursor
ends in S's front, an empty queue for a filled item (:func:`_answer`).
Past the caps the first inputs fork into chains, so the steps stay polynomial:
there each input still marks its unit in X or rotates Q by half the items left.
"""

from collections.abc import Callable

from esolangs.generation.helpers import subtree_ids
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.languages.dragon_eater_67_loves_eating_children.descriptor import PAIR

_INPUT = InputSlot(1, PAIR)
#: A chain's most chunk inputs, and its most inputs picking an item.
_CAP = 7
#: How far a turn may run ahead of the items it takes, or behind: 4 against 10
#: costs 2% on random tables.
_SLACK = 4
#: Item inputs past one more than half, raced, the shortest kept: +1 alone made
#: greater at n=6 11% longer than half, and -1, +2 save 7.5% on run111 at n=7.
WIDTHS = (-1, 0, 1, 2)
#: Cleanups that end every row on one of two queues, S = [[], []] for 1 and
#: S = [[[]]] for 0, the cursor in S's front, from the reader that leaves
#: S = [[], X] for 1 and S = [F] for 0 (EMPTY_FIRST), or S = [[]] for 1 and
#: S = [F, []] for 0 (FILLED_FIRST); F and X are queues the row sets.  Each
#: drops whatever F and X hold whole, so the dump is one of two of one width.
EMPTY_FIRST = "^!.,![,v!^!.],v"
FILLED_FIRST = "^!![,,v!^.],v"
#: The chunk inputs count X in place, not by a marker each.
COUNTED_CHUNKS = True
#: The item inputs count Y beside Q, which one loop rotates by Y.
COUNTED_ITEMS = True
#: The first chunk is turned from 1, 2, 4, .. filled items, not that many alone.
POOLED_ONES = True


def widths(inputs: int, offset: int = 0) -> tuple[int, int, int]:
    """Return the inputs that fork, count chunks and pick an item.

    One item input more than half (and ``offset`` more) picks, rotations being
    cheaper than chunks; one chunk input stays.
    """
    item = max(0, min(_CAP, inputs // 2 + 1 + offset, inputs - 1))
    chunk = min(_CAP, inputs - item)
    return inputs - item - chunk, chunk, item


def load_chain(n: int) -> list[str | InputSlot]:
    """Build ``S = [W_1]`` with ``W_i = [M_i, F_i, W_i+1]``, cursor in ``W_1``."""
    prefix: list[str | InputSlot] = ["!v"]
    for i in range(n):
        # W = [M]; set M; enqueue F, rotate it ahead to fill it; W = [M, F].
        prefix += ["!v!", _INPUT, "^!.v!^."]
        prefix.append("!..v" if i < n - 1 else "!")
    prefix.append("^." * (n - 1))
    return prefix


def _steps(left: str, want: str) -> list[tuple[int, int, str]]:
    """Return the moves ahead of ``left``, toward ``want``.

    A move is the items it takes and makes, and its code.  Only filled items are
    doubled and only empty ones filled, so whether ``:`` copies or shares does
    not matter.
    """
    moves = [(1, 0, ",")] * (left != "")
    if want[:1] == "0":
        moves.append((0, 1, "!"))
    if left[:1] == want[:1] != "":
        moves.append((1, 1, "."))
    if left[:1] == "0" and want[:1] == "1":
        moves.append((1, 1, "v!^."))
    if len(want) == 2 and left[::-1] == want:
        moves.append((2, 2, ";"))
    if left[:1] == "1" and want == "11":
        moves.append((1, 2, ":"))
    return moves


def _turn(old: str, new: str, slack: int = _SLACK) -> str | None:
    """Return the least code that turns the items ``old`` into ``new``.

    A turn runs at most ``slack`` items ahead of the items it takes, or behind;
    None if none ends.
    """
    # The least cost to take i items and make j, and the move that ended there.
    paths: list[dict[int, tuple[int, int, int, str]]] = [
        {} for _ in range(len(old) + 3)
    ]
    paths[0][0] = 0, 0, 0, ""
    for i in range(len(old) + 1):
        for j in range(max(0, i - slack), min(len(new), i + slack) + 1):
            if j not in paths[i]:
                continue
            cost = paths[i][j][0]
            for take, make, code in _steps(old[i : i + 2], new[j : j + 2]):
                found = cost + len(code), take, make, code
                ahead = paths[i + take]
                if j + make not in ahead or found[0] < ahead[j + make][0]:
                    ahead[j + make] = found
    i, j = len(old), len(new)
    if j not in paths[i]:
        return None
    out = []
    while i or j:
        _, take, make, code = paths[i][j]
        out.append(code)
        i -= take
        j -= make
    return "".join(reversed(out))


def _ones(items: int) -> str:
    """One filled item, doubled: no move fills an item cheaper than ``!.v!^``."""
    ones, count = "!.v!^", 1
    while count < items:
        ones += ":" * count + "."
        count *= 2
    return ones


def _chain(rows: str, items: int, *, pooled: bool = False) -> str:
    """Turn ``Q = [X]`` into the items of the chunk X counts to."""
    chunks = [rows[at : at + items] for at in range(0, len(rows), items)]
    first = _ones(items) + str(_turn("1" * items, chunks[0]))
    count = 1
    while pooled and count <= items:
        # A turn from fewer filled items may make up the rest; no slack bound.
        turn = _turn("1" * count, chunks[0], items)
        if turn is not None and len(_ones(count) + turn) < len(first):
            first = _ones(count) + turn
        count *= 2
    turns = [first, *map(_turn, chunks, chunks[1:])]
    # Each later turn is a loop in the last one, which drops one from X.
    return "[v,^.".join(map(str, turns)) + "]" * (len(chunks) - 1) + ","


def _count(inputs: range, keep: set[int]) -> list[str | InputSlot]:
    """Leave a count queue ``Z = [f]`` holding the index the kept inputs spell.

    The first kept input enqueues one more and sets it, so Z is 1 plus its bit;
    each later one doubles Z behind an empty E, ``,`` drops E and the setter
    makes Z twice less one, plus its bit; the last ``,`` drops the 1.  One kept
    input alone sets f and leaves no 1.  An ignored input sets E: one before a
    kept input is E itself, one outside them a queue rotated round and dropped.
    """
    real = [at for at in inputs if at in keep]
    out: list[str | InputSlot] = []
    seen = waiting = 0
    for at in inputs:
        if at not in keep:
            if seen == len(real):
                out += ["![.]v!", _INPUT, "^,"]
            else:
                waiting += 1
            continue
        if not seen:
            out += ["![.]v!", _INPUT, "^,"] * waiting
            out += [_INPUT] if len(real) == 1 else [":", _INPUT]
        else:
            # An ignored input before it is the E behind the doubled Z.
            mark: list[str | InputSlot] = ["v!", _INPUT, "^"]
            out += ["![:]", *mark * waiting, ",", _INPUT]
        waiting = 0
        seen += 1
    return out + [","] * (len(real) > 1)


def fork(table: str, depth: int, leaf: Callable[[str], str]) -> str:
    """Test ``depth`` inputs from ``W_1``, running ``leaf`` on the subtable reached."""
    ids = subtree_ids(table)
    size = len(table) >> depth
    out = []
    stack: list[str | tuple[int, int]] = [(0, 0)]
    while stack:
        task = stack.pop()
        if isinstance(task, str):
            out.append(task)
            continue
        level, at = task
        if level == depth:
            out.append(leaf(table[at * size : (at + 1) * size]))
            continue
        zero, one = (level + 1, 2 * at), (level + 1, 2 * at + 1)
        if ids[level + 1][2 * at] == ids[level + 1][2 * at + 1]:
            parts: list[str | tuple[int, int]] = [",,v", zero, "^"]
        else:
            parts = ["[,,v", one, "^!!.],[,v", zero, "^!.],"]
        stack.extend(reversed(parts))
    return "".join(out)


def _forks(table: str, forks: int, items: int) -> str:
    """Run one chain, from ``S = [Q, W_1]`` and back to ``S = [Q]``."""
    up, down = "^" * (forks + 1) + ".v", "^." + "v" * (forks + 1)
    chains = fork(table, forks, lambda rows: up + _chain(rows, items) + down)
    return f".v{chains}^,"


def _answer(items: int) -> str:
    """Leave the cursor in S's front: an empty queue for a filled item.

    A filled front item pushes an empty queue ahead of Q and enters it,
    filled for ``]``; the last ``,`` empties it, or drops Q's front item, one
    more kept ahead of a single item so that Q stays filled.
    """
    return "v" + "!" * (items == 1) + "[^!.v!],"


def _rotations(keep: set[int], inputs: range, items: int) -> list[str | InputSlot]:
    """Rotate Q by half the items left for each 1 among ``inputs``, and read."""
    out: list[str | InputSlot] = []
    half = items
    for at in inputs:
        out += ["!.v!", _INPUT, "^"]
        if at not in keep:
            out.append(",")
            continue
        half //= 2
        # A one rotates the second half of the items in front of the first.
        out.append(f"[,v{'.' * half}^!.],")
    return [*out, _answer(items) + EMPTY_FIRST]


def _forked(truth_table: str, n: int) -> TemplateLayout:
    """Fork on the first inputs, mark the chunk inputs and rotate by the rest."""
    kept = essential_inputs(truth_table, n)
    forks, chunk, item = widths(len(kept))
    # A fork's marker and flag are loaded ahead of the count.
    front = kept[forks - 1] + 1
    out: list[str | InputSlot] = [*load_chain(front), "^", "!.v!^"]
    rank = {at: i for i, at in enumerate(kept)}
    stop = kept[forks + chunk - 1] + 1
    for at in range(front, stop):
        out += ["!..v!", _INPUT, "^"]
        if at in rank:
            unit = 1 << (forks + chunk - 1 - rank[at])
            out.append(f"[,vv{'!' * unit}^^!..],")
        else:
            out.append(",")
    # An ignored input among the forks keeps its place in the chain.
    table = read_at(truth_table, [*range(front), *kept[forks:]], n)
    out.append(_forks(table, front, items := 1 << item))
    return layout_fragments((*out, *_rotations(set(kept), range(stop, n), items)))


def _counted(truth_table: str, n: int, offset: int) -> TemplateLayout:
    """Count the chunk inputs into X and the item inputs into Y, and read."""
    kept = essential_inputs(truth_table, n)
    _, chunk, item = widths(len(kept), offset)
    items = 1 << item
    keep = set(kept)
    stop = kept[chunk - 1] + 1
    out: list[str | InputSlot] = []
    body = _chain(read_at(truth_table, kept, n), items, pooled=POOLED_ONES)
    if COUNTED_CHUNKS:
        # S = [E, Q, F, Z]: Z counts the chunk inputs, then Q = [X] holds it.
        out += ["!v!v!v!^", *_count(range(stop), keep), "^", body + "^"]
    else:
        out.append("!v!^")
        rank = {at: i for i, at in enumerate(kept)}
        for at in range(stop):
            out += ["!.v!", _INPUT, "^"]
            if at in keep:
                out.append(f"[,vv{'!' * (1 << (chunk - 1 - rank[at]))}^^!.],")
            else:
                out.append(",")
        out.append(f"v{body}^")
    if not (COUNTED_ITEMS and item):
        return layout_fragments((*out, *_rotations(keep, range(stop, n), items)))
    # S = [Y, Q]: each loop drops one from Y and rotates Q by one item.
    # A filled item drops Q and enters Y, filled for ``]``; the last ``,``
    # empties Y, or drops Q's front item.
    out += [
        "!.v!v!^",
        *_count(range(stop, n), keep),
        "^",
        "[v,^.v.^.].v[^,v!]," + FILLED_FIRST,
    ]
    return layout_fragments(tuple(out))


def chunk_dragon(truth_table: str, n: int) -> TemplateLayout:
    """Rotate the row's item to Q's front, and read it.

    Needs an essential input.
    """
    if widths(len(essential_inputs(truth_table, n)))[0]:
        return _forked(truth_table, n)
    found = [_counted(truth_table, n, offset) for offset in WIDTHS]
    return min(found, key=lambda layout: len(layout.source))
