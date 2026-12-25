"""!dragon!eater!67!loves!eating!children! lookup: one chunk of items, rewritten.

The start queue holds Q = [X, items]: X holds as many empty queues as the
chunk's index, and an item as many as its level, which answers two rows.  Each
loop of a nest drops one from X and, in one turn of Q, changes the items from
the last chunk's levels to its own; X back in front and empty skips the rest.
Past the caps the first inputs fork into chains, so the steps stay polynomial.
"""

from collections.abc import Callable
from itertools import pairwise

from esolangs.generation.helpers import subtree_ids
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.languages.dragon_eater_67_loves_eating_children.descriptor import PAIR

_INPUT = InputSlot(1, PAIR)
#: A level by its answers to a last input of 0 and 1, which adds one to it:
#: levels 2 and 3 answer one.
_LEVEL = {"00": 0, "01": 1, "11": 2, "10": 3}
#: A chain's most chunk inputs, and its most inputs picking an item.
_CAP = 7


def widths(inputs: int) -> tuple[int, int, int]:
    """Return the inputs that fork, count chunks and pick an item."""
    item = min(_CAP, inputs // 2)
    chunk = min(_CAP, inputs - 1 - item)
    return inputs - 1 - item - chunk, chunk, item


def load_chain(n: int) -> list[str | InputSlot]:
    """Build ``S = [W_1]`` with ``W_i = [M_i, F_i, W_i+1]``, cursor in ``W_1``."""
    prefix: list[str | InputSlot] = ["!v"]
    for i in range(n):
        # W = [M]; set M; enqueue F, rotate it ahead to fill it; W = [M, F].
        prefix += ["!v!", _INPUT, "^!.v!^."]
        prefix.append("!..v" if i < n - 1 else "!")
    prefix.append("^." * (n - 1))
    return prefix


def cancel(source: str) -> str:
    """Drop ``v^`` pairs: entering the front queue and leaving it is a no-op."""
    return source.replace("v^", "")


def _turn(changes: list[int]) -> str:
    """Change each front item in turn."""
    return cancel("".join(f"v{'!' * by if by > 0 else ',' * -by}^." for by in changes))


def _chain(rows: str, items: int) -> str:
    """Turn ``Q = [X]`` into the items of the chunk X counts to."""
    width = 2 * items
    chunks = [
        [_LEVEL[rows[at : at + 2]] for at in range(start, start + width, 2)]
        for start in range(0, len(rows), width)
    ]
    out = ["!" * items, ".", _turn(chunks[0])]
    for last, own in pairwise(chunks):
        out += ["[v,^.", _turn([a - b for a, b in zip(own, last, strict=True)])]
    return "".join(out) + "]" * (len(chunks) - 1) + ","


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


#: From ``S = [Q, K]``, K non-empty: Q's one item gets a non-empty queue past its
#: level, found by dropping the empty ones ahead of it.  Levels 2 and 3 give S an
#: empty queue, which ends up in front of K.
_ANSWER = "!.v!^.vv!v!^.!!!,," + ",".join(["[^^!vv,]"] * 2) + "^^,."


def chunk_dragon(truth_table: str, n: int) -> TemplateLayout:
    """Leave ``S = [Q]`` with Q the row's one item, and scan it.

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
        if at != kept[-1]:
            half //= 2
            # A one turns the second half of the items in front of the first.
            out += [*marker, f"[,v{'.' * half}^!.],v{'.' * half}{',' * half}^"]
        else:
            out += [*marker, "[,vv!^^!.],"]
    return layout_fragments((*out, _ANSWER))
