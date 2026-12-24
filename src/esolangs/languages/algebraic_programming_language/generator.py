"""Algebraic Programming Language Boolean program generator: a reduced ``!x`` diagram.

A reads prefix ``0&ab..|`` names every input in order, since a variable is
bound by appearing on an executed line; the rest is a reduced decision
diagram selecting subtrees with ``x`` and ``!x``, so every result stays 0 or
1 (an arithmetic XOR temporarily reaches 3). Default is spaceless and
parenthesizes only where ``&`` (tighter than ``|``) needs it
([ablations.minimal_parentheses]). Default compares the diagram with its
repeated expressions named once and, from five inputs, a fixed-length lookup
([ablations.mask_lookup_20261202]). Complementary halves use arithmetic XOR,
so the child is written once.  The complement's diagram under ``1-(...)``
races the table's: NAND 49 to 30 characters at n=8.
A table symmetric in its essential inputs races one mask of its answers by
count, bit ``a+b+..`` read by the lookup's extractor or inline.
Where the leading inputs leave only two tables, one diagram finds which and
takes a second diagram's first name (:func:`_split`).
A table that few states answer (:mod:`esolangs.generation.machine`) calls
one transition a name (:func:`_walk`; n=12 two adjacent ones: 130 chars
against 227).
With ``width`` the tree splits into definitions, since APL cannot
continue an expression across lines.

Size:
    O(T) chars.  n=10 parity: 54 chars, n=10 and: 32 chars, n=10 random
    1847: 386 chars. Constants: n + 2 chars.

Decisions:
    Diagrams split in the best of up to four named orders
    (:func:`~esolangs.generation.decision.folding_orders`): n=12 a & b == 0
    965 -> 133 chars.  A greedy order saves 4.8% on random n=8 tables, under
    the 10% bar.  Width layouts retain the inline tree beside the
    reduced diagram since ``!`` sharing grew XOR-like n=3 tables by 1-3
    characters.
"""

from functools import cached_property, lru_cache
from math import lcm
from string import ascii_uppercase

from esolangs.generation import decision
from esolangs.generation.grid import grid_width
from esolangs.generation.helpers import (
    _validate_truth_table,
    constant_span_test,
    short_name,
)
from esolangs.generation.machine import Machine, machine
from esolangs.generation.projection import (
    SignedSum,
    WeightedLookup,
    essential_inputs,
    input_weights,
    read_at,
    signed_sums,
    split_tables,
)
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.wrap import balance_score
from esolangs.languages.algebraic_programming_language._lookup import (
    _EXTRACT,
    lookup,
    lookup_size,
)
from esolangs.runtime._program import Program
from esolangs.runtime.memory import format_integer

#: Input variable names in harness order; a variable is bound by being
#: named on an executed line, so these must be codepoint-ascending
#: (the input prefix names variables in this order).  The wiki allows accented
#: Latin, Cyrillic and Greek; accented Latin is appended (past any reachable
#: arity), Cyrillic and Greek left out as confusable (RUF001).
_NAMES = "abcdefghijklmnopqrstuvwxyzàáâãäåæçèéêëìíîïñòóôõöøùúûüý"

#: The complement operator, spelled exactly as the wiki spells it.
_NOT = "!x = {\nx & $0\n$1\n}"
_NOT_TIGHT = _NOT.replace(" ", "")


def _reads(n: int, sep: str) -> str:
    """Return ``0`` and the input names ``a``.. in order, juxtaposed.

    ``&`` skips the product, so naming binds each input without using it:
    the wiki's multiplication shorthand makes ``ab`` ``a * b``.
    """
    return "0" + sep + "".join(_NAMES[:n])


