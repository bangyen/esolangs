"""Retrograde Boolean generator: a native reversible conditional tree.

Input setters visit cells 0..n-1 once; zero is a forward-inert half-toggle
and one a toggle. The tree preserves these bits, toggles answer cell n for
one, then ends there.  Each conditional restores the pointer and entry
direction; entered on a zero, it leaves its input bit complemented.

A dense table instead stores two entries a cell and walks to the indexed
cell (:func:`lookup_layout`).  Where a signed sum of the inputs decides the
table, the program walks to one of the outputs by sum (:func:`_stepped`):
n=12 majority 200 chars.

Size:
    at most T+12*2^b+2*2^m+5(m+c)+6b+4 for the lookup of n inputs from n=2
    (b = max(1, (n-3)//2), m = n-b-1, c of the m walks conditional, 1 without
    an ignored input); n=10 random 1847: 1,160 chars.

Decisions:
    A symmetric table counts in unary, by position: nesting the literal
    idiom ``*{ }*`` computes the XNOR of its controls, not their AND, so a
    binary counter's carries need the branch idiom, a tree per counter bit.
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


def _test(one: str, zero: str) -> str:
    """Run ``one`` on a one and ``zero`` on a zero, keeping the pointer.

    The leading ``*`` that kept the bit is gone: the input's cell ends
    complemented, and no later test reads it.
    """
    # Equal arms ignore the input.  Entered on a zero, the zero arm comes first.
    return one if one == zero else f"{{{{*{zero}}}{{*{one}}}}}"


def _tree(truth_table: str) -> TemplateLayout:
    """Test the inputs in order; each leaf of a 1 toggles the cell past them."""
    n = len(truth_table).bit_length() - 1
    constant = constant_span_test(truth_table)
    prefix = (*(_INPUT, ">") * (n - 1), _INPUT)
    if constant(0, 1 << n):
        return layout_fragments((*prefix, ">" + "*" * int(truth_table[0])))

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

    return layout_fragments((*prefix, "<" * (n - 1) + tree(0, 0) + ">" * n))


#: On a 1 the walked cell moves ``k`` right and marks its fresh landing
#: cell 1; on a 0 it stays and the cell ends 0.  The branch idiom with a
#: one-arm that moves: its closing braces test only the landing cell.
_MOVE = "*{{*", "*}{*}}"

#: What leaves a cell's two rows: the first after a pass forward, the second after
#: a pass back and a third forward, where ``/`` toggles only forward and ``\`` only
#: backward.
_ROWS = {"00": "", "11": "*", "10": "/", "01": "\\"}


def _walk_offsets(m: int, c: int) -> tuple[list[int], int]:
    r"""Return where each of ``2^m`` rows ends, from ``-S``, and ``S``.

    A walked input's walk bit is its slot's bit XOR the cell it lands on.  The
    first ``m - c`` walk signed, ``{\>^k\}``: ``k = 2^(place-1)`` right on a
    0 and left on a 1, the landing cell the walk bit.  The last ``c`` move
    ``2^place`` right on a 0 only and land on the walk bit's complement.  Rows
    fill ``-S .. S + 2^c - 1`` once each; ``c`` covers every walked input after
    the last ignored one, so an ignored slot's ``<$>`` toggles a dead cell.
    """
    gap = (1 << (m - 1)) - (1 << (c - 1)) if m > c else 0
    offsets = []
    for row in range(1 << m):
        mark = offset = 0
        for place in range(m - 1, -1, -1):
            bit = (row >> place & 1) ^ mark
            if place >= c:
                offset += (1 << (place - 1)) * (1 - 2 * bit)
                mark = bit
            else:
                offset += (1 << place) * (1 - bit)
                mark = 1 - bit
        offsets.append(offset)
    if sorted(offsets) != list(range(-gap, gap + (1 << c))):
        raise AssertionError(f"walk of {m} inputs, {c} conditional, misses a row")
    return offsets, gap


def lookup_layout(truth_table: str) -> TemplateLayout:
    r"""Store two rows a cell and walk to the cell the inputs index.

    The first ``b = max(1, (k-3)//2)`` of the k essential inputs, two or more, sit
    in prefix cells and branch in code, entered on a zero; each arm writes only
    its block of ``2^m`` cells (``m = k - b - 1``) and ends one fresh cell on,
    marked 1 on the zero-arm, which is all its closing braces test.  The next
    input's slot sets the cell after, ``S`` on.  On a 1 ``{\}`` turns back there,
    over the blocks a second time to the ``{\}`` before the prefix, which bounces
    it forward over them a third time to the slot's cell again, 0 either way.
    Each remaining input's slot then sets the cell under the pointer and walks
    (:func:`_walk_offsets`); an ignored input's sets the cell behind it.  The
    program steps back over the block to the entry.  ``b`` is where ``13*2^b``,
    the branches, and ``2*2^m``, the steps, are near equal.
    """
    n = len(truth_table).bit_length() - 1
    kept = essential_inputs(truth_table, n)
    entries = read_at(truth_table, kept, n)
    k = len(kept)
    split = max(1, (k - 3) // 2)
    turn = kept[split]
    # Cell 0 is the turn's, so input i is at i + 1 and the blocks after them.
    first = turn + 1
    m = k - split - 1
    after = range(turn + 1, n)
    ignored = [i for i in after if i not in kept]
    # The last walked input moves conditionally, and every one after an ignored one.
    late = sum(i in kept and i > ignored[-1] for i in after) if ignored else 1
    conditional = min(m, max(1, late))
    offsets, gap = _walk_offsets(m, conditional)

    def cells(block: str) -> list[str]:
        half = len(block) // 2
        out = [""] * half
        for row, offset in enumerate(offsets):
            out[offset + gap] = _ROWS[block[row] + block[half + row]]
        return out

    def arm(block: str, depth: int, here: int) -> str:
        if depth == split:
            return ">" * (first - here) + ">".join(cells(block))
        half = len(block) // 2
        cell = kept[depth] + 1
        one = arm(block[half:], depth + 1, cell)
        zero = arm(block[:half], depth + 1, cell)
        return ">" * (cell - here) + "{{*" + zero + ">*}{*" + one + ">}}"

    # The blocks' cells, a mark a branch, and the slot's.
    back = (1 << m) + split
    parts: list[str | InputSlot] = [">", _INPUT] * turn
    parts += ["<" * turn + "{\\}" + arm(entries, 0, 0) + ">" * (1 + gap), _INPUT]
    parts.append("{\\}")
    for i in range(turn + 1, n):
        if i in kept:
            place = k - 1 - kept.index(i)
            if place >= conditional:
                step = "{\\" + ">" * (1 << place - 1) + "\\}"
            else:
                step = "{{*" + ">" * (1 << place) + "*}{*}}"
            parts += [_INPUT, step]
        else:
            parts += ["<", _INPUT, ">"]
    parts.append("<" * back)
    return layout_fragments(parts)


def _stepped(lookup: SignedSum) -> TemplateLayout:
    """Walk to the output for a signed sum of the inputs.

    The outputs by sum sit in the first cells.  Each slot then sets a fresh
    cell and :data:`_MOVE` steps its weight on a 1, or for a negative weight on
    a 0, its slot not toggled first; a further step leaves its mark, so the
    next slot is fresh too.  An ignored input's slot only steps on.
    """
    weights, _, outputs = lookup
    parts: list[str | InputSlot] = [
        ">".join("*" * (bit == "1") for bit in outputs) + ">"
    ]
    for weight in weights:
        test = _MOVE[0] if weight > 0 else _MOVE[0][1:]
        step = test + ">" * abs(weight) + _MOVE[1] + ">"
        parts += [_INPUT, step if weight else ">"]
    parts.append("<" * (len(weights) + len(outputs)))
    return layout_fragments(parts)


def retrograde(truth_table: str) -> str:
    """Return a template whose final current cell is the requested answer."""
    return retrograde_request(GenerationRequest(truth_table)).source


def retrograde_request(request: GenerationRequest) -> TemplateLayout:
    """Emit the shortest of the tree, the lookup and the sums."""
    table = request.table
    n = len(table).bit_length() - 1
    layouts = [_tree(table), *map(_stepped, signed_sums(input_weights(table, n)))]
    if len(essential_inputs(table, n)) > 1:
        layouts.append(lookup_layout(table))
    return min(layouts, key=lambda layout: len(layout.source))
