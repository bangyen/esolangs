"""Emblema shared route: one register holds a code for the current subtable.

A level has one line.  The input's slot adds 0 or 2 to the code
(``!!`` or ``++``), and ``!*`` zeroes the other register and counts it up
through the points code + 0 and code + 2, a label after each, jumping where
the registers are equal.  The child at the largest point needs no test: it
is the line's end label.  Codes send no point two ways, and are taken from 0 up,
so subtables share points that agree.  A child met at one point whose
code can be that point is the next line itself, as both registers hold it
(at the end label only the code does, so ``!`` goes back to it).  Any other
has a line that sets its code, ``*+...+``.  An input that the table
ignores is added to the other register: ``!``, slot, ``!``.  At the last
level the labels are the halt lines, which leave both registers at the
answer.  A line may start with either register current, so the program
answers alike under both readings of ``!``, and with ``a`` current at each
line's start.

A line can stand anywhere, so two numbers' bits come in step with the slots
still in input order.

Size:
    at most two tests a subtable, counts to a level's largest point and a
    line a child; poly n on narrow tables (narrow_automaton(16, 4, 1): 580
    chars).
"""

from __future__ import annotations

import string
from collections import Counter, defaultdict
from collections.abc import Iterator, Sequence
from itertools import count, product

from esolangs._bindings import TEMPLATE_CHAR
from esolangs.generation.helpers import _validate_truth_table, subtable_levels
from esolangs.generation.projection import named_orders, read_at
from esolangs.generation.template import (
    InputSlot,
    TemplateLayout,
    TemplateToken,
    layout_fragments,
)
from esolangs.languages.emblema.descriptor import PAIR

_SLOT = InputSlot(2, PAIR)
_HALT = {0: "zr*!*zr", 1: "on*+!*+on"}
_NAME = {0: "zr", 1: "on"}

type _Pairs = list[tuple[int, int]]


def _labels() -> Iterator[str]:
    """Yield labels, shortest first, but the halt lines'."""
    for size in count(2):
        for letters in product(string.ascii_letters + string.digits, repeat=size):
            if (label := "".join(letters)) not in _NAME.values():
                yield label


def _line(parts: Sequence[TemplateToken]) -> list[TemplateToken]:
    """Space adjacent labels; every other token is punctuation or a slot."""
    out: list[TemplateToken] = []
    for part in parts:
        if not part:
            continue
        prev = out[-1] if out else None
        if (
            isinstance(prev, str)
            and isinstance(part, str)
            and prev[-1].isalnum()
            and part[0].isalnum()
        ):
            out.append(" ")
        out.append(part)
    return out


def _sent(points: dict[int, int], code: int) -> tuple[int | None, int | None]:
    """Return the children that the two points of ``code`` have, None for a free one."""
    return points.get(code), points.get(code + 2)


def _single(points: dict[int, int]) -> dict[int, int]:
    """Return the point of each child met at one, which may stay its code."""
    met = Counter(points.values())
    return {to: point for point, to in points.items() if met[to] == 1}


def _coded(pairs: _Pairs, wanted: dict[int, int]) -> dict[int, int]:
    """Return each subtable's code, a ``wanted`` one where its points allow.

    The codes then go up once, each to a subtable left whose children are those
    its two points have, a point without one taking any; of several, to that
    with fewest of the commonest child.
    """
    points: dict[int, int] = {}
    codes: dict[int, int] = {}

    def place(node: int, code: int) -> None:
        codes[node] = code
        points[code], points[code + 2] = pairs[node]

    for node, code in wanted.items():
        both = zip(_sent(points, code), pairs[node], strict=True)
        if all(sent in (None, child) for sent, child in both):
            place(node, code)
    common = Counter(child for pair in pairs for child in pair).most_common(1)[0][0]
    waiting = defaultdict(list)
    # The last of a list goes first.
    for node in sorted(
        range(len(pairs)),
        key=lambda node: (pairs[node].count(common), node),
        reverse=True,
    ):
        zero, one = pairs[node]
        for key in product((zero, None), (one, None)):
            waiting[key].append(node)
    left = set(range(len(pairs))) - codes.keys()
    code = 0
    while left:
        nodes = waiting[_sent(points, code)]
        while nodes and nodes[-1] in codes:
            nodes.pop()
        if nodes:
            left.remove(nodes[-1])
            place(nodes.pop(), code)
        code += 1
    return codes


def number(value: int) -> str:
    """Raise the current register from 0, by ``+`` or by doubling."""
    if not value:
        return ""
    doubled = "+" + "".join("{+}" + "+" * int(bit) for bit in f"{value:b}"[1:])
    return min("+" * value, doubled, key=len)