def algebraic_programming_language(truth_table: str, width: int | None = None) -> str:
    """Return an APL program for ``truth_table`` (``2**n`` bits, MSB first).

    ``width`` splits the tree into definitions; the harness feeds 0 or 1.
    """
    n = _validate_truth_table(truth_table)
    if truth_table.count(truth_table[0]) == len(truth_table):
        # ``|`` skips its right side as ``&`` does, so ``1|ab`` binds too.
        literal = ("1|" if truth_table[0] == "1" else "0&") + _NAMES[:n]
        if width is None or len(literal) <= width:
            return literal
    if width is not None:
        return min(
            (_apl_narrow_layout(*split, width)[0] for split in _splits(truth_table, n)),
            key=lambda program: (max(grid_width(program), width), len(program)),
        )
    diagram = min(
        (
            build(*split)
            for split in _splits(truth_table, n)
            for build in (_apl_shared_ordered, _complemented)
        ),
        key=len,
    )
    used = essential_inputs(truth_table, n)
    summed = signed_sums(WeightedLookup(*input_weights(truth_table, n)))
    diagram = min([diagram, *map(_counted, summed)], key=len)
    split = [_split(bit, m, rest, n) for m, bit, rest in split_tables(truth_table, n)]
    diagram = min([diagram, *split], key=len)
    if (found := machine(truth_table)) is not None:
        diagram = min(diagram, _walk(found, n), key=len)
    if n < 5:
        return diagram
    if 5 <= len(used) < n:
        names = "".join(_NAMES[i] for i in used)
        # Input binds in first-appearance order, so the prefix names every
        # input through the last ignored one; the lookup names the rest in
        # order.  Naming only the ignored ones would shift every input.
        last = max(i for i in range(n) if i not in used)
        prefix = _reads(last + 1, "&") + "|"
        if lookup_size(len(used)) + len(prefix) < min(lookup_size(n), len(diagram)):
            return lookup(read_at(truth_table, used, n), names, prefix)
    if lookup_size(n) < len(diagram):
        return lookup(truth_table, _NAMES)
    return diagram


def _splits(table: str, n: int) -> list[tuple[str, tuple[int, ...]]]:
    """Return the table read in each order worth testing, and that order."""
    return [
        (read_at(table, order, n), tuple(order))
        for order in decision.folding_orders(table)
    ]


def _counted(counted: SignedSum) -> str:
    """Return the program reading bit ``sum`` of the answers by count.

    The mask's bit c answers a sum of c, each class of interchangeable
    inputs adding its weight a one; the shorter of the lookup's extractor
    and the same test inline.  At n=12 majority is 601 -> 76 chars and two
    classes of six 619 -> 72.
    """
    weights, low, counts = counted
    mask = format_integer(int(counts[::-1], 2))
    terms = []
    for size in dict.fromkeys(map(abs, filter(None, weights))):
        adds, takes = (
            [_NAMES[i] for i, w in enumerate(weights) if w == weight]
            for weight in (size, -size)
        )
        sign = "+" if adds else "-"
        term = "+".join(adds) + "".join(f"-{name}" for name in takes if adds)
        term = term or "+".join(takes)
        if size > 1:
            term = f"{size}*({term})" if len(adds + takes) > 1 else f"{size}*{term}"
        elif sign == "-" and len(takes) > 1:
            term = f"({term})"
        terms.append(sign + term)
    total = (str(-low) if low else "") + "".join(terms)
    total = total.removeprefix("+")
    # Input binds in first-appearance order: name the inputs through the last
    # one after which the sum names every input in order.
    n = len(weights)
    order = [_NAMES.index(c) for c in total if c in _NAMES]
    named = next(
        k for k in range(n + 1) if [i for i in order if i >= k] == list(range(k, n))
    )
    prefix = _reads(named, "&") + "|" if named else ""
    called = f"{_EXTRACT}{prefix}F({mask},2**({total}))"
    inline = f"{prefix}({mask}%2**({total}+1)-{mask}%2**({total}))&1"
    return min(called, inline, key=len)


def _walk(found: Machine, n: int) -> str:
    """Return the program walking a state machine, a call an input.

    With ``L = lcm(1..2 states - 1)`` the moduli ``L (i + 1) + 1`` are
    pairwise coprime and above every state, so one integer holds the move of
    state ``s`` on bit ``x`` as its residue ``i = 2 s + x``, and another the
    answers.
    """
    states = len(found.answers)
    step = lcm(*range(1, 2 * states))

    def packed(residues: list[int], stride: int) -> str:
        value, product = 0, 1
        for at, residue in enumerate(residues):
            modulus = step * (stride * at + 1) + 1
            value += product * ((residue - value) * pow(product, -1, modulus) % modulus)
            product *= modulus
        return format_integer(value)

    moves = [to or 0 for row in zip(*found.moves, strict=True) for to in row]
    call = str(found.start)
    for name in _NAMES[:n]:
        call = f"T({name},{call})"
    return (
        f"T(x,s)={packed(moves, 1)}%({2 * step}*s+{step}*x+{step + 1})\n"
        f"{_reads(n, '&')}|{packed([int(bool(a)) for a in found.answers], 2)}"
        f"%({2 * step}*{call}+{step + 1})"
    )


