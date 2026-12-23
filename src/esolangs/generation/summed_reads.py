"""Subtract-and-branch programs that sum their reads into count cells.

:func:`subleq_summed` and :func:`sbleq_summed` weigh the inputs so that one
sum decides the table, and test the last cell of a cascade against each change
of its outputs.  :func:`subleq_classed` and :func:`sbleq_classed` count each
class of interchangeable inputs apart and test the counts class by class.
An ignored input is read and dropped.
"""

from collections.abc import Iterator
from itertools import pairwise
from typing import NamedTuple

from esolangs.generation.helpers import _ASCII_ONE, _ASCII_ZERO
from esolangs.generation.projection import (
    SignedSum,
    counted_lookup,
    essential_inputs,
    input_weights,
    read_at,
    signed_sum,
)


class _Cascade(NamedTuple):
    """Cells that end at a weighted sum, and the tests that read it.

    ``starts`` are the cells' first values and ``steps`` the subtractions in
    order: a cell (None drops an ignored input) and the cell it loses, None
    for the next input.  The last cell runs from 1 up over runs of equal
    outputs, the first ``first``: subtracting ``gaps`` in turn makes it not
    positive at the end of each.  ``folded`` leaves the first gap in the
    cell's start, so that the last subtraction is itself the first test.
    """

    starts: list[int]
    steps: list[tuple[int | None, int | None]]
    first: str
    gaps: list[int]
    folded: bool

    @property
    def tests(self) -> list[int]:
        """The gaps that need a subtraction of their own."""
        return self.gaps[self.folded :]

    @property
    def answers(self) -> list[str]:
        """The output each branch jumps to, then the one all fall through to."""
        other = {"0": "1", "1": "0"}[self.first]
        return [(self.first, other)[i % 2] for i in range(len(self.gaps) + 1)]


def _ratios(ratio: int) -> Iterator[int]:
    """Yield the prime factors of ``ratio``, least first."""
    prime = 2
    while ratio > 1:
        while ratio % prime == 0:
            yield prime
            ratio //= prime
        prime += 1


