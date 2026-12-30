r"""Retrograde Boolean generator: a reversible circuit on fixed cells, run and run back.

Input setters visit cells 0..n-1 once; zero is ``\``, a backward half-toggle,
and one ``/``, a forward one.  Every route below then computes on cells whose
places the code fixes: each conditional restores the pointer, so the answer
lands on a fixed cell whatever the input.  Three routes race on length:

* the tree (:func:`_tree_parts`): a conditional an input, a leaf of a 1
  toggling the answer cell n;
* the lookup (:func:`_lookup_parts`): the first inputs branch in code, each
  leaf writing its block's algebraic normal form, and the last ``m`` fold it
  (:func:`_fold`), so the block's first cell ends the answer;
* the sum (:func:`_summed_parts`): a one-hot count, moved its weight for each
  input that counts, then the outputs by count XORed onto the answer cell.

Bennett's trick cleans up (:func:`_cleaned`): ``{`` before the setters, then at
the answer cell a reflector (:data:`_REFLECT`, :data:`_REFLECT_WEST`) copies the
answer to the fresh cell beside it and turns the run back.  The route runs in
reverse, undoing itself, the answer cell only ever toggled, so it ends 1; each
setter undone leaves its cell 1; ``{`` on cell 0's 1 jumps past its ``}``, and
the program walks to the copy.  The tape ends ``1 ... 1 1 [a]`` (tree, sum) or
``1 ... 1 [a] 1`` (lookup), the direction forward, whatever the input.

Size:
    the tree, 7 more and n+2 for the walk; the lookup at most
    T + |ANF| + 13*2^b + (2m+9)*2^m + n^2 for ``b = n - m`` branching inputs;
    n=10 random 1847: 2,995 chars.

Decisions:
    A walk to the answer cannot clean up: its copy lands where the walk ends,
    which the input decides.  So the lookup folds the table to a fixed cell
    instead of walking to its row, and the sum moves a one-hot count instead
    of the pointer (two final dumps, docs/limitations.md).
"""