def _split(bit: str, m: int, rest: str, n: int) -> str:
    """Write ``bit``'s diagram wherever ``rest``'s tests its first input.

    The line first names all ``n`` inputs, so they bind in order whichever
    arm runs.  Either diagram may be its complement's under ``1-``.
    """
    body = min(_spellings(rest, [_BIT, *_NAMES[m:n]]), key=len)
    first = min(_spellings(bit, list(_NAMES[:m])), key=len)
    source = f"{_reads(n, '&')}|{body.replace(_BIT, f'({first})')}"
    plain = f"{_NOT_TIGHT}\n{source}"
    program = min(plain, _apl_repeated_expressions(plain), key=len)
    return (
        program
        if "!" in program.removeprefix(_NOT_TIGHT)
        else (program.removeprefix(_NOT_TIGHT + "\n"))
    )


#: Stands for the first diagram while the second is spelled.
_BIT = "§"


def _spellings(table: str, names: list[str]) -> list[str]:
    """Return the expression testing ``names``, and its complement's under ``1-``."""
    found = []
    for flip in (False, True):
        bits = table.translate(str.maketrans("01", "10")) if flip else table
        program = _apl_reduced_ordered(
            bits, tuple(range(len(names))), lean=True, names=names
        )
        expression = _split_reads(program)[1]
        found.append(f"1-({expression})" if flip else expression)
    return found


def _complemented(table: str, perm: tuple[int, ...]) -> str:
    """The complement's diagram under ``1-(...)``: ``&`` and ``|`` yield 0 or 1."""
    flipped = table.translate(str.maketrans("01", "10"))
    *lines, last = _apl_shared_ordered(flipped, perm).split("\n")
    prefix = _reads(len(perm), "&") + "|"
    return "\n".join([*lines, f"{prefix}1-({last.removeprefix(prefix)})"])


def _apl_shared_ordered(table: str, perm: tuple[int, ...]) -> str:
    """Compare the reduced diagram with its repeated expressions named once.

    Repeated expressions save more as n grows
    ([ablations.repeated_expressions]).
    Bounded shared frames, a third candidate, were strictly best on 0 of 3,785
    tables (n=2..10; random, ignored, tiled, sparse, threshold, named): retired.
    """
    plain = _apl_reduced_ordered(table, perm, lean=True)
    program = min(plain, _apl_repeated_expressions(plain), key=len)
    # Arithmetic twins can remove the last NOT call; do not retain its state.
    body = program.removeprefix(_NOT_TIGHT + "\n")
    return program if "!" in body else body


def _render_dag(
    nodes: list[tuple[str | int, ...]], names: dict[int, str], index: int
) -> str:
    """Render one expression-DAG node, emitting calls for named shared nodes.

    ``nodes`` is the deduplicated DAG built by
    :func:`_apl_repeated_expressions`; ``names`` maps node indexes to their
    definition names.
    """
    out: list[str] = []
    pending = list(reversed(nodes[index]))
    while pending:
        part = pending.pop()
        if isinstance(part, str):
            out.append(part)
        elif part in names:
            out.append(f"{names[part]}()")
        else:
            pending.extend(reversed(nodes[part]))
    return "".join(out)


def _split_reads(program: str) -> tuple[str, str]:
    """Return a tree program's spaceless reads prefix, through ``|``, and rest."""
    source = program.replace(" ", "").removeprefix(_NOT_TIGHT + "\n")
    cut = source.index("|" if source[0] != "(" else ")|") + 1 + (source[0] == "(")
    return source[:cut], source[cut:]