def _cascade(weights: list[int], outputs: str, sign: int) -> _Cascade | None:
    """Sum ``weights`` through a cell a size, or None where sizes do not divide.

    A size's cell loses the inputs of one sign, and a relay cell that lost
    the others; the next size's cell loses it once a unit of their ratio,
    which turns the sign.  Every cell starts so as to end at 1 or more, so no
    subtraction before the tests can branch.  ``sign`` is the first cell's.
    """
    sizes = sorted({abs(weight) for weight in weights if weight}, reverse=True)
    if any(above % below for above, below in pairwise(sizes)):
        return None
    levels = [(sizes[0], 0)]
    for above, below in pairwise(sizes):
        for ratio in _ratios(above // below):
            levels.append((levels[-1][0] // ratio, ratio))
    starts: list[int] = []
    highs: list[int] = []
    waiting: list[int] = []
    owner: dict[int, int] = {}
    merges: list[tuple[int, int, int]] = []

    def cell(inputs: list[int], sources: list[tuple[int, int]]) -> None:
        """Add a cell that loses ``inputs`` and each source so many times."""
        most = _ASCII_ONE * len(inputs) + sum(highs[at] * t for at, t in sources)
        least = _ASCII_ZERO * len(inputs) + sum(times for _, times in sources)
        owner.update(dict.fromkeys(inputs, len(starts)))
        merges.extend((len(starts), at, times) for at, times in sources)
        waiting.append(len(inputs) + sum(times for _, times in sources))
        starts.append(most + 1)
        highs.append(most + 1 - least)

    for size, ratio in levels:
        sources = [(len(starts) - 1, ratio)] if ratio else []
        if relayed := [i for i, w in enumerate(weights) if w * sign == size]:
            cell(relayed, [])
            sources.append((len(starts) - 1, 1))
        cell([i for i, w in enumerate(weights) if w * sign == -size], sources)
        sign = -sign
    steps: list[tuple[int | None, int | None]] = []
    for i in range(len(weights)):
        steps.append((owner.get(i), None))
        if i in owner:
            waiting[owner[i]] -= 1
        # A cell is lost as soon as it is whole; sources precede their cells.
        for merge in list(merges):
            into, whole, times = merge
            if not waiting[whole]:
                steps += [(into, whole)] * times
                waiting[into] -= times
                merges.remove(merge)
    if sign > 0:
        outputs = outputs[::-1]
    changes = [k for k, (a, b) in enumerate(pairwise(outputs), 1) if a != b]
    target, source = steps[-1]
    lost = _ASCII_ONE if source is None else highs[source]
    folded = target == len(starts) - 1 and changes[0] <= lost
    if folded:
        starts[-1] -= changes[0]
    gaps = [high - low for low, high in pairwise([0, *changes])]
    return _Cascade(starts, steps, outputs[0], gaps, folded)


def _cascades(table: str, n: int, limit: int) -> Iterator[_Cascade]:
    """Yield the cascades of both weighings, either sign first.

    A sum whose tests alone reach ``limit`` characters is skipped.
    """
    essential = essential_inputs(table, n)
    m = len(essential)
    reduced = read_at(table, essential, n)
    found = [SignedSum((1,), 0, reduced) if m == 1 else signed_sum(reduced, m)]
    if classes := counted_lookup(input_weights(reduced, m)):
        found.append(SignedSum(classes.weights, 0, classes.table))
    for weights, _, outputs in filter(None, found):
        # A test is three operands of a digit or more, each behind a space.
        if 6 * sum(a != b for a, b in pairwise(outputs)) >= limit:
            continue
        placed = dict(zip(essential, weights, strict=True))
        for sign in (1, -1):
            plan = _cascade([placed.get(i, 0) for i in range(n)], outputs, sign)
            if plan is not None:
                yield plan


def subleq_summed(table: str, n: int, limit: int) -> str | None:
    """The shortest Subleq cascade, or None where no weighing gives one.

    A read stores, so an input is a read into cell 5 and a subtraction.  A
    subtraction that cannot branch names 0, the shortest target.  Ignored
    inputs at the end are read into cell 1, spent by then, before the last
    subtraction, which so stays the first test.
    """
    spare = n - 1 - essential_inputs(table, n)[-1]
    plans = _cascades(table[:: 1 << spare], n - spare, limit)
    programs = (_subleq_cascade(plan, spare) for plan in plans)
    return min(programs, key=len, default=None)


def _subleq_cascade(plan: _Cascade, spare: int) -> str:
    constants = list(dict.fromkeys(plan.tests))
    held = 6 + len(plan.starts)
    code = held + len(constants)
    body: list[list[int]] = []
    for target, source in plan.steps:
        if source is None:
            body.append([-1, 5, 0])
        if target is not None:
            body.append([5 if source is None else 6 + source, 6 + target, 0])
    final = max(at for at, step in enumerate(body) if step[0] == -1)
    body[final + 1 : final + 1] = [[-1, 1, 0]] * spare
    last = held - 1
    body += [[held + constants.index(gap), last, 0] for gap in plan.tests]
    *jumps, through = plan.answers
    blocks = code + 3 * len(body)
    for step, answer in zip(body[len(body) - len(jumps) :], jumps, strict=True):
        step[2] = blocks + 6 * (answer != through)
    cells = [0, 0, code, _ASCII_ZERO, _ASCII_ONE, 0, *plan.starts, *constants]
    cells += [cell for step in body for cell in step]
    # The second block runs off the end, which halts.
    cells += [3 + int(through), -1, 0, 0, 0, -1, 4 - int(through), -1, 0]
    return " ".join(map(str, cells))


def sbleq_summed(table: str, n: int, limit: int) -> str | None:
    """The shortest S*bleq cascade, or None where no weighing gives one.

    A read subtracts in place, one instruction an input.  Jumps are
    indirect: a pointer cell a block jumped to, and one past the end.
    """
    programs = (_sbleq_cascade(plan) for plan in _cascades(table, n, limit))
    return min(programs, key=len, default=None)


def _sbleq_cascade(plan: _Cascade) -> str:
    constants = list(dict.fromkeys(plan.tests))
    held = 6 + len(plan.starts)
    # A store to -2 is dropped; cell 0 holds zero, so the byte stays positive.
    body = [
        [-2, 0, 0]
        if target is None
        else [6 + target, -2 if source is None else 6 + source, 0]
        for target, source in plan.steps
    ]
    body += [[held - 1, held + constants.index(gap), 0] for gap in plan.tests]
    *jumps, through = plan.answers
    jumped = list(dict.fromkeys(jumps))
    pointers = held + len(constants)
    halt = pointers + len(jumped)
    blocks = halt + 1 + 3 * len(body)
    for step, answer in zip(body[len(body) - len(jumps) :], jumps, strict=True):
        step[2] = pointers + jumped.index(answer)
    cells = [0, 0, 3, halt + 1, _ASCII_ZERO, _ASCII_ONE, *plan.starts, *constants]
    cells += [blocks + 6 * (answer != through) for answer in jumped]
    cells.append(blocks + 9)
    cells += [cell for step in body for cell in step]
    # The second block runs off the end; the first jumps there.
    cells += [-3, 4 + int(through), 0, 0, 0, halt, -3, 5 - int(through), 0]
    return " ".join(map(str, cells))


#: A count tree's node, its level and children; a child is a node or an answer.
type _Node = tuple[int, tuple[_Node | str, ...]]


def _class_tree(
    table: str, n: int
) -> tuple[tuple[int, ...], list[int], list[int], dict[_Node, list[int]], _Node] | None:
    """Each input's class weight, the weights and sizes by level, and the tree.

    None where no two inputs interchange or all do.  The answers by class
    counts (:func:`counted_lookup`) are a tree with one level a class; equal
    subtrees are one node, a node whose children agree is its child, and a
    node maps to the counts at which its child changes, highest first.
    """
    essential = essential_inputs(table, n)
    classes = counted_lookup(input_weights(table, n, essential=essential))
    if classes is None:
        return None
    weights, answers = classes
    digits = sorted({weight for weight in weights if weight}, reverse=True)
    if len(digits) < 2:
        return None
    sizes = [weights.count(digit) for digit in digits]
    nodes: dict[_Node, list[int]] = {}

    def resolve(level: int, part: str) -> _Node | str:
        if level == len(digits):
            return part
        step = digits[level]
        children = tuple(
            resolve(level + 1, part[at : at + step]) for at in range(0, len(part), step)
        )
        if len(set(children)) == 1:
            return children[0]
        nodes[level, children] = [
            c for c in range(sizes[level], 0, -1) if children[c] != children[c - 1]
        ]
        return level, children

    root = resolve(0, answers)
    assert not isinstance(root, str)
    return weights, digits, sizes, nodes, root


def subleq_classed(table: str, n: int) -> str | None:
    """The Subleq program counting each class of interchangeable inputs apart.

    None where :func:`_class_tree` is.  A class has its own count cell; a
    node tests its count against each of its changes, highest first,
    and its lowest child follows it or is jumped to.
    """
    if (tree := _class_tree(table, n)) is None:
        return None
    weights, digits, sizes, nodes, root = tree

    def gaps(node: _Node) -> list[int]:
        cuts = nodes[node]
        return [top[node[0]] - cuts[0], *(h - low for h, low in pairwise(cuts))]

    top = [0] * len(digits)
    for (level, _), cuts in nodes.items():
        top[level] = max(top[level], cuts[0])
    constants = sorted({gap for node in nodes for gap in gaps(node) if gap})
    counts = 6
    held = counts + len(digits)
    code = held + len(constants)
    starts = [_ASCII_ZERO * size + cut for size, cut in zip(sizes, top, strict=True)]
    cells: list[int | _Node | str] = [
        0,
        0,
        code,
        _ASCII_ZERO,
        _ASCII_ONE,
        0,
        *starts,
        *constants,
    ]
    for weight in weights:
        cells += [-1, 5, 0]
        if weight:
            cells += [5, counts + digits.index(weight), len(cells) + 3]
    placed: dict[_Node | str, int] = {}

    def place(node: _Node) -> None:
        placed[node] = len(cells)
        level, children = node
        for cut, gap in zip(nodes[node], gaps(node), strict=True):
            constant = held + constants.index(gap) if gap else 0
            cells.extend([constant, counts + level, children[cut]])
        low = children[0]
        if not isinstance(low, str) and low not in placed:
            place(low)
        else:
            cells.extend([0, 0, low])
        for child in children:
            if not isinstance(child, str) and child not in placed:
                place(child)

    place(root)
    placed["0"] = len(cells)
    placed["1"] = len(cells) + 6
    # The second block runs off the end, which halts.
    cells += [3, -1, 0, 0, 0, -1, 4, -1, 0]
    return " ".join(
        str(cell if isinstance(cell, int) else placed[cell]) for cell in cells
    )


def sbleq_classed(table: str, n: int) -> str | None:
    """The S*bleq program counting each class of interchangeable inputs apart.

    None where :func:`_class_tree` is.  A read subtracts from its class's
    cell, which starts at ``49g + 1`` for a class of ``g`` and so stays
    positive; a node's first test subtracts ``g + 1`` less its highest
    change.  Every jump goes through a pointer cell, one a target.
    """
    if (tree := _class_tree(table, n)) is None:
        return None
    weights, digits, sizes, nodes, root = tree

    def gaps(node: _Node) -> list[int]:
        cuts = nodes[node]
        return [sizes[node[0]] + 1 - cuts[0], *(h - low for h, low in pairwise(cuts))]

    constants = sorted({gap for node in nodes for gap in gaps(node)})
    counts = 6
    held = counts + len(digits)
    pointers = held + len(constants)
    # A non-integer cell is its target's pointer; code addresses are relative.
    code: list[int | _Node | str] = []
    for weight in weights:
        # A store to -2 is dropped; cell 0 holds zero, so the byte stays positive.
        code += [counts + digits.index(weight), -2, 0] if weight else [-2, 0, 0]
    placed: dict[_Node | str, int] = {}

    def place(node: _Node) -> None:
        placed[node] = len(code)
        level, children = node
        for cut, gap in zip(nodes[node], gaps(node), strict=True):
            code.extend([counts + level, held + constants.index(gap), children[cut]])
        low = children[0]
        if not isinstance(low, str) and low not in placed:
            place(low)
        else:
            code.extend([0, 0, low])
        for child in children:
            if not isinstance(child, str) and child not in placed:
                place(child)

    place(root)
    placed["0"] = len(code)
    placed["1"] = len(code) + 6
    # The second block runs off the end; the first jumps there.
    code += [-3, 4, 0, 0, 0, "end", -3, 5, 0]
    placed["end"] = len(code)
    targets = list(dict.fromkeys(cell for cell in code if not isinstance(cell, int)))
    start = pointers + len(targets)
    starts = [_ASCII_ONE * size + 1 for size in sizes]
    cells = [0, 0, 3, start, _ASCII_ZERO, _ASCII_ONE, *starts, *constants]
    cells += [start + placed[target] for target in targets]
    cells += [
        cell if isinstance(cell, int) else pointers + targets.index(cell)
        for cell in code
    ]
    return " ".join(map(str, cells))
