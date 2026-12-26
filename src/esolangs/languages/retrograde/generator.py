"""Retrograde Boolean generator: a native reversible conditional tree.

Input setters visit cells 0..n-1 once; zero is a forward-inert half-toggle
and one a toggle. The tree preserves these bits, toggles answer cell n for
one, then ends there.  Each conditional restores its input bit, pointer and
entry direction.

A dense table instead stores two entries a cell and walks to the indexed
cell (:func:`lookup_layout`).  Where a signed sum of the inputs decides the
table, the program walks to one of the outputs by sum (:func:`_stepped`):
n=12 majority 200 chars.

Size:
    at most T+13*2^b+3*2^m+11m+6b+4 for the lookup of n inputs from n=2
    (b = max(1, (n-3)//2), m = n-b-1); n=10 random 1847: 1,274 chars.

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
    """Run ``one`` on a one and ``zero`` on a zero, keeping bit and pointer."""
    # Equal arms ignore the input.
    return one if one == zero else f"*{{{{*{one}}}{{*{zero}}}}}"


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
#: one more backward, where ``/`` does nothing and ``\`` toggles.
_ROWS = {"00": "", "11": "/", "10": "*", "01": "\\"}


def _walked(block: str) -> list[str]:
    """Return the cells of ``block``, two rows each, in the order a walk lands on them.

    A walked input moves when its bit differs from the cell it lands on, which is
    1 exactly after a move, and at first the input that picks the row: walk bit
    ``i`` is the XOR of that one and the block's index bits through ``i``.
    """
    half = len(block) // 2
    # Cell c holds the row whose prefix XOR is c: the Gray code of c.
    rows = [c ^ (c >> 1) for c in range(half)]
    return [_ROWS[block[row] + block[half + (row ^ half // 2)]] for row in rows]


def lookup_layout(truth_table: str) -> TemplateLayout:
    r"""Store two rows a cell and walk to the cell the inputs index.

    The first ``b = max(1, (k-3)//2)`` of the k essential inputs, two or more, sit
    in prefix cells and branch in code; each arm writes only its block of ``2^m``
    cells (``m = k - b - 1``) and ends one fresh cell on, marked 1 on the one-arm,
    which is all its closing braces test.  The next input's slot sets the cell
    after.  On a 1 ``{\}`` turns back there, over the blocks a second time to the
    0 before the prefix; that is toggled, so its brace jumps past the turn, and
    :data:`_MOVE` returns to the slot's cell.  Each remaining input's slot then
    toggles the cell under the pointer and :data:`_MOVE` moves ``2^place`` cells
    on a 1.  The program steps back over the block to the entry.  ``b`` is where
    ``13*2^b``, the branches, and ``3*2^m``, the steps, are near equal.
    """
    n = len(truth_table).bit_length() - 1
    kept = essential_inputs(truth_table, n)
    entries = read_at(truth_table, kept, n)
    k = len(kept)
    split = max(1, (k - 3) // 2)
    turn = kept[split]
    # Cell 0 is the turn's, so input i is at i + 1 and the blocks after them.
    first = turn + 1

    def arm(block: str, depth: int, here: int) -> str:
        if depth == split:
            return ">" * (first - here) + ">".join(_walked(block))
        half = len(block) // 2
        cell = kept[depth] + 1
        return (
            ">" * (cell - here)
            + _MOVE[0]
            + arm(block[half:], depth + 1, cell)
            + ">"
            + _MOVE[1][:4]
            + arm(block[:half], depth + 1, cell)
            + ">}}"
        )

    # The blocks' cells, a mark a branch, and the slot's.
    back = (1 << k - split - 1) + split
    parts: list[str | InputSlot] = [">", _INPUT] * turn
    parts += ["<" * turn + "{\\" + arm(entries, 0, 0) + ">", _INPUT]
    # The cell moved to holds a 1 already: its slot was passed twice.
    parts.append("{\\}}" + _MOVE[0] + ">" * (first + back) + _MOVE[1][1:])
    for i in range(turn + 1, n):
        if i in kept:
            place = k - 1 - kept.index(i)
            parts += [_INPUT, _MOVE[0] + ">" * (1 << place) + _MOVE[1]]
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
