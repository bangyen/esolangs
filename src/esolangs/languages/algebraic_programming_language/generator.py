"""Algebraic Programming Language Boolean program generator: a tree or a sum.

A reads prefix ``0&ab..|`` names every input in order, since a variable is
bound by appearing on an executed line; the rest is a decision tree selecting
subtrees with ``x`` and ``!x``, so every result is 0 or 1.  Default is
spaceless, parenthesizes only where ``&`` (tighter than ``|``) needs it and
names repeated expressions once.
Inputs of one weight race one mask of the answers by weighted sum: the bit
``a+b+..`` is read by a function or inline (:func:`_counted`).
A dense table reads the mask at ``2**row``, built by one operator an input
(:func:`_shifted`); from twelve inputs or so its digits are operators, five rows
each (:func:`_digits`).
With ``width`` the tree splits into definitions, since APL cannot
continue an expression across lines.

Size:
    O(T) chars.  n=10 parity: 54 chars, n=10 and: 32 chars, n=10 random
    1847: 361 chars. Constants: n + 2 chars.
"""

from functools import cached_property, lru_cache
from string import ascii_uppercase

from esolangs.generation.grid import grid_width
from esolangs.generation.helpers import (
    _validate_truth_table,
    constant_span_test,
    short_name,
    subtree_ids,
)
from esolangs.generation.projection import (
    SignedSum,
    essential_inputs,
    input_weights,
    read_at,
    readings,
    reflected_table,
    signed_sums,
)
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.wrap import balance_score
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

#: Whether ``x`` has the bit that is worth ``y``.
_EXTRACT = "F(x,y)=(x%(2*y)-x%y)&1\n"

#: That as an operator, and one that squares ``y`` and doubles it by ``x``.
_SHIFTS = "x@y=x%(2*y)-x%y&1\nx~y=y*y*2**x\n"

#: The inputs a mask of digits takes: 512 rows, 103 digits.
_CHUNK = 9
#: A mask's digits, five bits each: operators that write one more after ``x``.
_DIGITS = """!"#':;<>?[\\]^_`¡¢£¤¥¦§¨©«¬®¯°±¶·"""
_WRITES = f"x{_DIGITS[0]}=x*32\n" + "".join(
    f"x{symbol}=x{_DIGITS[0]}+{digit}\n"
    for digit, symbol in enumerate(_DIGITS)
    if digit
)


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
    if _constant(subtree_ids(truth_table)[0][0]):
        # ``|`` skips its right side as ``&`` does, so ``1|ab`` binds too.
        literal = ("1|" if truth_table[0] == "1" else "0&") + _NAMES[:n]
        if width is None or len(literal) <= width:
            return literal
    if width is not None:
        return _WidthLayouts(truth_table).layout(width)[0]
    plain = _apl_tree(truth_table, lean=True)
    program = min(plain, _apl_repeated_expressions(plain), key=len)
    body = program.removeprefix(_NOT_TIGHT + "\n")
    programs = [program if "!" in body else body]
    for used in readings(truth_table, n):
        weighed = input_weights(truth_table, n, essential=used)
        programs += map(_counted, signed_sums(weighed))
        programs += _shifted(truth_table, used, n)
    return min(programs, key=len)


def _shifted(truth_table: str, essential: list[int], n: int) -> list[str]:
    """Return the program reading the answer at ``2**row``, unless it is constant.

    An operator groups to the right, so ``x~y = y*y*2**x`` takes the inputs last
    first: the first input is the row's lowest bit and the mask is in that order.
    The inputs through the last ignored one are named ahead of it.
    """
    if not essential:
        return []
    table, names = read_at(truth_table, essential, n), [_NAMES[i] for i in essential]
    named = max({*range(n)}.difference(essential), default=-1) + 1
    prefix = _reads(named, "&") + "|" if named else ""
    row = "~".join(names)
    mask = format_integer(int(reflected_table(table, len(names))[::-1], 2))
    return [
        f"{_SHIFTS}{prefix}{mask}@{row}~1",
        *_digits(table, names, prefix),
    ]