def _apl_repeated_expressions(program: str) -> str:
    """Name profitable repeated groups, with one linear scan of the expression DAG."""
    prefix, source = _split_reads(program)
    nodes: list[tuple[str | int, ...]] = []
    sizes: list[int] = []
    made: dict[tuple[str | int, ...], int] = {}
    frames: list[list[str | int]] = [[]]
    for char in source:
        if char == "(":
            frames.append([char])
        elif char == ")":
            parts = (*frames.pop(), char)
            if parts not in made:
                made[parts] = len(nodes)
                nodes.append(parts)
                sizes.append(sum(sizes[p] if isinstance(p, int) else 1 for p in parts))
            frames[-1].append(made[parts])
        else:
            frames[-1].append(char)
    nodes.append(tuple(frames[0]))
    # Equal-width names make every substitution's cost exact before rendering.
    # Start at the first bijective-base name of that width, avoiding padding aliases.
    capacity, offset = 26, 0
    while capacity < len(nodes):
        offset += capacity
        capacity *= 26
    name_width = len(short_name(offset, ascii_uppercase))
    call_width = name_width + 2
    copies = [0] * len(nodes)
    copies[-1] = 1
    names: dict[int, str] = {}
    for index in range(len(nodes) - 1, -1, -1):
        count = copies[index]
        if index < len(sizes) and (count - 1) * sizes[index] > (
            count * call_width + name_width + 4
        ):
            names[index] = short_name(offset + len(names), ascii_uppercase)
            count = 1
        # A definition writes its body once. An inline group keeps every copy.
        # Descendants are not named yet; the charge leaves two characters of slack.
        for part in nodes[index]:
            if isinstance(part, int):
                copies[part] += count
    if not names:
        return program

    definitions = [
        f"{names[index]}()={_render_dag(nodes, names, index)[1:-1]}"
        for index in sorted(names)
    ]
    return "\n".join(
        [_NOT_TIGHT, *definitions, prefix + _render_dag(nodes, names, len(nodes) - 1)]
    )


def _apl_tree_ordered(truth_table: str, perm: tuple[int, ...]) -> str:
    """Emit one input order as a folded, linear-size Boolean tree.

    The pieces go into one flat list, joined once, so the build is O(T)
    rather than a copy of every subtree per level.
    """
    n = _validate_truth_table(truth_table)
    is_constant = constant_span_test(truth_table)
    reads = _reads(n, " & ")
    pieces = [f"{_NOT}\n({reads}) | "]

    def constant(start: int, end: int) -> str | None:
        return truth_table[start] if is_constant(start, end) else None

    def tree(start: int, end: int, depth: int) -> None:
        if (value := constant(start, end)) is not None:
            pieces.append(value)
            return
        half = (start + end) // 2
        name = _NAMES[perm[depth]]
        zero, one = constant(start, half), constant(half, end)
        # A constant arm needs no guard of its own: the literal alone when
        # both are, else ``x & f1``, ``!x & f0``, ``!x | f1`` or ``x | f0``.
        if zero is not None and one is not None:
            pieces.append(name if one == "1" else f"!{name}")
        elif zero is not None or one is not None:
            constant_one = (zero or one) == "1"
            literal = name if (one is None) != constant_one else f"!{name}"
            op = "|" if constant_one else "&"
            pieces.append(f"({literal} {op} ")
            if one is None:
                tree(half, end, depth + 1)
            else:
                tree(start, half, depth + 1)
            pieces.append(")")
        else:
            pieces.append(f"((!{name} & ")
            tree(start, half, depth + 1)
            pieces.append(f") | ({name} & ")
            tree(half, end, depth + 1)
            pieces.append("))")

    tree(0, 1 << n, 0)
    return "".join(pieces)