def shared_emblema(
    truth_table: str,
    essential: list[int],
    beat: int | None = None,
    *,
    halves: bool = False,
) -> TemplateLayout | None:
    """The shared-route template; None for a constant or from ``beat`` chars.

    ``halves`` takes the inputs' halves in step, None unless all count.
    """
    n = _validate_truth_table(truth_table)
    if not essential or (halves and (n % 2 or len(essential) < n)):
        return None
    if halves:
        _, essential, *_ = named_orders(range(n))
    levels, answers = subtable_levels(read_at(truth_table, essential, n))
    # Every child but one takes a test of two characters, and some a line.
    if beat is not None and sum(2 * len(level) for level in levels[1:]) >= beat:
        return None
    labels = _labels()
    levelled: list[list[list[TemplateToken]]] = []
    codes, name, size = {0: 0}, next(labels), 0
    for depth, level in enumerate(levels):
        last = depth == len(levels) - 1
        points = {
            codes[node] + add: answers[child] if last else child
            for node, pair in enumerate(level)
            for add, child in zip((0, 2), pair, strict=True)
        }
        end = points[max(points)]
        follow, setters, target = "", [], _NAME
        if not last:
            follow = next(labels)
            single = _single(points)
            codes = _coded(levels[depth + 1], single)
            met = dict.fromkeys(points.values())
            setters = [child for child in met if single.get(child) != codes[child]]
            target = dict.fromkeys(met, follow)
            target |= {child: next(labels) for child in setters}
        before = essential[depth - 1] + 1 if depth else 0
        ignored = 0 if halves else essential[depth] - before
        line: list[TemplateToken] = [name]
        line += ["!", _SLOT, "!"] * ignored
        line += [_SLOT, "!"]
        if last:
            line += [_SLOT] * (n - 1 - essential[depth])
        line.append("*")
        at = 0
        for point in sorted(points):
            if points[point] != end:
                line += ["+" * (point - at), target[points[point]]]
                at = point
        line += ["!"] * (not last and end not in setters)
        lines = [[*line, target[end]]]
        lines += [[target[to], "*", number(codes[to]), follow] for to in setters]
        levelled.append(list(map(_line, lines)))
        name = follow
        size += sum(len(part) for line in lines for part in line)
        if beat is not None and size >= beat:
            return None
    order = sorted(range(len(levels)), key=essential.__getitem__)
    rows = [row for depth in order for row in levelled[depth]]
    rows += [[_HALT[bit]] for bit in (1, 0) if bit in points.values()]
    tokens: list[TemplateToken] = []
    for row in rows:
        tokens += ["\n", *row] if tokens else row
    return layout_fragments(tuple(tokens))


def shared_bounds(template: str) -> tuple[int, int]:
    """Exact worst steps and written bits of a shared template over all rows.

    Runs every row in lockstep with the interpreter's own transition:
    the source for all-zero and all-one inputs differ only in the slots,
    and a row picks its slot's variant when it reaches it.  Rows whose
    state agrees merge (``b`` names the subtable at each level line), and
    a merged state keeps every undominated vector of per-component peaks:
    line, position, registers, current register, ``r`` and printed.
    """
    from esolangs.languages.emblema.interpreter import _advance, _parse, _State

    def render(bit: int) -> str:
        return template.replace(TEMPLATE_CHAR * 2, PAIR[bit])

    variants = (_parse(render(0)), _parse(render(1)))

    def bits(value: int) -> int:
        return value.bit_length() or 1

    type Peaks = tuple[int, int, int, int, int]

    def parts(state: _State) -> Peaks:
        line, pos, (a, b), cur, r = state
        # ``r`` at 0 costs nothing, so a program without a block pays no bit
        # for it; a count it keeps after a block was already paid on entry.
        block = bits(r) if r else 0
        return bits(line), bits(pos), bits(a) + bits(b), bits(cur), block

    start: _State = (0, 0, (0, 0), 0, 0)
    # A key also carries the variant of the slot a row is halfway through.
    front: dict[tuple[_State, int | None], set[Peaks]] = {(start, None): {parts(start)}}
    steps = worst = widest = 0
    while front:
        later: dict[tuple[_State, int | None], set[Peaks]] = {}
        for (state, inside), peaks in front.items():
            line, pos = state[0], state[1]
            ops, _, tail = variants[0][line]
            if pos == len(ops) and tail == line:
                # The halt step prints; the printed flag adds one bit.
                worst = max(worst, steps + 1)
                widest = max(widest, 1 + max(map(sum, peaks)))
                continue
            differs = pos < len(ops) and ops[pos] != variants[1][line][0][pos]
            choices = (inside,) if inside is not None else (0, 1) if differs else (0,)
            for bit in choices:
                after = _advance(state, variants[bit])
                now = parts(after)
                key = (after, bit if differs and inside is None else None)
                merged = later.setdefault(key, set())
                merged.update(
                    (
                        max(p[0], now[0]),
                        max(p[1], now[1]),
                        max(p[2], now[2]),
                        max(p[3], now[3]),
                        max(p[4], now[4]),
                    )
                    for p in peaks
                )
        front = {
            key: {
                p
                for p in peaks
                if not any(q != p and all(map(int.__ge__, q, p)) for q in peaks)
            }
            for key, peaks in later.items()
        }
        steps += 1
    return worst, widest