def _digits(table: str, names: list[str], prefix: str) -> list[str]:
    """Return the program whose mask is a digit operator for every five rows.

    One line's work is limited, so the first inputs pick a mask of 512 rows and
    only that one is built.  It starts at 1, so it is never the 0 that ``&`` and
    ``|`` would pass over; that bit is above the rows.
    """
    lead = len(names) - _CHUNK
    if lead < 0:
        return []

    def chosen(at: int, depth: int) -> str:
        if depth < lead:
            zero, one = (chosen(2 * at + bit, depth + 1) for bit in (0, 1))
            grouped = f"({one})" if depth + 1 < lead else one
            return f"{names[depth]}&{grouped}|{zero}"
        rows = table[at << _CHUNK : at + 1 << _CHUNK]
        mask = int(reflected_table(rows, _CHUNK)[::-1], 2)
        places = range((len(rows) - 1) // 5 * 5, -1, -5)
        return "1" + "".join(_DIGITS[mask >> place & 31] for place in places)

    mask = f"({chosen(0, 0)})" if lead else chosen(0, 0)
    return [f"{_WRITES}{_SHIFTS}{prefix}{mask}@{'~'.join(names[lead:])}~1"]


def _counted(counted: SignedSum) -> str:
    """Return the program reading bit ``sum`` of the answers by count.

    The mask's bit c answers a sum of c, each class of interchangeable
    inputs adding its weight a one; the shorter of the lookup's extractor
    and the same test inline.  At n=12 majority is 601 -> 59 chars and two
    classes of six 619 -> 72 (2026-12-26).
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


def _constant(node: int) -> bool:
    """Say whether a subtable, named by :func:`subtree_ids`, holds one answer."""
    return node < 2


def _alike(zero: int, one: int) -> bool:
    """Say whether two halves are one subtable, so that their input is ignored."""
    return zero == one


def _apl_tree(truth_table: str, *, lean: bool = False) -> str:
    """Write the table as a tree, an input a level, in O(T).

    A constant half needs no guard of its own: ``x&f``, ``!x&f``, ``!x|f`` or
    ``x|f``.  The reads bind every input, so a test dropped drops no read.
    ``lean`` leaves out spaces and the parentheses ``&``'s precedence makes
    redundant; otherwise every node has them, for the layouts to split at.
    """
    n = _validate_truth_table(truth_table)
    ids = subtree_ids(truth_table)
    space = "" if lean else " "
    out: list[str] = []

    def tree(depth: int, place: int, *, tight: bool) -> None:
        """Append a node, in parentheses where ``tight``, an operand of ``&``."""
        node = ids[depth][place]
        if depth == n or _constant(node):
            out.append(str(node))
            return
        zero, one = ids[depth + 1][2 * place : 2 * place + 2]
        name = _NAMES[depth]
        if _alike(zero, one):
            tree(depth + 1, 2 * place, tight=tight)
            return
        if _constant(zero) and _constant(one):
            out.append(name if one else f"!{name}")
            return
        if _constant(zero) or _constant(one):
            half = int(_constant(zero))
            either = (one, zero)[half] == 1
            wrap = not lean or (tight and either)
            literal = name if bool(half) != either else f"!{name}"
            out.append("(" * wrap + f"{literal}{space}{'|' if either else '&'}{space}")
            tree(depth + 1, 2 * place + half, tight=not either)
        else:
            wrap = not lean or tight
            inner = not lean
            out.append("(" * wrap + "(" * inner + f"!{name}{space}&{space}")
            tree(depth + 1, 2 * place, tight=True)
            out.append(")" * inner + f"{space}|{space}" + "(" * inner)
            out.append(f"{name}{space}&{space}")
            tree(depth + 1, 2 * place + 1, tight=True)
            out.append(")" * inner)
        out.append(")" * wrap)

    tree(0, 0, tight=False)
    if lean:
        return f"{_NOT_TIGHT}\n{_reads(n, '&')}|{''.join(out)}"
    return f"{_NOT}\n({_reads(n, ' & ')}) | {''.join(out)}"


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

    def __init__(self, table: str) -> None:
        self.table = table
        self.inputs = _validate_truth_table(table)
        tree = _apl_tree(table)
        self.tree = _split_reads(tree)
        self.shared = _apl_repeated_expressions(tree)
        self.span = grid_width(self.shared)

    @cached_property
    def short_projection(self) -> tuple[str, list[str]]:
        return _essential(self.table)

    @cached_property
    def definitions(self) -> tuple[str, int]:
        program = _apl_short_definitions(*self.short_projection, self.inputs)
        return program, grid_width(program)

    @cached_property
    def operators(self) -> str:
        return _apl_short_operators(*self.short_projection, self.inputs)

    def layout(self, width: int) -> tuple[str, int | None]:
        """Return the chosen spelling and its next frame or format fit."""
        laid = [
            _Splitter(self.inputs, self.tree, width).split(),
            (self.shared, {self.span} if self.span > width else set()),
        ]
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


def _essential(table: str) -> tuple[str, list[str]]:
    """Return the table over its essential inputs and their selector names.

    An ignored input is still named by the binding line, so it needs no test.
    """
    n = len(table).bit_length() - 1
    used = essential_inputs(table, n)
    if not used:
        return table, list(_NAMES[:n])
    return read_at(table, used, n), [_NAMES[i] for i in used]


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
    layouts = _WidthLayouts(table)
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