def _apl_reduced_ordered(
    truth_table: str,
    perm: tuple[int, ...],
    *,
    lean: bool = False,
    names: list[str] | None = None,
) -> str:
    """Emit one input order as a reduced diagram.

    The tree of :func:`_apl_tree_ordered`, reduced: a node whose halves
    agree is that half -- the reads prefix binds every input, so dropping a
    test drops no read -- and a node that complements one already built at
    its level is ``!`` of it.  Nodes are interned bottom-up from
    :func:`~esolangs.generation.decision.complemented_diagram`;
    each piece is emitted once per use as the inline tree emits it: O(T).
    """
    n = _validate_truth_table(truth_table)
    graph, root_ref = decision.complemented_diagram(truth_table)
    reads = _reads(n, " & ")
    tested = names or [_NAMES[i] for i in perm]
    split = {
        key: (tested[level], zero, one) for key, (level, zero, one) in graph.items()
    }

    def emit(
        half: decision.DecisionRef, out: list[str], *, tight: bool = False
    ) -> None:
        """Append a half's text: the inline tree's shapes, ``!`` if flipped.

        ``lean`` drops spaces and every parenthesis ``&``'s precedence makes
        redundant; ``tight`` marks an ``&`` operand, where an ``|`` form needs
        them.  Otherwise the inline tree's shapes parenthesize every node.
        """
        (key, negated) = half
        bang = "!" * negated
        if key[1] < 2:
            out.append(str(key[1]))
            return
        name, zero, one = split[key]
        low, high = zero[0][1], one[0][1]
        if low < 2 and high < 2:
            # A literal complements by its own ``!``.
            out.append(name if bool(high) != negated else f"!{name}")
        elif low < 2 or high < 2:
            constant_one = min(low, high) == 1
            lit = name if (high >= 2) != constant_one else f"!{name}"
            op = "|" if constant_one else "&"
            wrap = negated or not lean or (tight and op == "|")
            out.append(f"{bang}(" * wrap)
            out.append(f"{lit}{op}" if lean else f"{lit} {op} ")
            emit(one if high >= 2 else zero, out, tight=lean and op == "&")
            out.append(")" * wrap)
        elif lean and one == decision.complement_ref(zero):
            # [ablations.arithmetic_xor_twin_20261102]: one child, no old-build race.
            # Boolean children need grouping under +; emit into the flat list.
            _, child_zero, child_one = split[zero[0]]
            literal = child_zero[0][1] < 2 and child_one[0][1] < 2
            arithmetic = (
                child_zero[0][1] >= 2
                and child_one[0][1] >= 2
                and child_one == decision.complement_ref(child_zero)
            )
            grouped = not (zero[1] or literal or arithmetic)
            out.append(f"({name}+")
            out.append("(" * grouped)
            emit(zero, out)
            out.append(")" * grouped)
            out.append(("+1" if negated else "") + ")%2")
        elif lean:
            wrap = negated or tight
            out.append(f"{bang}(" * wrap)
            out.append(f"!{name}&")
            emit(zero, out, tight=True)
            out.append(f"|{name}&")
            emit(one, out, tight=True)
            out.append(")" * wrap)
        else:
            out.append(f"{bang}((!{name} & ")
            emit(zero, out)
            out.append(f") | ({name} & ")
            emit(one, out)
            out.append("))")

    root: list[str] = []
    emit(root_ref, root)
    if lean:
        return f"{_NOT_TIGHT}\n{_reads(n, '&')}|{''.join(root)}"
    return f"{_NOT}\n({reads}) | {''.join(root)}"


type _Rope = str | tuple[_Rope, ...]


def _join(parts: list[tuple[_Rope, int, int]]) -> tuple[_Rope, int, int]:
    """Fold frame pieces into one (nodes, length, fresh) piece."""
    return (
        tuple(node for node, _, _ in parts),
        sum(length for _, length, _ in parts),
        sum(fresh for _, _, fresh in parts),
    )


class _WidthLayouts:
    """Reuse the width-independent Boolean expressions across frame budgets."""

    def __init__(self, table: str, perm: tuple[int, ...]) -> None:
        self.table, self.perm = table, perm
        self.inputs = _validate_truth_table(table)
        reduced = _apl_reduced_ordered(table, perm)
        self.trees = (
            _split_reads(reduced),
            _split_reads(_apl_tree_ordered(table, perm)),
        )
        self.shared = _apl_repeated_expressions(reduced)
        self.span = grid_width(self.shared)

    @cached_property
    def short_projection(self) -> tuple[str, list[str]]:
        return _essential(self.table, self.perm)

    @cached_property
    def definitions(self) -> tuple[str, int]:
        program = _apl_short_definitions(*self.short_projection, self.inputs)
        return program, grid_width(program)

    @cached_property
    def operators(self) -> str:
        return _apl_short_operators(*self.short_projection, self.inputs)

    def layout(self, width: int) -> tuple[str, int | None]:
        """Return the chosen spelling and its next frame or format fit."""
        # The inline tree stays a candidate since sharing grew some XOR-like
        # n=3 tables by 1-3 characters.
        laid = [_Splitter(self.inputs, source, width).split() for source in self.trees]
        laid.append((self.shared, {self.span} if self.span > width else set()))
        previous = min(
            (program for program, _ in laid),
            key=lambda program: (max(grid_width(program), width), len(program)),
        )
        upcoming = {event for _, events in laid for event in events}
        span = grid_width(previous)
        if self.inputs > 3 or span <= width:
            return previous, min(upcoming, default=None)
        # The definitions were strictly narrower than the tree on all 5,010
        # reaching builds (every table n<=3 at widths 1-129, 150-1000).
        upto = min(span, min(upcoming, default=span))
        definitions, definition_span = self.definitions
        if definition_span <= width:
            return definitions, upto
        upto = min(upto, definition_span)
        if width < 5 and self.table == "0110":
            # XOR's generic operator spelling cannot fit in five columns.
            return _XOR_OPERATORS, min(upto, 5)
        # Operators were strictly narrower on all 3,234 reaching builds.
        return self.operators, upto


