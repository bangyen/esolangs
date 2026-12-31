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
* the count (:func:`_counted_parts`): a binary register, which each input
  that counts adds its weight to, then a tree over the register's bits.

Bennett's trick cleans up (:func:`_cleaned`): ``{`` before the setters, then at
the answer cell a reflector (:data:`_REFLECT`, :data:`_REFLECT_WEST`) copies the
answer to the fresh cell beside it and turns the run back.  The route runs in
reverse, undoing itself, the answer cell only ever toggled, so it ends 1; each
setter undone leaves its cell 1; ``{`` on the first setter's 1 jumps past its
``}``, and the program walks to the copy, clearing each 1 it passes.  The route
starts as many cells west of the origin as the copy lies east of the first
setter, so the copy is the origin and the tape ends ``[a]``, the direction
forward, for every table at every n (docs/limitations.md, two final outputs).

Size:
    the tree, 7 more and 3n+3 for the shift and the walk; the lookup at most
    T + |ANF| + 13*2^b + (2m+9)*2^m + n^2 for ``b = n - m`` branching inputs;
    the count about 8 + 2d + 10c an input, ``d`` its distance to the register
    and ``c`` its carry levels, and its readout tree; n=10 random 1847: 3,018
    chars (the lookup).

Decisions:
    A walk to the answer cannot clean up: its copy lands where the walk ends,
    which the input decides.  So the lookup folds the table to a fixed cell
    instead of walking to its row, and the count adds to a register instead
    of moving the pointer (two final dumps, docs/limitations.md).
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


def _sums(summed: SignedSum) -> list[int]:
    """Every sum the inputs reach, ``sum - low``, in order."""
    reach = 1
    for weight in summed.weights:
        reach |= reach << abs(weight)
    return [c for c in range(reach.bit_length()) if reach >> c & 1]


def _period(summed: SignedSum, sums: list[int]) -> int:
    """The fewest low bits of the sum that fix the answer at every reached sum."""
    outputs = summed.outputs
    for bits in range(sums[-1].bit_length()):
        seen: dict[int, str] = {}
        if all(
            seen.setdefault(c % (1 << bits), outputs[c]) == outputs[c] for c in sums
        ):
            return bits
    return sums[-1].bit_length()


def _readout(summed: SignedSum) -> tuple[int, dict[int, str]]:
    """The register's bits and the answer at each value it may hold."""
    sums = _sums(summed)
    bits = _period(summed, sums)
    return bits, {c % (1 << bits): summed.outputs[c] for c in sums}


def _increment(j: int, bits: int, reach: set[int], s: int) -> str:
    """Add ``2^s`` to a register entered and left on bit ``j`` (``j >= s``).

    ``{{*}{*A}}`` complements the bit it tests, which is the increment's own
    toggle, and runs ``A``, the carry, where the bit was 1.  A bit no reachable
    value carries out of is toggled alone.
    """
    mask = ((1 << (j + 1)) - 1) ^ ((1 << s) - 1)
    if j == bits - 1 or not any(c & mask == mask for c in reach):
        return "*"
    return f"{{{{*}}{{*>{_increment(j + 1, bits, reach, s)}<}}}}"


def _counted_parts(n: int, summed: SignedSum) -> list[str | InputSlot]:
    """A binary count on cells n+2.., added to for each input, read onto cell n.

    An input of weight ``w`` adds ``|w|`` on a 1 (a 0 if ``w`` is negative),
    a set bit at a time (:func:`_increment`).  Only the low bits that fix the
    answer are kept (:func:`_period`), the carries out of them dropped.  A
    tree over them, from the top, toggles cell n, which ends the answer; n+1
    stays zero.
    """
    register = n + 2
    bits, value = _readout(summed)
    mod = 1 << bits
    code: list[str] = []
    here, reach = 0, {0}
    for i, weight in enumerate(summed.weights):
        if not abs(weight) % mod:
            continue
        arm: list[str] = []
        at, moved = i, set(reach)
        for s in range(bits):
            if abs(weight) >> s & 1:
                arm += _move(at, register + s), _increment(s, bits, moved, s)
                at = register + s
                moved = {(c + (1 << s)) % mod for c in moved}
        arm.append(_move(at, i))
        body = "".join(arm)
        code.append(_move(here, i) + (_test(body) if weight > 0 else _test("", body)))
        here = i
        reach |= moved

    def tree(j: int, low: int) -> str:
        """Bits above ``j`` fixed: the values ``low`` to ``low + 2^(j+1) - 1``."""
        seen = {value[c] for c in range(low, low + (1 << j + 1)) if c in value}
        if len(seen) <= 1:
            far = j + 2
            return "<" * far + "*" + ">" * far if seen == {"1"} else ""
        zero, one = (
            f"<{half}>" if (half := tree(j - 1, low + c * (1 << j))) else ""
            for c in (0, 1)
        )
        return _test(one, zero)

    code.append(_move(here, register + bits - 1) + tree(bits - 1, 0))
    return [*_prefix(n), "<" * (n - 1) + "".join(code) + _move(register + bits - 1, n)]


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
    r"""Run ``parts`` ``copy`` cells west of the origin and end on the copy, there.

    ``{`` opens on the first setter's cell, still zero.  The route run in
    reverse undoes its tests and toggles, so the answer cell ends 1, and each
    setter undone turns its cell to 1: ``\`` toggles backward and ``/`` only
    forward.  ``{`` then reads that cell's 1 and jumps past its ``}``, forward,
    to the walk east, which clears every cell before the copy; the lookup's
    answer cell lies past it and is cleared last.  Only the copy is left.
    """
    reflect = _REFLECT_WEST if west else _REFLECT
    tail = ">*<" if west else ""
    return layout_fragments(("<" * copy + "{", *parts, reflect + "*>" * copy + tail))


def _splits(n: int) -> range:
    """The lookup's folded inputs ``m`` raced, n/2 - 2 to n/2 + 1.

    The shortest of every split, n=4..12 over the 12 benchmark tables, lies in
    this band; outside it the blocks or the branches double.
    """
    return range(max(0, n // 2 - 2), min(n, n // 2 + 1) + 1)


def retrograde_request(request: GenerationRequest) -> TemplateLayout:
    """Emit the shortest of the tree, the lookup at each split and the counts."""
    table = request.table
    n = len(table).bit_length() - 1
    layouts = [_cleaned(_tree_parts(table), n + 1)]
    if len(set(table)) > 1:
        layouts += [_cleaned(_lookup_parts(table, m), n, west=True) for m in _splits(n)]
        layouts += [
            _cleaned(_counted_parts(n, summed), n + 1)
            for summed in signed_sums(input_weights(table, n))
        ]
    return min(layouts, key=lambda layout: len(layout.source))
