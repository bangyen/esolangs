"""!dragon!eater!67!loves!eating!children! lookup: one chunk of answers, rewritten.

The start queue holds Q = [X, items]: X holds as many empty queues as the
chunk's index, and an item answers one row, empty for a 0.  The first chunk is
made from filled items; each loop of a nest drops one from X and, in one turn of
Q, makes the last chunk's items the next one's (:func:`_turn`); X back in front
and empty skips the rest.  An input picking an item rotates Q by half the items
left for a 1, and the answer is Q's front item: nothing is dropped.
Past the caps the first inputs fork into chains, so the steps stay polynomial.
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


def widths(inputs: int) -> tuple[int, int, int]:
    """Return the inputs that fork, count chunks and pick an item.

    One item input more than half is 0.861 of half on random tables at n=8 and
    0.892 at 10, rotations being cheaper than chunks; one chunk input stays.
    """
    item = min(_CAP, inputs // 2 + 1, inputs - 1)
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


def _turn(old: str, new: str) -> str:
    """Return the least code that turns the items ``old`` into ``new``."""
    size = len(old)
    # The least cost to take i items and make j, and the move that ended there.
    paths: list[dict[int, tuple[int, int, int, str]]] = [{} for _ in range(size + 3)]
    paths[0][0] = 0, 0, 0, ""
    for i in range(size + 1):
        for j in range(max(0, i - _SLACK), min(size, i + _SLACK) + 1):
            if j not in paths[i]:
                continue
            cost = paths[i][j][0]
            for take, make, code in _steps(old[i : i + 2], new[j : j + 2]):
                found = cost + len(code), take, make, code
                ahead = paths[i + take]
                if j + make not in ahead or found[0] < ahead[j + make][0]:
                    ahead[j + make] = found
    out = []
    i = j = size
    while i or j:
        _, take, make, code = paths[i][j]
        out.append(code)
        i -= take
        j -= make
    return "".join(reversed(out))


def _chain(rows: str, items: int) -> str:
    """Turn ``Q = [X]`` into the items of the chunk X counts to."""
    chunks = [rows[at : at + items] for at in range(0, len(rows), items)]
    # One filled item, doubled: no move fills an item cheaper than ``!.v!^``.
    ones, count = "!.v!^", 1
    while count < items:
        ones += ":" * count + "."
        count *= 2
    turns = map(_turn, ["1" * items, *chunks], chunks)
    # Each later turn is a loop in the last one, which drops one from X.
    return ones + "[v,^.".join(turns) + "]" * (len(chunks) - 1) + ","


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
    if not forks:
        return f"v{_chain(table, items)}^"
    up, down = "^" * (forks + 1) + ".v", "^." + "v" * (forks + 1)
    chains = fork(table, forks, lambda rows: up + _chain(rows, items) + down)
    return f".v{chains}^,"


#: A filled front item pushes an empty queue ahead of Q, which ``[`` then sees.
_ANSWER = "v[^!.]"


def chunk_dragon(truth_table: str, n: int) -> TemplateLayout:
    """Rotate the row's item to Q's front, and read it.

    Needs an essential input.
    """
    kept = essential_inputs(truth_table, n)
    forks, chunk, item = widths(len(kept))
    items = 1 << item
    out: list[str | InputSlot] = []
    # A fork's marker and flag are loaded ahead of the count.
    front = kept[forks - 1] + 1 if forks else 0
    if forks:
        out += [*load_chain(front), "^"]
    ahead = "." * (1 + (forks > 0))
    marker: list[str | InputSlot] = ["!" + ahead + "v!", _INPUT, "^"]
    out.append(f"!{ahead[1:]}v!^")
    rank = {at: i for i, at in enumerate(kept)}

    def drop(at: int) -> bool:
        if at in rank:
            return False
        out.extend((*marker, ","))
        return True

    stop = kept[forks + chunk - 1] + 1 if forks + chunk else 0
    for at in range(front, stop):
        if not drop(at):
            unit = 1 << (forks + chunk - 1 - rank[at])
            out += [*marker, f"[,vv{'!' * unit}^^!{ahead}],"]
    # An ignored input among the forks keeps its place in the chain.
    table = read_at(truth_table, [*range(front), *kept[forks:]], n)
    out.append(_forks(table, front, items))
    marker, half = ["!.v!", _INPUT, "^"], items
    for at in range(stop, n):
        if drop(at):
            continue
        half //= 2
        # A one rotates the second half of the items in front of the first.
        out += [*marker, f"[,v{'.' * half}^!.],"]
    return layout_fragments((*out, _ANSWER))