@lru_cache(maxsize=2)
def _group_ends(source: str) -> dict[int, int]:
    """Return the end of each parenthesized group by its start."""
    ends: dict[int, int] = {}
    starts: list[int] = []
    for at, char in enumerate(source):
        if char == "(":
            starts.append(at)
        elif char == ")":
            ends[starts.pop()] = at + 1
    return ends


class _Splitter:
    """Split one Boolean tree's source into definitions under a width limit.

    Holds the layout state: the frame stack,
    the emitted definitions, the interned bodies, whether any body was
    shared, and the width-transition events.
    """

    def __init__(
        self,
        inputs: int,
        source: tuple[str, str],
        width: int,
    ) -> None:
        self._n = inputs
        self._prefix, self._source = source
        # There are fewer definitions than source characters, bounding name width.
        self._name_width = len(short_name(len(self._source), ascii_uppercase))
        self._call_width = self._name_width + 2
        self._limit = max(
            width, 4 * self._call_width + 6, 2 * self._n + self._call_width + 4
        )
        self._definitions: list[str] = []
        self._made: dict[str, str] = {}
        self._events: set[int] = set()
        # A frame's pieces carry their fresh source-character count;
        # references carry zero. Every definition consumes at least one
        # call-width of fresh text, so O(T / n) names of O(n) characters
        # keep total source O(T).
        self._frames: list[list[tuple[_Rope, int, int]]] = [[]]

    def render(self, node: _Rope) -> str:
        """Flatten a rope of nested tuples into its source text."""
        pieces: list[str] = []
        pending = [node]
        while pending:
            current = pending.pop()
            if isinstance(current, str):
                pieces.append(current)
            else:
                pending.extend(reversed(current))
        return "".join(pieces)

    def define(self, part: tuple[_Rope, int, int]) -> tuple[_Rope, int, int]:
        """Name a frame piece, returning its call site: zero fresh text."""
        body = self.render(part[0])
        if body in self._made:
            call = self._made[body]
        else:
            name = short_name(len(self._definitions), ascii_uppercase)
            self._definitions.append(f"{name}()={body}")
            call = self._made[body] = f"{name}()"
        return call, len(call), 0

    def trim(self, parts: list[tuple[_Rope, int, int]], budget: int) -> None:
        """Define the largest fresh pieces until the frame fits the budget."""
        while (span := sum(length for _, length, _ in parts)) > budget:
            self._events.add(span + self._name_width + 3)
            eligible = [
                (length, index)
                for index, (_, length, fresh) in enumerate(parts)
                if fresh >= self._call_width
            ]
            if not eligible:
                raise AssertionError("tree frame cannot be split")
            _, index = max(eligible)
            parts[index] = self.define(parts[index])

    def split(self) -> tuple[str, set[int]]:
        """Run the layout, returning the program and width-transition events."""
        source, ends = self._source, _group_ends(self._source)
        budget = self._limit - self._name_width - 3
        at = 0
        while at < len(source):
            char = source[at]
            if char == "(":
                size = ends[at] - at
                if size <= budget:
                    # Nothing inside a group that fits is ever defined.
                    self._frames[-1].append((source[at : at + size], size, size))
                    at += size
                    continue
                self._frames.append([("(", 1, 1)])
            elif char == ")":
                parts = self._frames.pop()
                parts.append((")", 1, 1))
                self.trim(parts, budget)
                self._frames[-1].append(_join(parts))
            else:
                self._frames[-1].append((char, 1, 1))
            at += 1
        parts = self._frames[0]
        span = sum(length for _, length, _ in parts) + len(self._prefix)
        if span > self._limit:
            self._events.add(span)
            parts = [self.define(_join(parts))]
        tail = self._prefix + self.render(tuple(node for node, _, _ in parts))
        program = "\n".join([_NOT_TIGHT, *self._definitions, tail])
        return program, self._events


