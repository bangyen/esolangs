"""SendStuff Boolean program generator: a shared diagram, one constant or one test.

Distinct subtables share named nodes; the root is anonymous.  Definitions
precede their users.  A node is an ``Input``, which reads the next ``0`` (48)
or ``1`` (49) whatever it receives; ``Subtract 49`` passes only a 1, and
``Divide 48`` (48 // 48 is 1, 48 // 49 is 0) then ``Subtract 1`` only a 0, so
each bit reaches one child.  The macros ``!o`` and ``!z`` write the two
branches, ``!y`` the read with its first.  A node whose halves agree reads
its bit and sends on.
Names are the 64 name characters, the most-referenced node first, so
most nodes take one; a macro argument ends at ``!``, so ``!z`` needs no
space before it.

From seven inputs, where shorter, one ``InputNumber`` reads the inputs and the
table is one constant (``_constant.py``), or a division tests a remainder of
the number whose range the rows answering 1 are (``_remainder.py``; a < b at
n=12: 82 chars, parity 87).

Size:
    O(T) size and build time: at most T - 1 diagram nodes, or 5 digits per
    16 rows;
    n=8 constant zero: 87 chars; n=10 parity: 87 chars, n=10 random 1847: 944 chars.
"""

from collections import Counter

from esolangs.generation.decision import decision_layers
from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.projection import read_at, readings
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.token_balance import balanced_token_width
from esolangs.generation.wrap import _join_tokens, _tokens, balance_score
from esolangs.languages.sendstuff._constant import constant_table, split_constant
from esolangs.languages.sendstuff._remainder import count_test, remainder_test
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
    if (reader := _constant_reader(truth_table, n)) is not None:
        return reader
    tree = _diagram(truth_table, n)
    # A short program reads its inputs one at a time.
    if n < 7:
        return tree
    programs: list[str | None] = [tree]
    for used in readings(truth_table, n):
        inner = read_at(truth_table, used, n)
        programs += remainder_test(inner, n, used), count_test(inner, n, used)
        # The constant's first four inputs have factors of their own.
        if len(used) >= 5:
            programs.append(constant_table(inner, n, used))
    return min(filter(None, programs), key=len)


def _constant_reader(table: str, n: int) -> str | None:
    """Read every input into a constant, or None where the answers differ."""
    if table.count(table[0]) < len(table):
        return None
    return ">" + "(Input>" * n + f"(Constant {48 + int(table[0])}>(Output))" + ")" * n


def _alike(zero: int, one: int) -> bool:
    """Say whether a node's halves are one subtable, so that its bit is ignored."""
    return zero == one


def _diagram(truth_table: str, n: int) -> str:
    """Draw a node a distinct subtable of each level."""
    diagram = decision_layers(truth_table)
    pairs = [
        (depth + 1, pair)
        for depth, layer in enumerate(diagram.children)
        for pair in layer.values()
    ]
    keys = dict.fromkeys((depth, child) for depth, pair in pairs for child in pair)
    # A parent counts once, even sending both bits to one child.
    uses = Counter((depth, child) for depth, pair in pairs for child in set(pair))
    # Name the most-referenced nodes first, from the 64 name characters.
    ranked = sorted(keys, key=lambda key: -uses[key])
    names = {key: _short(rank) for rank, key in enumerate(ranked)}

    def body(depth: int, node: int) -> str:
        if depth == n:
            return f"Constant {48 + node}>(Output)"
        zero, one = diagram.children[depth][node]
        if _alike(zero, one):
            return f"Input>{names[depth + 1, zero]}"
        # A macro argument ends at ``!``, so no space precedes ``!z``.
        return f"!y {names[depth + 1, one]}!z {names[depth + 1, zero]}"

    # Definitions precede users: deepest first, each level in analysis order.
    deepest = sorted(keys, key=lambda key: -key[0])
    nodes = [f"|{names[key]}({body(*key)})" for key in deepest]
    return "".join([_MACROS, *nodes, ">(", body(0, diagram.root), ")"])


def sendstuff_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return sendstuff(request.table)


def sendstuff_balance_request(request: BalanceRequest) -> Program:
    """Fold between words, a long constant first spelled in macros."""
    default = request.text_source()
    # The constant's node is ``_``, or ``_a`` where letters name the places.
    big = "|_(Divide " in default or "|_a(Divide " in default
    source = split_constant(default) if big else default
    tokens = _tokens(source, WORDS)
    folded = _join_tokens(tokens, balanced_token_width(tokens), "")
    return min(default, folded, key=balance_score)
