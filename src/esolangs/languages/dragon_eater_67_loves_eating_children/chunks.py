"""!dragon!eater!67!loves!eating!children! lookup: one chunk of items, rewritten.

The start queue holds Q = [X, items]: X holds as many empty queues as the
chunk's index, and an item as many as its level, which answers two rows.  Each
loop of a nest drops one from X and, in one turn of Q, changes the items from
the last chunk's levels to its own; X back in front and empty skips the rest.
Past the caps the first inputs fork into chains, so the steps stay polynomial.
"""

from collections.abc import Sequence

from esolangs.generation.helpers import subtree_ids
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.generation.two_counters import TOP_LEVEL, levels
from esolangs.languages.dragon_eater_67_loves_eating_children.descriptor import PAIR

_INPUT = InputSlot(1, PAIR)
#: A level modulo four by its answers to a last input of 0 and 1, which adds
#: one to it: levels 2 and 3 modulo four answer one.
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
    paths = [
        levels(
            [_LEVEL[rows[at : at + 2]] for at in range(2 * item, len(rows), width)],
            change=2,
        )
        for item in range(items)
    ]
    out = ["!" * items, ".", _turn([path[0] for path in paths])]
    chunks = len(rows) // width
    for i in range(1, chunks):
        out += ["[v,^.", _turn([path[i] - path[i - 1] for path in paths])]
    return "".join(out) + "]" * (chunks - 1) + ","


def _forks(table: str, forks: int, items: int) -> str:
    """Run one chain, from ``S = [Q, W_1]`` and back to ``S = [Q]``."""
    if not forks:
        return f"v{_chain(table, items)}^"
    ids = subtree_ids(table)
    size = len(table) >> forks
    out = [".v"]
    stack: list[str | tuple[int, int]] = [(0, 0)]
    while stack:
        task = stack.pop()
        if isinstance(task, str):
            out.append(task)
            continue
        depth, at = task
        if depth == forks:
            chain = _chain(table[at * size :][:size], items)
            up, down = "^" * (forks + 1), "v" * (forks + 1)
            out.append(f"{up}.v{chain}^.{down}")
            continue
        zero, one = 2 * at, 2 * at + 1
        if ids[depth + 1][zero] == ids[depth + 1][one]:
            parts: list[str | tuple[int, int]] = [",,v", (depth + 1, zero), "^"]
        else:
            parts = ["[,,v", (depth + 1, one), "^!!.],[,v", (depth + 1, zero), "^!.],"]
        stack.extend(reversed(parts))
    return "".join((*out, "^,"))


def chunk_dragon(truth_table: str, n: int) -> TemplateLayout:
    """Look the row up; needs an essential input."""
    return layout_fragments((*_select(truth_table, n), _ANSWER))


def split_dragon(tables: Sequence[str]) -> TemplateLayout | None:
    """Look each table up and leave the next one's first marker.

    Only the first may fork.  The marker is ``K``, empty until the scan
    answers one.
    """
    bits, *others = tables
    parts = _select(bits, len(bits).bit_length() - 1)
    for table in others:
        later = len(table).bit_length() - 1
        forks, chunk, _ = widths(len(essential_inputs(table, later)))
        if forks or not chunk:
            return None
        # The opening makes Q and enters its first marker; the slot fills it.
        _, _, after, *more = _select(table, later)
        assert isinstance(after, str)
        parts += [_scan("!", ".v!^."), "!.v!^." + after.removeprefix("^"), *more]
    return layout_fragments((*parts, _ANSWER))


def _scan(flag: str, one: str) -> str:
    """Leave ``S = [K]`` from ``S = [Q]``, running ``one`` in S on an answer one.

    ``flag`` enqueues K.  Q's one item gets a non-empty queue past its level,
    found by dropping the empty ones ahead of it.
    """
    scan = ",".join(f"[^^{one}vv,]" * (at % 4 > 1) for at in range(TOP_LEVEL + 1))
    return flag + "vv!v!^." + "!" * TOP_LEVEL + scan + "^^,"


#: ``S = [Q, K]`` with K non-empty.  Where the scan answers one, S takes an empty
#: queue, which ends up in front of K.
_ANSWER = _scan("!.v!^.", "!") + "."


def _select(truth_table: str, n: int) -> list[str | InputSlot]:
    """Leave ``S = [Q]`` with Q the row's one item."""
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
    return _merged(out)


def _merged(parts: list[str | InputSlot]) -> list[str | InputSlot]:
    """Join neighbouring text."""
    out: list[str | InputSlot] = []
    for part in parts:
        if isinstance(part, str) and out and isinstance(out[-1], str):
            out[-1] += part
        else:
            out.append(part)
    return out
