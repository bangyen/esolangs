"""Fargo Boolean program generator: the algebraic normal form, factored.

``@ i`` returns the ``i``th bit of the input number, so no routing is needed:
``f(x) = c0 XOR (c1 & x0) XOR ...`` with coefficients from the Möbius transform
(:func:`anf.anf_coefficients`, Theta(log T) coefficients per word). Each
variable is factored as ``p = p0 ^ (x & p1)``, so every coefficient appears at
most once. The order only renames the ``@`` literals: the inputs as given race
their halves in step, each from either end (:func:`folding_orders`; n=12 a < b:
1,304 -> 180 chars). A node keeps its 0-arm (Davio0) unless the 1-arm is the
constant one (``f0 | x``). The program is ``% 0 <expression>`` then ``$``; zero
emits ``$``, one sets bit zero first. Input ``i`` (most-significant-first) is
bit ``n - 1 - i`` of the one line read before execution -- the only place the
mapping appears. A repeated node gets a shared definition where that is shorter
(:func:`_packed_program`); the inline form stays a candidate on every fitting
path.

Where two inputs interchange, a word of answers by class count, halved
once for each set input, races it (:func:`_counted_program`): majority at
n=12 582 -> 98 chars.  A state machine races too (:func:`_walk`):
n=12 contains 01011 504 -> 189 chars.

Size:
    O(T) characters, O(T) word-RAM build work; n=10 parity: 80 chars,
    n=10 random 1847: 1,100 chars. Root constants: 1/7 chars and 3/8 steps.
    From eight inputs a mask lookup races the default expression
    ([ablations.mask_lookup_20261202]); a constant subtree in it is one
    literal: n=16 zero half 16,518 chars against 29,624 random.
    Naming only the nodes whose sharing
    shortens halved it (from 3,728) and runs 8-14% fewer steps from n=8;
    at n=4 to 6, where the inline form was shortest, it trades 17-39% more
    steps (each name is a call) for 9-30% fewer characters.  ``balance``
    packs the same nodes into lines of a chosen width, with or without
    sharing (shared one-line definitions floor the line count; the unshared
    walk keeps balanced area O(T)).

Decisions:
    The complement's expression under ``^ 1`` is a candidate: nor at n=8
    122 -> 66 chars ([ablations.complement_expression]).

    The free choice between Davio0 and monotone-OR arms (1.3-2.1% at
    n=8), rotated orders (0.9% at n=8) and indexed-selector cost splits
    (3.5% at n=5) fall under the 10% bar and are not built.  Reversed-table
    literals spelled ``^ 1 @ i`` save 9-10% on popcount <= n//3 at n=7..8,
    nothing from n=9, and grow balanced thr2 by a quarter: not built.
"""

from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from functools import cache
from math import isqrt
from string import ascii_lowercase

