"""Fargo Boolean program generator: the algebraic normal form, factored.

``@ i`` returns the ``i``th bit of the input number, so no routing is needed:
``f(x) = c0 XOR (c1 & x0) XOR ...`` with coefficients from the Möbius transform
(:func:`anf.anf_coefficients`). Each variable is factored as
``p = p0 ^ (x & p1)``, so every coefficient appears at most once. The program is
``% 0 <expression>`` then ``$``: ``%`` writes bit zero of the output, ``$``
prints it. Input ``i`` (most-significant-first) is bit ``n - 1 - i`` of the one
line read before execution -- the only place the mapping appears. A repeated
node gets a shared definition where that is shorter (:func:`_packed_program`).

Where inputs interchange, a word of answers by count, halved once for each set
input, races it (:func:`_counted_program`).  So does a call tree over letters
that name four rows each (:func:`_lookup_program`), which ships most tables
from n=8.

Size:
    O(T) characters; n=10 parity: 79 chars, n=10 random 1847: 1,100 chars.

Decisions:
    ``balance`` packs the same nodes into lines of a chosen width, with or
    without sharing (shared one-line definitions floor the line count; the
    unshared walk keeps balanced area O(T)).
"""

from functools import cache
from math import inf, isqrt
from string import ascii_lowercase

