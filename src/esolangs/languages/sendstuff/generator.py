"""SendStuff Boolean program generator: a shared diagram or one constant.

Distinct subtables share named nodes; the single-use root is anonymous.
Definitions precede their users.  A node is an
``Input``, which reads the next ``0`` (48) or ``1`` (49) whatever it
receives; ``Subtract 49`` passes only a 1, and ``Divide 48`` (48 // 48 is
1, 48 // 49 is 0) then ``Subtract 1`` only a 0, so each bit reaches one
child.  The macros ``!o`` and ``!z`` write the two branches and ``!y`` an ``Input``
with its ``!o`` (-19% to -22% at n=7..10 on random tables).  A node whose
halves agree reads its bit and sends on; a constant subtable is a chain
reading the remaining inputs into ``Constant 48`` or ``49`` and Output.
Names are the 64 name characters, the most-referenced node first, so
most nodes take one; a macro argument ends at ``!``, so ``!z`` needs no
space before it.
Last-input identity and negation use the constant reader with a unary tail.

From seven inputs, where shorter, one ``InputNumber`` reads them all and
the table is one constant (``_constant.py``).

Size:
    O(T) size and build time: at most T - 1 diagram nodes and 2n chain nodes,
    or 5 digits per 16 rows;
    n=8 constant zero: 87 chars; n=10 parity: 339 chars, n=10 random 1847: 1,153 chars.
    Last-input identity/negation: 8n+9 / 8n+30 chars.
"""

from collections import Counter

from esolangs.generation.decision import decision_layers
from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.token_balance import balanced_token_width
from esolangs.generation.wrap import _join_tokens, _tokens, balance_score
from esolangs.languages.sendstuff._constant import constant_table, split_constant
from esolangs.languages.sendstuff.descriptor import WORDS
from esolangs.runtime._program import Program

_MACROS = "@o(>(Subtract 49>%))@z(>(Divide 48>(Subtract 1>%)))@y(Input!o %)"
#: Every name character the parser takes but ``$``, which macros rewrite.
_NAME_CHARS = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ_."


def _short(rank: int) -> str:
    """The ``rank``-th name in length-then-alphabet order: 64 of one char first."""
    out = _NAME_CHARS[rank % 64]
    rank //= 64
    while rank:
        rank -= 1
        out = _NAME_CHARS[rank % 64] + out
        rank //= 64
    return out


def sendstuff(truth_table: str) -> str:
    """Build a SendStuff program printing ``truth_table[row]`` for the inputs."""
    n = _validate_truth_table(truth_table)
    candidates = [_diagram(truth_table, n)]
    if n >= 7:
        candidates.append(constant_table(truth_table, n, list(range(n))))
        used = essential_inputs(truth_table, n)
        # Dropping an ignored input costs more than halving a short constant saves.
        if 7 <= len(used) < n:
            inner = read_at(truth_table, used, n)
            candidates.append(constant_table(inner, n, used))
    return min(candidates, key=len)


def _diagram(truth_table: str, n: int) -> str:
    constant = truth_table.count(truth_table[0]) == len(truth_table)
    last_input = not constant and truth_table == truth_table[:2] * (
        len(truth_table) // 2
    )
    if constant or last_input:
        # Last-input unary families share the reader, preserving every read.
        tail = (
            ("(Divide 48>(Add 48>(Output)))" if truth_table[0] == "1" else "(Output)")
            if last_input
            else f"(Constant {48 + int(truth_table[0])}>(Output))"
        )
        return ">" + "(Input>" * n + tail + ")" * n
    diagram = decision_layers(truth_table)
    # Name the most-referenced nodes first, from the 64 name characters.
    uses: Counter[tuple[int, int]] = Counter()
    for depth, layer in enumerate(diagram.children):
        for zero, one in layer.values():
            uses.update({(depth + 1, zero), (depth + 1, one)})
    keys = [
        (depth + 1, child)
        for depth, layer in enumerate(diagram.children)
        for pair in layer.values()
        for child in pair
    ]
    ranked = sorted(dict.fromkeys(keys), key=lambda key: -uses[key])
    names = {key: _short(rank) for rank, key in enumerate(ranked)}

    def name(depth: int, node: int) -> str:
        return names.get((depth, node), "")

    # Definitions precede users, retaining the analysis's leftmost order.
    levels: list[list[str]] = []
    for depth, layer in enumerate(diagram.children):
        level = []
        for node, (zero, one) in layer.items():
            here = name(depth, node)
            if zero == one:
                body = f"Input>{name(depth + 1, zero)}"
            else:
                # A macro argument ends at ``!``, so no space precedes ``!z``.
                body = f"!y {name(depth + 1, one)}!z {name(depth + 1, zero)}"
            level.append(f"|{here}({body})")
        levels.append(level)
    leaves = dict.fromkeys(
        child for pair in diagram.children[-1].values() for child in pair
    )
    levels.append([f"|{name(n, bit)}(Constant {48 + bit}>(Output))" for bit in leaves])
    nodes = [node for level in reversed(levels) for node in level]
    # The root has one reference and is already last in parser order.
    root = nodes.pop()
    body = root[2:-1]
    return "".join([_MACROS, *nodes, ">(", body, ")"])


#: Break between words: a newline inside ``>17``, ``>%`` or ``!o`` splits a name.


def sendstuff_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return sendstuff(request.table)


def sendstuff_balance_request(request: BalanceRequest) -> Program:
    """Fold between words, a long constant first spelled in macros."""
    default = request.text_source()
    source = split_constant(default) if "InputNumber" in default else default
    tokens = _tokens(source, WORDS)
    folded = _join_tokens(tokens, balanced_token_width(tokens), "")
    return min(default, folded, key=balance_score)