from esolangs.generation.helpers import constant_span_test
from esolangs.generation.projection import (
    SignedSum,
    essential_inputs,
    input_weights,
    read_at,
    signed_sums,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.languages.retrograde.descriptor import PAIR

_INPUT = InputSlot(1, PAIR)


def _test(one: str, zero: str = "") -> str:
    """Run ``one`` on a one and ``zero`` on a zero, keeping the pointer.

    The leading ``*`` that kept the bit is gone: the input's cell ends
    complemented, and no later test reads it.
    """
    # Equal arms ignore the input.  Entered on a zero, the zero arm comes first.
    return one if one == zero else f"{{{{*{zero}}}{{*{one}}}}}"


def _branch(zero: str, one: str) -> str:
    """Run ``zero`` or ``one``, both ending one cell short of a fresh cell, onto it.

    The zero-arm marks the fresh cell 1, the only cell its closing braces test,
    so the arms need not come back.  Equal arms ignore the input.
    """
    return zero + ">" if zero == one else f"{{{{*{zero}>*}}{{*{one}>}}}}"


def _move(here: int, there: int) -> str:
    return (">" if there > here else "<") * abs(there - here)


def _xor(far: int) -> str:
    """Toggle the cell ``far`` away (west if negative) if the cell here is 1.

    The page's conditional: the braces only ever read the cell here.
    """
    go, back = (">", "<") if far > 0 else ("<", ">")
    return f"*{{{{*{go * abs(far)}*{back * abs(far)}}}{{*}}}}"


def _prefix(n: int) -> list[str | InputSlot]:
    """The setters on cells 0..n-1, from left to right."""
    return [*(_INPUT, ">") * (n - 1), _INPUT]


def _tree_parts(truth_table: str) -> list[str | InputSlot]:
    """The tree's setters and code; it ends on its answer cell, n."""
    n = len(truth_table).bit_length() - 1
    constant = constant_span_test(truth_table)
    prefix = _prefix(n)
    if constant(0, 1 << n):
        return [*prefix, ">" + "*" * int(truth_table[0])]

    def tree(depth: int, start: int) -> str:
        size = 1 << n - depth
        if size == 1 or constant(start, start + size):
            far = n - depth
            return ">" * far + "*" + "<" * far if truth_table[start] == "1" else ""
        zero, one = (
            f">{half}<" if half else ""
            for half in (tree(depth + 1, start), tree(depth + 1, start + size // 2))
        )
        return _test(one, zero)

    return [*prefix, "<" * (n - 1) + tree(0, 0) + ">" * n]


def _tree(truth_table: str) -> TemplateLayout:
    """The bare tree, before the cleanup wraps it."""
    return layout_fragments(_tree_parts(truth_table))


def _anf(block: str) -> list[int]:
    """The block's algebraic normal form: bit ``S`` of the XOR of ANDs over ``S``.

    Bit ``j`` of a row's place in the block is input ``m - 1 - j`` of the block's.
    """
    form = [int(bit) for bit in block]
    for j in range(len(form).bit_length() - 1):
        for at in range(len(form)):
            if at >> j & 1:
                form[at] ^= form[at ^ (1 << j)]
    return form


def _fold(blocks: list[list[int]], n: int, cells: list[int], start: int) -> str:
    """Fold the block on cells n+1.. to its first cell, from cell ``start``.

    For bit ``j`` (the input on ``cells[-1 - j]``), if its input is 1, cell
    ``k`` (a multiple of ``2^(j+1)``) takes the XOR of cell ``k + 2^j``: the
    first cell ends the XOR of the form's bits over the inputs' subsets, the
    table's row.  A step is left out where no block has a bit under it.  Ends
    on the first cell.
    """
    region, size = n + 1, len(blocks[0])
    here, code = start, []
    for j, cell in enumerate(reversed(cells)):
        step = 1 << j
        reads = [
            k
            for k in range(step, size, 2 * step)
            if any(any(block[k : k + step]) for block in blocks)
        ]
        if not reads:
            continue
        arm, at = [_move(cell, region)], region
        for k in reads:
            arm += _move(at, region + k), _xor(-step)
            at = region + k
        arm.append(_move(at, cell))
        code.append(_move(here, cell) + _test("".join(arm)))
        here = cell
    return "".join(code) + _move(here, region)


def _lookup_parts(truth_table: str, m: int) -> list[str | InputSlot]:
    """The table's blocks of ``2^m`` rows, picked in code and folded on cells n+1...

    The table is read at its essential inputs only.  The first ``b`` of them
    branch (:func:`_branch`); a leaf writes its block's form (:func:`_anf`) a
    cell a bit from cell n+1, and the arms end on fresh cells past it, one a
    level.  The last ``m`` fold the block (:func:`_fold`); cell n stays zero
    for the copy.
    """
    n = len(truth_table).bit_length() - 1
    kept = essential_inputs(truth_table, n)
    table = read_at(truth_table, kept, n)
    m = min(m, len(kept))
    b, size = len(kept) - m, 1 << m
    blocks = [_anf(table[p * size : (p + 1) * size]) for p in range(1 << b)]
    region = n + 1

    def node(depth: int, p: int, here: int) -> str:
        if depth == b:
            return _move(here, region) + "".join("*" * bit + ">" for bit in blocks[p])
        cell = kept[depth]
        zero, one = (node(depth + 1, 2 * p + c, cell) for c in (0, 1))
        return _move(here, cell) + _branch(zero, one)

    fold = _fold(blocks, n, kept[b:], region + size + b)
    return [*_prefix(n), "<" * (n - 1) + node(0, 0, 0) + fold]


def _summed_parts(n: int, summed: SignedSum) -> list[str | InputSlot]:
    """A one-hot count on cells n+2.., moved for each input, read onto cell n.

    An input of weight ``w`` moves the count ``|w|`` up on a 1 (a 0 if ``w``
    is negative): each cell it may be on, from the top, XORs onto the cell
    ``|w|`` up and back, that cell zero until then.  Then each count whose
    output is 1 XORs onto cell n, which ends the answer; n+1 stays zero.
    """
    count = n + 2
    code, here = [_move(0, count) + "*"], count
    reach = [0]
    for i, weight in enumerate(summed.weights):
        if not weight:
            continue
        far = abs(weight)
        arm, at = [_move(i, count)], count
        for c in reversed(reach):
            arm += _move(at, count + c), _xor(far), ">" * far, _xor(-far)
            at = count + c + far
        arm.append(_move(at, i))
        moved = "".join(arm)
        code.append(_move(here, i) + (_test(moved) if weight > 0 else _test("", moved)))
        here = i
        reach = sorted({*reach, *(c + far for c in reach)})
    for c in reach:
        if summed.outputs[c] == "1":
            code.append(_move(here, count + c) + _xor(n - count - c))
            here = count + c
    return [*_prefix(n), "<" * (n - 1) + "".join(code) + _move(here, n)]


def _summed_floor(summed: SignedSum) -> int:
    """At most what :func:`_summed_parts` writes: 5|w| + 18 a reachable count."""
    floor, reach = 0, {0}
    for weight in summed.weights:
        if weight:
            floor += len(reach) * (5 * abs(weight) + 18)
            reach |= {c + abs(weight) for c in reach}
    return floor


def retrograde(truth_table: str) -> str:
    """Return a template whose final current cell is the requested answer."""
    return retrograde_request(GenerationRequest(truth_table)).source


#: Entered forward on the answer cell a, the cell past it zero: turns the run
#: back with that cell a and the answer cell 1 XOR a, then closes the ``{`` on
#: cell 0.  The shortest reflector that keeps a: no string of the seven commands
#: to five long does, and of six only this and ``{>\<*}``.
_REFLECT = "{*>\\<}}"
#: :data:`_REFLECT` mirrored: the copy goes to the cell before the answer's.
_REFLECT_WEST = "{*<\\>}}"


def _cleaned(
    parts: list[str | InputSlot], copy: int, *, west: bool = False
) -> TemplateLayout:
    r"""Run ``parts``, copy its answer on, run it back, and walk to the copy.

    ``{`` opens on cell 0, still zero.  The route run in reverse undoes its
    tests and toggles, so the answer cell ends 1, and each setter undone turns
    its cell to 1: ``\`` toggles backward and ``/`` only forward.  ``{`` then
    reads cell 0's 1 and jumps past its ``}``, forward, to the walk to the copy
    on cell ``copy``.
    """
    reflect = _REFLECT_WEST if west else _REFLECT
    return layout_fragments(("{", *parts, reflect + ">" * copy))


def _splits(n: int) -> range:
    """The lookup's folded inputs ``m`` raced, n/2 - 2 to n/2 + 1.

    The shortest of every split, n=4..12 over the 12 benchmark tables, lies in
    this band; outside it the blocks or the branches double.
    """
    return range(max(0, n // 2 - 2), min(n, n // 2 + 1) + 1)


def retrograde_request(request: GenerationRequest) -> TemplateLayout:
    """Emit the shortest of the tree, the lookup at each split and the sums."""
    table = request.table
    n = len(table).bit_length() - 1
    layouts = [_cleaned(_tree_parts(table), n + 1)]
    if len(set(table)) > 1:
        layouts += [_cleaned(_lookup_parts(table, m), n, west=True) for m in _splits(n)]
        best = min(len(layout.source) for layout in layouts)
        # A sum that cannot be the shortest is not written.
        layouts += [
            _cleaned(_summed_parts(n, summed), n + 1)
            for summed in signed_sums(input_weights(table, n))
            if _summed_floor(summed) < best
        ]
    return min(layouts, key=lambda layout: len(layout.source))
