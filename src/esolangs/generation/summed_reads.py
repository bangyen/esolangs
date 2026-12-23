"""Subtract-and-branch programs that sum their reads into one count cell.

A table symmetric in its essential inputs is its outputs by one-count.  The
count cell starts at ``48m + cut`` for the ``m`` essential inputs and the
highest count ``cut`` at which the output changes, and each essential byte is
subtracted from it: ``cut - ones``, not positive from ``cut`` ones up.  A
test a lower change subtracts the gap and branches the same way; fewer ones
than every change fall through.  An ignored input is read and dropped.
"""

from itertools import pairwise

from esolangs.generation.helpers import _ASCII_ONE, _ASCII_ZERO
from esolangs.generation.lookup import counted_outputs
from esolangs.generation.projection import (
    counted_lookup,
    essential_inputs,
    input_weights,
    read_at,
)

#: A count tree's node, its level and children; a child is a node or an answer.
type _Node = tuple[int, tuple[_Node | str, ...]]


def _counted(table: str, n: int) -> tuple[list[bool], str, list[int]] | None:
    """Which inputs count, the outputs by count, and its changes, highest first."""
    essential = essential_inputs(table, n)
    outputs = counted_outputs(read_at(table, essential, n), len(essential))
    if outputs is None:
        return None
    cuts = [c for c in range(len(essential), 0, -1) if outputs[c] != outputs[c - 1]]
    return [i in essential for i in range(n)], outputs, cuts


def subleq_summed(table: str, n: int) -> str | None:
    """The Subleq program, or None where the table is not symmetric.

    A read stores, so an essential input is a read into cell 6 and a
    subtraction from the count in cell 5.  The last subtraction is the first
    test where the last input is essential; else cell 0's zero is subtracted.
    """
    if (plan := _counted(table, n)) is None:
        return None
    used, outputs, cuts = plan
    folded = used[-1]
    steps = [high - low for high, low in pairwise(cuts)]
    constants = list(dict.fromkeys(steps))
    code = 7 + len(constants)
    blocks = code + 3 * (n + sum(used)) + 3 * (len(cuts) - folded)

    def block(count: int) -> int:
        return blocks + 6 * (outputs[count] != outputs[0])

    start = _ASCII_ZERO * sum(used) + cuts[0]
    cells = [0, 0, code, _ASCII_ZERO, _ASCII_ONE, start, 0, *constants]
    for keep in used:
        cells += [-1, 6, 0]
        if keep:
            cells += [6, 5, len(cells) + 3]
    if folded:
        cells[-1] = block(cuts[0])
    else:
        cells += [0, 5, block(cuts[0])]
    for cut, step in zip(cuts[1:], steps, strict=True):
        cells += [7 + constants.index(step), 5, block(cut)]
    low = int(outputs[0])
    # The second block runs off the end, which halts.
    cells += [3 + low, -1, 0, 0, 0, -1, 4 - low, -1, 0]
    return " ".join(map(str, cells))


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
    node tests its count against its changes as :func:`subleq_summed` does,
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


def sbleq_summed(table: str, n: int) -> str | None:
    """The S*bleq program, or None where the table is not symmetric.

    A read subtracts in place, one instruction an input.  The count must stay
    positive until the last read, whose branch is the first test: ``cut + 49
    > m`` holds below 50 inputs.  Where the last input is ignored the count
    starts at ``49m + 1`` instead and the first test is its own instruction.
    Jumps are indirect: a pointer cell a block jumped to, and one past the end.
    """
    if (plan := _counted(table, n)) is None:
        return None
    used, outputs, cuts = plan
    m = sum(used)
    folded = used[-1] and m < 50
    steps = [high - low for high, low in pairwise(cuts)]
    start = _ASCII_ZERO * m + cuts[0]
    if not folded:
        steps.insert(0, m + 1 - cuts[0])
        start = _ASCII_ONE * m + 1
    constants = list(dict.fromkeys(steps))
    jumped = list(dict.fromkeys(outputs[cut] for cut in cuts))
    pointers = 7 + len(constants)
    halt = pointers + len(jumped)
    blocks = halt + 1 + 3 * n + 3 * len(steps)
    end = blocks + 9
    cells = [0, 0, 3, halt + 1, _ASCII_ZERO, _ASCII_ONE, start, *constants]
    cells += [blocks + 6 * (bit != outputs[0]) for bit in jumped]
    cells.append(end)
    for keep in used:
        # A store to -2 is dropped; cell 0 holds zero, so the byte stays positive.
        cells += [6, -2, 0] if keep else [-2, 0, 0]
    if folded:
        cells[-1] = pointers + jumped.index(outputs[cuts[0]])
    for cut, step in zip(cuts[folded:], steps, strict=True):
        cells += [6, 7 + constants.index(step), pointers + jumped.index(outputs[cut])]
    low = int(outputs[0])
    # The second block runs off the end; the first jumps there.
    cells += [-3, 4 + low, 0, 0, 0, halt, -3, 5 - low, 0]
    assert len(cells) == end
    return " ".join(map(str, cells))