from esolangs.generation import anf
from esolangs.generation.grid import grid_width
from esolangs.generation.helpers import _validate_truth_table, short_name
from esolangs.generation.projection import (
    SignedSum,
    WeightedLookup,
    input_weights,
    signed_sums,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.wrap import balance_score
from esolangs.runtime._program import Program

__all__ = ["fargo"]

#: A literal's text or a node's index.
type _Term = str | int


def _is_zero(coefficients: str) -> bool:
    """Whether a span of coefficients, or the table they give, is all 0."""
    return "1" not in coefficients


class _Expression:
    """The factored expression's distinct nodes, children first, and their uses."""

    def __init__(self, truth_table: str) -> None:
        #: Each node's symbol and arguments.
        self.nodes: list[tuple[str, tuple[_Term, ...]]] = []
        self.uses: list[int] = []
        self._known: dict[tuple[str, tuple[_Term, ...]], int] = {}
        self.root = self._factor("".join(map(str, anf.anf_coefficients(truth_table))))

    def _node(self, symbol: str, *children: _Term) -> int:
        key = symbol, children
        if key not in self._known:
            self._known[key] = len(self.nodes)
            self.nodes.append(key)
            self.uses.append(0)
            for child in children:
                if isinstance(child, int):
                    self.uses[child] += 1
        return self._known[key]

    def _factor(self, coefficients: str) -> _Term:
        half = len(coefficients) // 2
        if not half:
            return coefficients
        low, high = coefficients[:half], coefficients[half:]
        if _is_zero(high):
            return self._factor(low)
        kept = None if _is_zero(low) else self._factor(low)
        if high[0] == "1" and _is_zero(high[1:]):
            term = self._node("@", f"{half.bit_length() - 1:b}")
        else:
            factor = self._factor(high)
            term = self._node(
                "&", self._node("@", f"{half.bit_length() - 1:b}"), factor
            )
        return term if kept is None else self._node("^", kept, term)


def _is_worth_naming(uses: int, inline: int, label: int) -> bool:
    """Say whether a shared node is shorter named: each use of a name is a call."""
    return uses * inline > label + inline + 2 + uses * label


def _packed_program(
    expression: _Expression, width: float = inf, *, share: bool = True
) -> str:
    """Return definitions with width-guided inlining of unshared nodes.

    Children first, a node is named when sharing it is shorter or when
    inlining it would widen its parent's line past ``width``; the widest
    children go first.
    Lengths, not texts, decide, so the build stays linear.
    """
    names: dict[int, str] = {}
    inline: list[int] = []  # length of a node's text inlined

    def size(child: _Term) -> int:
        if isinstance(child, str):
            return len(child)
        return len(names[child]) if child in names else inline[child]

    def label() -> str:
        return short_name(len(names), ascii_lowercase)

    for node, (_, children) in enumerate(expression.nodes):
        # Room for the name (or ``% 0``) this text may yet head a line under.
        budget = width - len(short_name(len(names) + 2, ascii_lowercase)) - 2
        for child in sorted(children, key=size, reverse=True):
            if 1 + sum(1 + size(c) for c in children) <= budget:
                break
            if isinstance(child, int) and child not in names:
                names[child] = label()
        inline.append(1 + sum(1 + size(c) for c in children))
        uses = expression.uses[node]
        if share and _is_worth_naming(uses, inline[node], len(label())):
            names[node] = label()
    root = expression.root
    if isinstance(root, int) and root not in names and inline[root] + 4 > width:
        names[root] = label()

    def text(node: int) -> str:
        symbol, children = expression.nodes[node]
        return " ".join([symbol, *map(argument, children)])

    def argument(child: _Term) -> str:
        if isinstance(child, str):
            return child
        return names[child] if child in names else text(child)

    # Lettered in line order; a decision only needed each name's length.
    order = sorted(names)
    names = {node: short_name(i, ascii_lowercase) for i, node in enumerate(order)}
    lines = [f"{names[node]} {text(node)}" for node in order]
    return "\n".join([*lines, f"% 0 {argument(root)}", "$"])


def fargo(truth_table: str, width: int | None = None) -> str:
    """Build a Fargo program computing the given truth table.

    ``truth_table`` is a binary string of length ``2**n`` indexed by the
    inputs (most significant first).  Loading consumes the input token, so a
    constant table reads it too.
    """
    n = _validate_truth_table(truth_table)
    if _is_zero(truth_table):
        # The output starts as 0.
        return "$"
    expression = _Expression(truth_table)
    projected = input_weights(truth_table, n)
    programs = [
        _packed_program(expression),
        *filter(None, map(_counted_program, signed_sums(projected))),
        *_lookup_program(projected),
    ]
    if width is not None:
        narrow = _packed_program(expression, width)
        programs = [p for p in (*programs, narrow) if grid_width(p) <= width]
        programs = programs or [narrow]
    return min(programs, key=len)


#: Names a weight's function may take: not its parameters ``v`` and ``i``.
_WEIGHT_NAMES = ascii_lowercase.translate(str.maketrans("", "", "iv"))


def _counted_program(counted: SignedSum) -> str | None:
    """Halve a word of answers its weight in times for each set input, or None.

    The word is one of :func:`signed_sums`' answers, sum 0 in bit 0.  ``<``
    halves, and ``v ^ (bit ? v ^ halved : 0)`` keeps ``v`` on a 0, so one
    definition a weight folds its inputs' bits in; ``%`` writes the low bit.
    A negative weight halves on a 0: ``halved ^ (bit ? halved ^ v : 0)``.
    """
    names = dict(zip(sorted(set(counted.weights) - {0}), _WEIGHT_NAMES, strict=False))
    if len(names) < len(set(counted.weights) - {0}):
        return None
    lines = []
    for weight, name in names.items():
        halved = "< " * abs(weight) + "v"
        kept = "v" if weight > 0 else halved
        lines.append(f"{name} v i ^ {kept} : @ i ^ v {halved}")
    calls, bits = "", ""
    for i, weight in enumerate(counted.weights):
        if weight:
            calls = f"{names[weight]} {calls}"
            bits += f" {len(counted.weights) - 1 - i:b}"
    word = int(counted.outputs[::-1], 2)
    return "\n".join([*lines, f"% 0 {calls}{word:b}{bits}", "$"])


#: The functions of the last two inputs, named by their answers in binary, and
#: the selectors' part.  The two constants are their digits.
_MASKS = "0ABCDEFGHIJKLMN1"
_MASK_LINES = """\
J ^ 1 E
L ^ 1 C
A & C E
B & C J
D & L E
F ^ C E
G | C E
H & L J
I ^ C J
K | C J
M | L E
N | L J"""


def _lookup_program(projected: WeightedLookup) -> list[str]:
    """Name four rows by a letter and select among them, 16 arguments a call.

    The rows are of the inputs that count.  Nothing under three of those.
    """
    weights, table = projected
    # The bit of the number read that holds each, the last input first.
    bits = [f"{at:b}" for at, weight in enumerate(reversed(weights)) if weight]
    n = len(bits)
    if n < 3:
        return []
    lines = [f"C @ {bits[1]}", f"E @ {bits[0]}", _MASK_LINES]
    lines += [f"S{i} p q ^ p & @ {bits[i]} ^ p q" for i in range(2, n)]
    words = [_MASKS[int(table[at : at + 4], 2)] for at in range(0, len(table), 4)]
    for low in range(2, n, 4):
        names = body = [*ascii_lowercase[: 1 << min(n - low, 4)]]
        for i in range(low, min(low + 4, n)):
            pairs = zip(body[::2], body[1::2], strict=True)
            body = [f"S{i} {zero} {one}" for zero, one in pairs]
        lines.append(f"z{low} {' '.join(names)} {body[0]}")
        blocks = [
            words[at : at + len(names)] for at in range(0, len(words), len(names))
        ]
        # A block of one constant is its digit.
        words = [
            block[0]
            if block[0] in "01" and len(set(block)) == 1
            else " ".join([f"z{low}", *block])
            for block in blocks
        ]
    return ["\n".join([*lines, f"% 0 {words[0]}", "$"])]


def _balance(table: str) -> str:
    """Return the squarest of the expression's packings (shared and unshared walks).

    A packing at width ``w`` has about ``w`` columns and ``H(w)`` lines, with
    ``H`` falling as ``w`` grows, so the squarest width solves ``w = 2 H(w)``.
    Start at the square width of one line and move ``w`` halfway to ``2 H(w)``
    three times, then try the side the best packing renders in.
    """
    _validate_truth_table(table)
    if _is_zero(table):
        return "$"
    expression = _Expression(table)

    @cache
    def pack(width: float, *, share: bool) -> str:
        return _packed_program(expression, width, share=share)

    packed = [pack(inf, share=True)]
    seed = len(pack(inf, share=False))
    for share in (True, False):
        width = isqrt(2 * seed)
        walk = []
        for _ in range(4):
            walk.append(pack(width, share=share))
            width = max(1, (width + 2 * len(walk[-1].split("\n")) + 1) // 2)
        side = balance_score(min(walk, key=balance_score))[0]
        packed += [*walk, pack(side, share=share)]
    return min(packed, key=balance_score)


def fargo_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    if request.balance:
        return _balance(request.table)
    return fargo(request.table, request.width)
