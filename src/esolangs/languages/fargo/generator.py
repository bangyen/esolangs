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
input, races it (:func:`_counted_program`).  So does a lookup over letters that
name two to six rows each, all halvings of one number (:func:`_lookup_program`),
which ships most tables from n=7.

Size:
    O(T) characters; n=10 parity: 79 chars, n=10 random 1847: 926 chars.

Decisions:
    ``balance`` packs the same nodes into lines of a chosen width, with or
    without sharing (shared one-line definitions floor the line count; the
    unshared walk keeps balanced area O(T)).
"""

from collections.abc import Iterator
from functools import cache
from itertools import count, islice, pairwise, repeat
from math import inf, isqrt
from string import ascii_letters, ascii_lowercase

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


#: What a lookup names its functions and letters with: no binary digit, and none of
#: ``: # @ % $ & | ^ < > [ ]``.
_NAMES = ascii_letters + "23456789!\"'()*+,-./;=?\\_`{}~"


#: The letters from one number written out to the next: a call works out every
#: letter it names, so a longer chain costs each row more the more rows a letter
#: holds (18 commands a table row in one chain at six, 8 with this).
_CHAIN = 16


def _halvings(bits: int) -> dict[int, tuple[int, int]]:
    """Return, by its low ``bits`` bits, each head of one number, and its length.

    The number has every pattern but 0 once, so halving it names them all. It takes
    a 1 next wherever that makes a new pattern.
    """
    mask = (1 << bits) - 1
    found = {0: (0, 0)}
    number = 0
    while True:
        number = 2 * number + 1
        if number & mask in found:
            number -= 1
        if number & mask in found:
            return found
        found[number & mask] = number, len(found)


def _lookup_program(projected: WeightedLookup) -> Iterator[str]:
    """Yield lookups by how many rows a letter holds and how many inputs pick it."""
    # The bit of the number read that holds each, the last input first.
    bits = [
        f"{at:b}" for at, weight in enumerate(reversed(projected.weights)) if weight
    ]
    for held in range(2, 7):
        found = _halvings(held)
        for picking in range(2, min(len(bits), 6)):
            yield _picked(projected.table, bits, found, picking)


def _picked(
    table: str, bits: list[str], found: dict[int, tuple[int, int]], picking: int
) -> str:
    """Pick a number by the last ``picking`` inputs and halve it by the others.

    The number is its rows, the first in the low bit.  A call holds a letter for
    each number, the next rows of each, and the call after it is shifted past them.
    A letter is a head of the one long number, so the next one also cancels the
    bits it has over its own.  It halves the next longer letter, and every
    :data:`_CHAIN`th is written out.
    """
    held = len(found).bit_length() - 1
    letters = []
    for at in range(1 << picking):
        rows = table[at :: 1 << picking]
        column, over = list[int](), 0
        for start in range(0, len(rows), held):
            low = int(rows[start : start + held][::-1], 2) ^ over % len(found)
            column.append(low)
            over = (over ^ found[low][0]) >> held
        letters.append(column)
    calls = list(zip(*letters, strict=True))

    names = map(short_name, count(), repeat(_NAMES))
    choose, pick, halve = islice(names, 3)
    shifts = ["<", *islice(names, len(bits) - picking - 1)]
    used = sorted({found[low] for call in calls for low in call} - {(0, 0), (1, 1)})
    named = dict(zip(reversed(used), names, strict=False))
    spare = [*islice(map(short_name, count(len(shifts) + 2), repeat(_NAMES)), 33)]
    *picked, rest = spare[: (1 << picking) + 1]
    body = picked
    for bit in bits[:picking]:
        pairs = zip(body[::2], body[1::2], strict=True)
        body = [f"{choose} {bit} {zero} {one}" for zero, one in pairs]
    x, y, z = spare[:3]
    lines = [
        f"{choose} {x} {y} {z} ^ {y} : @ {x} ^ {y} {z}",
        f"{pick} {' '.join([*picked, rest])} ^ {body[0]} {'> ' * held}{rest}",
        f"{halve} :{x} {y} {z} {choose} {y} {z} {x} {z}",
    ]
    for shift, half in pairwise(shifts):
        lines.append(f"{half} {x} {shift} {shift} {x}")
    for at, letter in enumerate(used, 1):
        if at == len(used) or not at % _CHAIN:
            lines.append(f"{named[letter]} < {letter[0]:b}0")
        else:
            steps = "< " * (used[at][1] - letter[1])
            lines.append(f"{named[letter]} {steps}{named[used[at]]}")
    named |= {(0, 0): "0", (1, 1): "1"}
    halved = "".join(
        f"{halve} :{shift} {bit} "
        for shift, bit in zip(shifts, bits[picking:], strict=True)
    )
    words = "".join(
        f"{pick} {' '.join(named[found[low]] for low in call)} " for call in calls
    )
    return "\n".join([*lines, f"% 0 {halved}{words}0", "$"])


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
