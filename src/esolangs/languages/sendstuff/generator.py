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
A node over two different constants may instead send its bit through a
chain reading the rest, then to Output or its negation: each send ends
before the next, so the two constant chains become one (first input
alone: 277 to 73 characters at n=8).

From seven inputs, where shorter, one ``InputNumber`` reads them all and
the table is one constant (``_constant.py``).

From seven inputs too, a table symmetric in a run of essential inputs,
alike at counts nine apart, is the digit sum of ``InputNumber`` looked up by remainders
(:func:`_counted`).

From seven inputs too, where the rows that answer 1 are a range of one
remainder of ``InputNumber``, a division tests it (``_threshold.py``): two
halves' order, equality or carry, a range of rows, a threshold of up to eight
inputs' count.  a < b at n=12: 2,246 -> 82 chars.

Where shorter, a state machine walks the number's digits, the node holding it
the state (``_walk.py``): two adjacent ones at n=12: 496 -> 328 chars.

Size:
    O(T) size and build time: at most T - 1 diagram nodes and 2n chain nodes,
    or 5 digits per 16 rows;
    n=8 constant zero: 87 chars; n=10 parity: 296 chars, n=10 random 1847: 1,153 chars.
    Last-input identity/negation: 8n+9 / 8n+30 chars.
"""

from collections import Counter
from math import lcm

from esolangs.generation.decision import decision_layers
from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import symmetric_outputs
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.token_balance import balanced_token_width
from esolangs.generation.wrap import _join_tokens, _tokens, balance_score
from esolangs.languages.sendstuff._constant import constant_table, split_constant
from esolangs.languages.sendstuff._threshold import threshold
from esolangs.languages.sendstuff._walk import walked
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
    candidates = [_diagram(truth_table, n, fan=fan) for fan in (False, True)]
    if n >= 7:
        candidates.append(constant_table(truth_table, n, list(range(n))))
        used = essential_inputs(truth_table, n)
        # Dropping an ignored input costs more than halving a short constant saves.
        if 7 <= len(used) < n:
            inner = read_at(truth_table, used, n)
            candidates.append(constant_table(inner, n, used))
        if (counted := _counted(truth_table, n)) is not None:
            candidates.append(counted)
        if (compared := threshold(truth_table, n)) is not None:
            candidates.append(compared)
    best = min(candidates, key=len)
    stepped = walked(truth_table, n, _NAME_CHARS, len(best))
    return best if stepped is None else min(best, stepped, key=len)


def _counted(truth_table: str, n: int) -> str | None:
    """Look the digit sum of ``InputNumber`` up by remainders, or None.

    A table symmetric in a run of essential inputs.  The number modulo 9 is
    its count of ones c modulo 9, so counts nine apart must answer alike.
    The moduli (c + 1) L + 1, L the least common multiple of their gaps,
    are pairwise coprime: a common factor divides a gap, hence L, hence 1.
    The constant is the one below their product that leaves each count's
    answer.
    """
    used = essential_inputs(truth_table, n)
    # One input stays a chain of reads, which leaves what follows unread.
    if len(used) < 2 or used[-1] - used[0] + 1 != len(used):
        return None
    answers = symmetric_outputs(read_at(truth_table, used, n), len(used))
    if answers is None or any(
        a != b for a, b in zip(answers, answers[9:], strict=False)
    ):
        return None
    counts = min(len(answers), 9)
    step = lcm(*range(1, counts))
    constant, product = 0, 1
    for count in range(counts):
        modulus = (count + 1) * step + 1
        # Raise the constant by multiples of the moduli already met.
        lift = (int(answers[count]) - constant) * pow(product, -1, modulus)
        constant += product * (lift % modulus)
        product *= modulus
    low = n - 1 - used[-1]
    strip = f"(DivideBy {10**low}>" if low else ""
    strip += f"(ModuloBy {10 ** len(used)}>" if used[0] else ""
    body = f"{strip}(ModuloBy 9>(Multiply {step}>(Add {step + 1}>(Modulo {constant}>"
    return f">(InputNumber>{body}(Add 48>(Output" + ")" * body.count("(") + "))"


def _diagram(truth_table: str, n: int, *, fan: bool) -> str:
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
    # With ``fan``, a node over two different constants sends its own bit on:
    # first through a chain reading the rest silently, then to Output (or its
    # negation).  Each send completes before the next, so one chain serves
    # both answers; per node it costs more than naming two shared leaves.
    kids: dict[tuple[int, int], list[tuple[int, int]]] = {}
    for depth, layer in enumerate(diagram.children):
        for node, (zero, one) in layer.items():
            pair = {zero, one}
            kids[depth, node] = (
                [] if fan and pair == {0, 1} else [(depth + 1, zero), (depth + 1, one)]
            )
    root = (0, diagram.root)
    uses: Counter[tuple[int, int]] = Counter()
    reached, stack = {root}, [root]
    while stack:
        children = kids.get(stack.pop(), [])
        # A parent counts once, even sending both bits to one child.
        uses.update(set(children))
        for child in children:
            if child not in reached:
                reached.add(child)
                stack.append(child)
    drains = Counter(
        n - depth - 1
        for (depth, node) in reached
        if depth < n and not kids[depth, node]
    )
    shared = sorted(k for k, count in drains.items() if count > 1 and k)
    # Name the most-referenced nodes first, from the 64 name characters.
    keys = [
        (depth + 1, child)
        for depth, layer in enumerate(diagram.children)
        for pair in layer.values()
        for child in pair
    ]
    keys = [key for key in dict.fromkeys(keys) if key in reached]
    ranked = sorted(keys, key=lambda key: -uses[key])
    names = {key: _short(rank) for rank, key in enumerate(ranked)}
    drains_named = {k: _short(len(ranked) + i) for i, k in enumerate(shared)}

    def drain(k: int) -> str:
        if not k:
            return ""
        if k in shared:
            return f">{drains_named[k]}"
        return ">(Input" + drain(k - 1) + ")"

    def body(depth: int, node: int) -> str:
        if depth == n:
            return f"Constant {48 + node}>(Output)"
        zero, one = diagram.children[depth][node]
        if not kids[depth, node]:
            out = "(Output)" if one == 1 else "(Divide 48>(Add 48>(Output)))"
            return f"Input{drain(n - depth - 1)}>{out}"
        if zero == one:
            return f"Input>{names[depth + 1, zero]}"
        # A macro argument ends at ``!``, so no space precedes ``!z``.
        return f"!y {names[depth + 1, one]}!z {names[depth + 1, zero]}"

    nodes = [f"|{drains_named[k]}(Input{drain(k - 1)})" for k in shared]
    # Definitions precede users: deepest first, each level in analysis order.
    levels = [list(layer) for layer in diagram.children]
    levels.append([node for depth, node in keys if depth == n])
    for depth in range(n, 0, -1):
        nodes += [
            f"|{names[depth, node]}({body(depth, node)})"
            for node in levels[depth]
            if (depth, node) in reached
        ]
    text = "".join([*nodes, ">(", body(*root), ")"])
    return (_MACROS + text) if "!y" in text else text


#: Break between words: a newline inside ``>17``, ``>%`` or ``!o`` splits a name.


def sendstuff_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return sendstuff(request.table)


def sendstuff_balance_request(request: BalanceRequest) -> Program:
    """Fold between words, a long constant first spelled in macros."""
    default = request.text_source()
    # The digit sum's constant is short; only the table's is spelled in macros.
    source = split_constant(default) if "|_(Divide " in default else default
    tokens = _tokens(source, WORDS)
    folded = _join_tokens(tokens, balanced_token_width(tokens), "")
    return min(default, folded, key=balance_score)