#: Operator definitions computing XOR in five columns.  The generic
#: :func:`_apl_short_operators` spelling needs six columns for the XOR table
#: ``0110``.  This hand-rolled alternative spells XOR as ``a+b-2ab``: the
#: executed sum binds both globals before the unary calls, so every line
#: fits in five columns.
_XOR_OPERATORS = "!x={\nx*b\n}\n?x={\nx*2\n}\n~x={\na-x\n}\n^x={\n~?!x\n}\n^a+b"


def _apl_narrow_layout(
    table: str, perm: tuple[int, ...], width: int
) -> tuple[str, int | None]:
    """Split the tree and compare the fitting short forms at one width."""
    return _WidthLayouts(table, perm).layout(width)


def _apl_short_definitions(reduced: str, selectors: list[str], inputs: int) -> str:
    """Return one-character definitions for a table of at most three inputs."""
    constant = constant_span_test(reduced)
    definitions: list[str] = []
    made: dict[str, str] = {}

    def combine(left: str, operator: str, right: str) -> str:
        body = f"{left}{operator}{right}"
        if body not in made:
            name = short_name(len(definitions), ascii_uppercase)
            definitions.append(f"{name}()={body}")
            made[body] = f"{name}()"
        return made[body]

    def tree(start: int, end: int, depth: int) -> str:
        if constant(start, end):
            return reduced[start]
        half = (start + end) // 2
        selector = selectors[depth]
        zero, one = tree(start, half, depth + 1), tree(half, end, depth + 1)
        if (zero, one) == ("0", "1"):
            return selector
        if (zero, one) == ("1", "0"):
            return f"!{selector}"
        if zero == "0":
            return combine(selector, "&", one)
        if one == "0":
            return combine(f"!{selector}", "&", zero)
        if zero == "1":
            return combine(f"!{selector}", "|", one)
        if one == "1":
            return combine(selector, "|", zero)
        low = combine(f"!{selector}", "&", zero)
        high = combine(selector, "&", one)
        return combine(low, "|", high)

    result = tree(0, len(reduced), 0)
    # '&' binds before '|'; the zero prefix pre-binds every input without
    # parentheses, preserving input order even when a Boolean arm folds.
    reads = _reads(inputs, "&")
    return "\n".join([_NOT_TIGHT, *definitions, f"{reads}|{result}"])


def _essential(table: str, perm: tuple[int, ...]) -> tuple[str, list[str]]:
    """Return the table over its essential inputs and their selector names.

    An ignored input is still named by the binding line, so it needs no test.
    """
    n = len(perm)
    used = essential_inputs(table, n)
    if not used:
        return table, [_NAMES[i] for i in perm]
    return read_at(table, used, n), [_NAMES[perm[i]] for i in used]


def _apl_short_operators(table: str, selectors: list[str], inputs: int) -> str:
    """Return five-column operator definitions for at most three inputs."""
    constant = constant_span_test(table)
    symbols = iter("!?:;~^@")
    lines: list[str] = []
    made: dict[tuple[str, str], str] = {}

    def tree(start: int, end: int, depth: int) -> str:
        if constant(start, end):
            return table[start]
        half = (start + end) // 2
        zero = tree(start, half, depth + 1)
        one = tree(half, end, depth + 1)
        if (one, zero) not in made:
            symbol = next(symbols)
            lines.extend([f"{symbol}x={{", f"x&${one}", f"${zero}", "}"])
            made[one, zero] = symbol
        return made[one, zero] + selectors[depth]

    root = tree(0, len(table), 0)
    # The executed binding call names all inputs before any operator runs.
    # Its intermediate values are unused, so chaining binds three inputs.
    if inputs == 1:
        lines.extend(["]x={", f"${root}", "}", "]a"])
    else:
        lines.extend(["x`y={", f"${root}", "}", "`".join(_NAMES[:inputs])])
    return "\n".join(lines)


def balance_apl(table: str, default: str) -> str:
    """Compare reachable frame-budget and short-definition fit transitions."""
    candidates = [default]
    for split in _splits(table, len(table).bit_length() - 1):
        layouts = _WidthLayouts(*split)
        width: int | None = 1
        while width is not None:
            program, width = layouts.layout(width)
            candidates.append(program)
    return min(candidates, key=balance_score)


def algebraic_programming_language_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return algebraic_programming_language(request.table, request.width)


def algebraic_programming_language_balance_request(request: BalanceRequest) -> Program:
    """Lay out source through the declared balance request interface."""
    return balance_apl(request.table, request.text_source())