from esolangs.generation import anf
from esolangs.generation.decision import folding_orders
from esolangs.generation.grid import grid_width
from esolangs.generation.helpers import _validate_truth_table, short_name
from esolangs.generation.machine import machine
from esolangs.generation.projection import (
    SignedSum,
    input_weights,
    read_at,
    signed_sums,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.wrap import balance_score
from esolangs.languages.fargo._lookup import best_lookup, lookup
from esolangs.runtime._program import Program

__all__ = ["fargo"]


@dataclass(kw_only=True)
class _Grain[T]:
    """One granularity of the Davio-choice recursion: scalar ints or word lists.

    The shared recursion (``davio`` inside :func:`_arm_expression`) runs
    unchanged on either grain; each grain supplies the scalar-int or
    packed-word-list version of every operation that touches the ANF
    coefficients.
    """

    initial_half: Callable[[T, int], int]
    split: Callable[[T, int], tuple[T, T]]
    is_zero: Callable[[T], bool]
    weight: Callable[[T], int]
    is_one: Callable[[T, int], bool]
    needs_weight: bool
    xor: Callable[[T, T], T]
    child: Callable[[T, int], None]
    downgrade: Callable[[T, int], bool]


def _popcount_table(w: int) -> list[int]:
    """Return popcounts of all ``w // 2``-bit values."""
    counts = [0]
    for _ in range(w // 2):
        counts += [count + 1 for count in counts]
    return counts


class _ArmBuilder:
    """Emit the arm expression into ``pieces`` via the shared Davio recursion."""

    def __init__(self, w: int, at: tuple[int, ...]) -> None:
        self.halfword = w // 2
        self.countmask = (1 << self.halfword) - 1
        self.counts = _popcount_table(w)
        self.at = at
        self.pieces: list[str] = []
        self.scalar_grain = _Grain[int](
            initial_half=lambda _anf, bit: 1 << bit,
            split=lambda value, half: (value & ((1 << half) - 1), value >> half),
            is_zero=lambda value: not value,
            weight=self.count,
            is_one=lambda value, _w: value == 1,
            needs_weight=False,
            xor=lambda a, b: a ^ b,
            child=self.scalar_leaf,
            downgrade=lambda _anf, _bit: False,
        )
        self.word_grain = _Grain[list[int]](
            initial_half=lambda anf, _bit: len(anf) // 2,
            split=lambda value, half: (value[:half], value[half:]),
            is_zero=lambda value: not any(value),
            weight=self.weight,
            is_one=lambda value, w: w == 1 and (value[0] & 1) == 1,
            needs_weight=True,
            xor=lambda a, b: [x ^ y for x, y in zip(a, b, strict=True)],
            child=self.leaf,
            downgrade=self.word_downgrade,
        )

    def count(self, value: int) -> int:
        return self.counts[value & self.countmask] + self.counts[value >> self.halfword]

    def weight(self, words: list[int]) -> int:
        return sum(self.count(value) for value in words)

    def scalar_leaf(self, anf: int, bit: int) -> None:
        if anf == 1:
            self.pieces.append("1")
        else:
            self.davio(anf, bit, self.scalar_grain)

    def leaf(self, anf: list[int], bit: int) -> None:
        if len(anf) == 1:
            self.scalar_leaf(anf[0], bit)
        elif anf[0] == 1 and self.weight(anf) == 1:
            self.pieces.append("1")
        else:
            self.davio(anf, bit, self.word_grain)

    def word_downgrade(self, anf: list[int], bit: int) -> bool:
        # A single remaining word drops to the scalar recursion.
        if len(anf) == 1:
            self.scalar_leaf(anf[0], bit)
            return True
        return False

    def davio[T](self, anf: T, bit: int, grain: _Grain[T]) -> None:
        """Shared Davio-choice recursion; ``grain`` fixes int vs word granularity."""
        pieces = self.pieces
        half = grain.initial_half(anf, bit)
        low, high = grain.split(anf, half)
        while grain.is_zero(high):
            anf, bit = low, bit - 1
            if grain.downgrade(anf, bit):
                return
            half //= 2
            low, high = grain.split(anf, half)
        one = grain.xor(low, high)
        w0, w1 = grain.weight(low), grain.weight(one)
        monotone = bool(w1 and w0 and grain.is_one(one, w1))
        # Davio0 keeps the 0-arm and xors out the difference; the monotone
        # form keeps the 0-arm with an OR when the 1-arm is the constant one.
        kept_anf, op, operand_anf = (low, "|", one) if monotone else (low, "^", high)
        literal = f"@ {self.at[bit]:b}"
        if not grain.is_zero(kept_anf):
            pieces.append(f"{op} ")
            grain.child(kept_anf, bit - 1)
            pieces.append(" ")
        # The scalar grain's is_one ignores the weight, so skip computing it.
        operand_weight = grain.weight(operand_anf) if grain.needs_weight else 0
        if grain.is_one(operand_anf, operand_weight):
            pieces.append(literal)
        else:
            pieces.append(f"& {literal} ")
            grain.child(operand_anf, bit - 1)


def _arm_expression(
    table: str,
    coeffs: Sequence[int],
    n: int,
    at: tuple[int, ...],
) -> str:
    """Return the same local arm rule using packed coefficients and scalar leaves.

    Above word width, each level touches O(T/n) words. Below it, a node
    uses constant-size word arithmetic and a derived population-count table.
    """
    w = anf.word_width(n)
    words = [
        sum(value << bit for bit, value in enumerate(coeffs[start : start + w]))
        for start in range(0, len(table), w)
    ]
    if not any(words):
        return "0"
    builder = _ArmBuilder(w, at)
    builder.leaf(words, n - 1)
    return "".join(builder.pieces)


class _Expression:
    """Intern an expression and count its uses once for the packing race."""

    def __init__(self, text: str, n: int) -> None:
        self.text = text
        self.literals = max(n, 2)
        self.nodes, self.root = _intern(text, n)
        self.uses = [0] * len(self.nodes)
        for _, children in self.nodes:
            for child in children:
                if child >= self.literals:
                    self.uses[child - self.literals] += 1
        if self.root >= self.literals:
            self.uses[self.root - self.literals] += 1

    @property
    def compact(self) -> str:
        return f"% 0 {self.text}\n$\n"


def _expression_program(truth_table: str, n: int) -> tuple[_Expression, str]:
    """Return the chosen expression and the packed program used to price it."""
    texts = []
    for order in folding_orders(truth_table):
        table = read_at(truth_table, order, n)
        at = tuple(n - 1 - i for i in reversed(order))
        flip = table.translate(str.maketrans("01", "10"))
        texts += [
            prefix + _arm_expression(form, anf.anf_coefficients(form), n, at)
            for prefix, form in (("", table), ("^ 1 ", flip))
        ]
    plans = (_Expression(text, n) for text in texts)
    return min(
        ((plan, _packed_program(plan, len(plan.compact))) for plan in plans),
        key=lambda pair: len(pair[1]),
    )


_SYMBOLS = "@&|^"


def _intern(expression: str, n: int) -> tuple[list[tuple[int, tuple[int, ...]]], int]:
    """Return the expression's distinct nodes, children first, and its root.

    A reference below ``max(n, 2)`` is the literal of that value; reference
    ``lits + k`` is node ``k``.  Deterministic linear-time prefix interning.
    """
    arities = {"@": 1, "&": 2, "|": 2, "^": 2}
    lits = max(n, 2)  # literal 1 is a node even with one input
    nodes: list[tuple[int, tuple[int, ...]]] = []
    heights = [0] * lits
    stack: list[int] = []
    for token in reversed(expression.split()):
        if token in arities:
            children = tuple(stack.pop() for _ in range(arities[token]))
            stack.append(lits + len(nodes))
            nodes.append((_SYMBOLS.index(token), children))
            heights.append(1 + max(heights[child] for child in children))
        else:
            stack.append(int(token, 2))
    levels: list[list[int]] = [[] for _ in range(max(heights) + 1)]
    for node in range(lits, len(heights)):
        levels[heights[node]].append(node)
    canonical = list(range(lits)) + [0] * len(nodes)
    keys = [(0, 0, 0)] * len(heights)
    unique: list[tuple[int, tuple[int, ...]]] = []
    digit_bits = (n + 1) // 2
    radix = 1 << digit_bits
    mask = radix - 1
    key_bits = len(heights).bit_length()

    def ordered(group: list[int]) -> list[int]:
        # O(group + sqrt(T)) per height; prefix height is O(n).
        order = group
        for field in (2, 1, 0):
            for shift in range(0, key_bits, digit_bits):
                positions = [0] * radix
                for node in order:
                    positions[(keys[node][field] >> shift) & mask] += 1
                offset = 0
                for digit, count in enumerate(positions):
                    positions[digit] = offset
                    offset += count
                result = [0] * len(order)
                for node in order:
                    digit = (keys[node][field] >> shift) & mask
                    result[positions[digit]] = node
                    positions[digit] += 1
                order = result
        return order

    for group in levels[1:]:
        for node in group:
            tag, children = nodes[node - lits]
            keys[node] = (
                tag,
                canonical[children[0]],
                canonical[children[1]] if len(children) == 2 else 0,
            )
        previous: tuple[int, int, int] | None = None
        named = lits - 1
        for node in ordered(group):
            key = keys[node]
            if key != previous:
                tag, zero, one = key
                unique.append((tag, (zero,) if tag == 0 else (zero, one)))
                named = lits + len(unique) - 1
                previous = key
            canonical[node] = named
    return unique, canonical[stack[0]]


def _definition_program(expression: _Expression) -> str:
    """Return shared definitions, one distinct node per line."""
    unique, root = expression.nodes, expression.root
    references = [f"{value:b}" for value in range(expression.literals)]
    lines: list[str] = []
    for tag, children in unique:
        name = short_name(len(lines), ascii_lowercase)
        arguments = " ".join(references[child] for child in children)
        lines.append(f"{name} {_SYMBOLS[tag]} {arguments}")
        references.append(name)
    return "\n".join([*lines, f"% 0 {references[root]}", "$", ""])


def _packed_program(expression: _Expression, width: int, *, share: bool = True) -> str:
    """Return definitions with width-guided inlining of unshared nodes.

    Children first, a node is named when sharing it is shorter or when
    inlining it would widen its parent's line past ``width``; the widest
    children go first.
    Lengths, not texts, decide, so the build stays linear.
    """
    unique, root = expression.nodes, expression.root
    lits, uses = expression.literals, expression.uses
    names: dict[int, str] = {}
    inline = [0] * len(unique)  # length of a node's text inlined

    def size(child: int) -> int:
        if child < lits:
            return len(f"{child:b}")
        k = child - lits
        return len(names[k]) if k in names else inline[k]

    def name(k: int) -> None:
        names[k] = short_name(len(names), ascii_lowercase)

    for k, (_, children) in enumerate(unique):
        # Room for the name (or ``% 0``) this text may yet head a line under.
        budget = width - len(short_name(len(names) + 2, ascii_lowercase)) - 2
        for child in sorted(children, key=size, reverse=True):
            if 1 + sum(1 + size(c) for c in children) <= budget:
                break
            if child >= lits and child - lits not in names:
                name(child - lits)
        inline[k] = 1 + sum(1 + size(c) for c in children)
        # A shared node is named only where that is shorter: each use of a
        # name is a call, so naming costs steps too (an n=4 table took 66
        # commands for one character fewer than its 44-command inline).
        label = len(short_name(len(names), ascii_lowercase))
        if share and uses[k] * inline[k] > label + inline[k] + 2 + uses[k] * label:
            name(k)

    def text(reference: int) -> str:
        if reference < lits:
            return f"{reference:b}"
        k = reference - lits
        tag, children = unique[k]
        return " ".join([_SYMBOLS[tag], *(argument(c) for c in children)])

    def argument(reference: int) -> str:
        k = reference - lits
        return names[k] if reference >= lits and k in names else text(reference)

    # Lettered in line order; a decision only needed each name's length.
    order = sorted(names)
    names = {k: short_name(i, ascii_lowercase) for i, k in enumerate(order)}
    lines = [f"{names[k]} {text(k + lits)}" for k in order]
    return "\n".join([*lines, f"% 0 {argument(root)}", "$", ""])


def _walk(truth_table: str, n: int) -> list[str]:
    """One function looks the next state up, applied once an input.

    ``t[2s + b]`` is state s's move on b.  Codes either have the answer as
    their low bit, which ``%`` writes, or are dense with a second list of
    answers.  Longest-run parity, n=12: 1,297 -> 592 chars.  The inputs come in
    the shortest of :func:`_steps`: contains 01011, n=12: 294 -> 189.
    """
    if (found := machine(truth_table)) is None:
        return []
    states = range(len(found.answers))
    answers = [int(bool(value)) for value in found.answers]
    parity = [2 * answers[:s].count(answers[s]) + answers[s] for s in states]
    steps, applied, places = _fewest(n, "f")
    programs = []
    for code in (parity, list(states)):
        cells = [0] * (2 * max(code) + 2)
        for state in states:
            for bit, half in enumerate(found.moves):
                if (to := half[state]) is not None:
                    cells[2 * code[state] + bit] = code[to]
        answer = f"{applied}{code[found.start]:b}{places}"
        lists = [("t", cells)]
        if code is not parity:
            lists.append(("a", answers))
            answer = f"[?] a {answer}"
        head = _lists(lists)
        programs.append(f"{head}f s i [?] t | > s @ i\n{steps}% 0 {answer}\n$\n")
    return programs


def _lists(lists: list[tuple[str, list[int]]]) -> str:
    """Define the lists, by ``e x y``, which puts ``x`` before ``y``, if shorter."""
    plain = "".join(
        f"{name} {'+[] ' * (len(row) - 1)}{' '.join(f'[] {v:b}' for v in row)}\n"
        for name, row in lists
    )
    put = "e x y +[] [] x y\n" + "".join(
        f"{name} {''.join(f'e {v:b} ' for v in row[:-1])}[] {row[-1]:b}\n"
        for name, row in lists
    )
    return min(plain, put, key=len)


def _fewest(n: int, first: str) -> tuple[str, str, str]:
    """Return the shortest of :func:`_steps`: contains 01011, n=12: 294 -> 189."""
    return min(_steps(n, first), key=lambda parts: sum(map(len, parts)))


def _steps(n: int, first: str) -> Iterator[tuple[str, str, str]]:
    """Yield functions of 2, 4, ... inputs over ``first``, their calls and places.

    ``g s i`` takes input bit ``i``, odd, and the one below, ``h s i`` two such
    pairs; the calls nest, so the last named takes its place first.
    """
    names = first + "ghjklmnopq"
    lines = ""
    for level in range(n.bit_length()):
        if level:
            name, half = names[level], names[level - 1]
            lines += f"{name} s i {half} {half} s i ^ {1 << level - 1:b} i\n"
        calls: list[str] = []
        places = ""
        left = n
        while left:
            # The widest aligned step: its places share all but their low bits.
            step = min(level, (left & -left).bit_length() - 1)
            calls.append(names[step])
            places += f" {left - 1:b}"
            left -= 1 << step
        yield lines, "".join(f"{call} " for call in reversed(calls)), places


def fargo(truth_table: str, width: int | None = None) -> str:
    """Build a Fargo program computing the given truth table.

    ``truth_table`` is a binary string of length ``2**n`` indexed by the
    inputs (most significant first).  Emits a Boolean expression (see the module
    docstring); constants print the initial zero or set bit zero to one first.
    Loading consumes the input token either way.
    """
    n = _validate_truth_table(truth_table)
    if truth_table.count(truth_table[0]) == len(truth_table):
        # Loading still reads input; the output number starts at zero.
        return _constant_program(truth_table[0])
    expression, packed = _expression_program(truth_table, n)
    compact = expression.compact
    # Profitability packing dominates the other expression layouts without
    # a width constraint ([ablations.default_race]).
    if width is None:
        if n >= 8:
            _, bits = best_lookup(n)
            # Folding constant subtrees only shortens the fixed-size form.
            table = lookup(truth_table, n, bits)
            if len(table) < len(packed):
                packed = table
        lookups = signed_sums(input_weights(truth_table, n))
        counted = filter(None, map(_counted_program, lookups))
        return min([packed, *counted, *_walk(truth_table, n)], key=len)
    shared = _definition_program(expression)
    walks = _walk(truth_table, n)
    narrow = _packed_program(expression, width)
    fitting = [
        program
        for program in (compact, shared, packed, narrow, *walks)
        if grid_width(program) <= width
    ]
    return min(fitting, key=len) if fitting else shared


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
    if len(set(counted.weights)) == 1:
        # One function for all: the walk's steps group its calls.
        steps, calls, bits = _fewest(len(counted.weights), names[counted.weights[0]])
        lines += steps.splitlines()
    word = int(counted.outputs[::-1], 2)
    return "\n".join([*lines, f"% 0 {calls}{word:b}{bits}", "$"])


def _constant_program(bit: str) -> str:
    return "$" if bit == "0" else "% 0 1\n$"


def _balance(table: str) -> str:
    """Return the squarest of the default and ten packings (shared and unshared walks).

    A packing at width ``w`` has about ``w`` columns and ``H(w)`` lines, with
    ``H`` falling as ``w`` grows, so the squarest width solves ``w = 2 H(w)``.
    Start at the square width of the longest unpacked form and move
    ``w`` halfway to ``2 H(w)`` three times, then try the side the best
    packing renders in.  This met the 5% side contract on 1,080 random
    tables; one step fewer missed it on up to 7 of 270.
    """
    n = _validate_truth_table(table)
    expression, normal = _expression_program(table, n)
    default = (
        _constant_program(table[0]) if table.count(table[0]) == len(table) else normal
    )
    # The one-node-per-line form only seeds the walk: it never renders
    # squarer than the default or a packing (``[ablations.balance_race]``).
    shared = _definition_program(expression)
    compact = len(expression.compact)

    @cache
    def pack(width: int, *, share: bool) -> str:
        # No special case at width == compact: _expression_program priced
        # the expression with _packed_program(expression, compact), so the
        # packing there already is normal.
        return _packed_program(expression, width, share=share)

    packed = []
    for share, seed in ((True, max(len(shared), compact)), (False, compact)):
        width = isqrt(2 * seed)
        walk = []
        for _ in range(4):
            walk.append(pack(width, share=share))
            width = max(1, (width + 2 * len(walk[-1].split("\n")) + 1) // 2)
        side = balance_score(min(walk, key=balance_score))[0]
        walk.append(pack(side, share=share))
        packed += walk
    return min(default, *packed, key=balance_score)


def fargo_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    if request.balance:
        return _balance(request.table)
    return fargo(request.table, request.width)
