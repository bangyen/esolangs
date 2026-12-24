"""INTERCAL Boolean generator: shared Shannon expressions and packed answer words.

The word lookup selects a sixteen-row literal with checkerboard masks, then
extracts the addressed bit. The competing diagram folds constant branches and
names profitable repeated expressions. Both use the same ordered input slots.
The complement's diagram under one NOT of the result races the table's:
NAND 310 to 233 characters at n=8.

A table symmetric in its essential inputs, through 15 of them, instead
packs the set ones with a select and reads its answer off their count
(:func:`_counted`): majority at n=12 1,287 -> 110 chars.  Two classes of
interchangeable inputs cross their counts (:func:`_crossed`).  Where the
leading inputs leave only two tables, one program finds which and a second
reads that bit first (:func:`_split`).  Where few states read the inputs one
at a time, an array holds the moves (:func:`_walked`): n=12 two adjacent
ones 715 -> 403 chars.  Two numbers' bits come in step once the first's have
variables: a < b 2,934 -> 538 chars.

Size:
    O(T) for dense tables;
    n=8 zero: 129 chars; n=10 parity: 99 chars,
    n=10 random 1847: 1,240 chars.

Decisions:
    Inputs remain in physical order. Retired layouts are historical;
    ``balance=True`` packs short statements into shared rows
    ([ablations.balance_packed_rows]).
"""

import re
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from itertools import count
from math import isqrt
from typing import NamedTuple

from esolangs.generation.decision import DecisionNode as _Node
from esolangs.generation.decision import reduced_diagram
from esolangs.generation.helpers import (
    _validate_truth_table,
)
from esolangs.generation.lookup import symmetric_outputs
from esolangs.generation.machine import Machine, machine, ranked
from esolangs.generation.projection import (
    WeightedLookup,
    counted_lookup,
    essential_inputs,
    input_weights,
    named_orders,
    read_at,
    split_tables,
)
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.tape_walk import walks
from esolangs.generation.template import (
    InputSlot,
    TemplateLayout,
    TemplateToken,
    layout_fragments,
    layout_tokens,
)
from esolangs.generation.wrap import balance_score
from esolangs.languages.intercal import descriptor

_VARIABLE_MAX = 65535  # the largest INTERCAL variable number


@dataclass(frozen=True, slots=True)
class _Expr:
    op: str
    value: int = 0
    children: tuple["_Expr", ...] = ()
    text: str = ""

    def render(self, depth: int = 0) -> str:
        if self.op == "constant":
            return f"#{self.value}"
        if self.op == "input":
            return f".{self.value + 1}"
        if self.op == "element":
            return self.text
        outer, inner = ("'", '"') if depth % 2 == 0 else ('"', "'")
        if self.op == "mingle":
            left, right = self.children
            return f"{outer}{left.render(depth + 1)}${right.render(depth + 1)}{outer}"
        if self.op == "select":
            zero, one, mask = self.children
            return (
                f"{outer}{inner}{one.render(depth + 2)}${zero.render(depth + 2)}{inner}"
                f"~{mask.render(depth + 1)}{outer}"
            )
        if self.op == "not":
            children, operator = (*self.children, _ONE), "?"
        else:
            children = self.children
            operator = {"and": "&", "or": "V"}[self.op]
        left, right = children
        mingled = (
            f"{inner}{operator}{left.render(depth + 2)}$"
            f"{right.render(depth + 2)}{inner}"
        )
        return f"{outer}{mingled}~#1{outer}"


_ZERO, _ONE = _Expr("constant", 0), _Expr("constant", 1)
# A statement's newline plus a fifth of the 4 characters PLEASE costs over DO.
_STATEMENT_OVERHEAD = 2


_INPUT = InputSlot(2, descriptor.PAIR)
type _Statement = str | tuple[TemplateToken, ...]


def intercal(truth_table: str, width: int | None = None) -> str:
    """Return a polite C-INTERCAL template computing ``truth_table``.

    Inputs are tested in input order.  A ``width`` breaks over-wide
    statements between tokens.
    """
    return _raced(truth_table, width).source


def _raced(truth_table: str, width: int | None) -> TemplateLayout:
    """Return the shorter of :func:`_layout` and the walks of a state machine.

    Raced outside it, whose pieces :func:`_split` reads statement by statement.
    """
    best = _layout(truth_table, None)
    n = _validate_truth_table(truth_table)
    if truth_table.count(truth_table[0]) < len(truth_table):
        machines = [
            (found, used, False) for found, used in walks(truth_table, n, states=64)
        ]
        if n % 2 == 0:
            _, step, *_ = named_orders(range(n))
            paired = machine(read_at(truth_table, step, n), 64)
            if paired is not None:
                machines.append((paired, set(step), True))
        for found, used, halves in machines:
            walked = _walked(found, used, n, halves=halves)
            if len(walked.source) < len(best.source):
                best = walked
    return best if width is None else _wrap_layout(best, width)


def _walked(
    found: Machine, used: set[int], n: int, *, halves: bool = False
) -> TemplateLayout:
    """Return a statement an input that looks the next state up in an array.

    A state's code is odd exactly where it answers 1, and ``,1`` is indexed
    by the code mingled with the bit.  An ignored input is set aside in ``.2``.
    Two adjacent ones at n=12: 715 -> 403 chars.  With ``halves`` the first half's
    bits are set aside for a machine that takes the halves in step.
    """
    moves, answers, start = ranked(found, lambda state: state)
    codes = [0] * len(answers)
    free = {True: count(1, 2), False: count(2, 2)}
    for state, answer in enumerate(answers):
        codes[state] = next(free[answer])
    entries = [
        (int(f"{code:b}", 4) << 1 | bit, codes[moves[bit][state]])
        for state, code in enumerate(codes)
        for bit in (0, 1)
    ]
    statements: list[_Statement] = [f",1<-#{max(index for index, _ in entries)}"]
    statements += [f",1SUB#{index}<-#{code}" for index, code in entries]
    statements.append(f".1<-#{codes[start]}")
    held = n // 2 if halves else 0
    statements += [(f".{2 + i}<-", _INPUT) for i in range(held)]
    for i in range(held, n):
        if halves:
            statements.append(f'.1<-,1SUB".1$.{2 + i - held}"')
        step = ('.1<-,1SUB".1$', _INPUT, '"')
        statements.append(step if i in used else (".2<-", _INPUT))
    statements += ['READ OUT ".1~#1"', "GIVE UP"]
    return _polite(statements)


def _layout(truth_table: str, width: int | None) -> TemplateLayout:
    n = _validate_truth_table(truth_table)
    if truth_table.count(truth_table[0]) == len(truth_table):
        # [ablations.constant_table_audit_20261101]: all setters overwrite .1.
        natural = _polite(
            [*[(".1 <- ", _INPUT)] * n, f"READ OUT #{truth_table[0]}", "GIVE UP"]
        )
    else:
        from ._words import shortest_words

        flipped = truth_table.translate(str.maketrans("01", "10"))
        shared = min(
            (
                form
                for form in (
                    _intercal_shared(truth_table, tuple(range(n))),
                    # One NOT on the result, against one per input on NAND.
                    _intercal_shared(flipped, tuple(range(n)), flip=True),
                )
                if form is not None
            ),
            key=lambda form: len(form.source),
            default=None,
        )
        # Two characters per literal and eight per word mux before the bindings.
        words = 1 << max(0, n - 4)
        if shared is not None and len(shared.source) <= 10 * words - 8:
            natural = shared
        else:
            natural = shortest_words(truth_table, n, _VARIABLE_MAX)
            if shared is not None and len(shared.source) <= len(natural.source):
                natural = shared
        for counted in (_counted(truth_table, n), _crossed(truth_table, n)):
            if counted is not None and len(counted.source) < len(natural.source):
                natural = counted
        split = [
            _split(_layout(bit, None), _layout(rest, None))
            for _, bit, rest in split_tables(truth_table, n)
        ]
        natural = min([natural, *split], key=lambda form: len(form.source))
    return natural if width is None else _wrap_layout(natural, width)


def _split(first: TemplateLayout, second: TemplateLayout) -> TemplateLayout:
    """Name one table's bit and put it where another reads its first input.

    The statement with that input may reuse the name, as it reads it first
    (:func:`~esolangs.generation.projection.split_tables`).
    """
    *leading, printed, _ = _statements(first)
    answer = "".join(map(str, printed)).removeprefix("READ OUT ")
    if not re.fullmatch(r"\.[0-9]+", answer):
        leading.append((".1 <- ", answer))
        answer = ".1"
    (*opening,), *later = _statements(second)
    slot = next(i for i, part in enumerate(opening) if isinstance(part, InputSlot))
    opening[slot] = answer
    return _polite([*leading, tuple(opening), *later])


def _statements(program: TemplateLayout) -> list[tuple[TemplateToken, ...]]:
    """Return each line's tokens without its ``PLEASE`` or ``DO``."""
    lines = []
    for line in program.lines():
        opening, *parts = line.fragments()
        assert isinstance(opening, str)
        lines.append((opening.split(" ", 1)[1], *parts))
    return lines


def _mingled(
    leaves: Sequence[tuple[list[TemplateToken], int]],
) -> tuple[list[TemplateToken], list[int], list[TemplateToken]]:
    """Mingle ``(tokens, height)`` leaves in a balanced tree.

    Returns the tokens, each leaf's bit in the value, and the tokens quoted
    as an operand.
    """
    # A node: its tokens, each leaf's bit in its value, and its height.
    nodes: list[tuple[list[TemplateToken], list[int], int]] = [
        (tokens, [0], height) for tokens, height in leaves
    ]

    def group(node: tuple[list[TemplateToken], list[int], int]) -> list[TemplateToken]:
        tokens, _, height = node
        quote = "'" if height % 2 else '"'
        return [quote, *tokens, quote] if height else tokens

    while len(nodes) > 1:
        paired = []
        for left, right in zip(nodes[::2], nodes[1::2], strict=False):
            bits = [2 * bit + 1 for bit in left[1]] + [2 * bit for bit in right[1]]
            height = max(left[2], right[2]) + 1
            paired.append(([*group(left), "$", *group(right)], bits, height))
        nodes = paired + nodes[len(nodes) & ~1 :]
    return nodes[0][0], nodes[0][1], group(nodes[0])


def _crossed(truth_table: str, n: int) -> TemplateLayout | None:
    """Look the answer up by the counts of two classes of inputs, or None.

    One word mingles the inputs and a constant ``#1``.  A select by a
    class's bits and that one, packed and XORed as in :func:`_counted`,
    leaves bit c set at the class's count c.  The second class's selects its
    bit from a constant a count of the first; those bits, mingled and packed
    in order, are selected by the first's.  Two classes of six at n=12:
    1,629 -> 263 chars.
    """
    counted = counted_lookup(WeightedLookup(*input_weights(truth_table, n)))
    if counted is None or n > 15:
        return None
    weights, table = counted
    classes = sorted(set(weights) - {0})
    if len(classes) != 2:
        return None
    inputs: list[tuple[list[TemplateToken], int]] = [([_INPUT], 0) for _ in range(n)]
    word, bits, _ = _mingled([*inputs, (["#1"], 0)])
    low, high = (
        1 << bits[n] | sum(1 << bits[i] for i, w in enumerate(weights) if w == weight)
        for weight in classes
    )
    rows = [table[i : i + classes[1]] for i in range(0, len(table), classes[1])]
    forms = []
    for first, second, by_first in (
        (high, low, rows),
        (low, high, ["".join(column) for column in zip(*rows, strict=True)]),
    ):
        _, order, _ = _mingled([([], 0)] * len(by_first))
        leaves: list[tuple[list[TemplateToken], int]] = []
        for bit in order:
            answers = by_first[sorted(order).index(bit)]
            constant = int(answers[::-1], 2)
            leaves.append(([f"#{constant}~.3"], 1) if constant else (["#0"], 0))
        picked, _, _ = _mingled(leaves)
        forms.append(
            _polite(
                [
                    (".1 <- ", *word),
                    f".2 <- .1~#{first}",
                    f".3 <- .1~#{second}",
                    ".3 <- '?\".3~.3\"'",
                    (".1 <- ", *picked),
                    f".1 <- .1~#{sum(1 << bit for bit in order)}",
                    'READ OUT ".1~\'?".2~.2"\'"',
                    "GIVE UP",
                ]
            )
        )
    return min(forms, key=lambda form: len(form.source))


def _counted(truth_table: str, n: int) -> TemplateLayout | None:
    """Pack the set inputs with a select and read the answer off their count.

    A table symmetric in its essential inputs, or None.  The inputs mingle
    into one 16-bit word, in a tree so no operand passes 16 bits; a select
    by a mask drops the ignored ones.  ``w~w`` packs the c ones low, and the
    unary XOR of that, each bit against its neighbour, keeps bit c - 1 and
    bit 15, so selecting a constant by it reads the bit at c - 1.  When
    count 0 answers 1 a constant ``#1`` joins the inputs, moving every
    count up one.  Bit 15 must stay clear: at most 15 leaves count.
    """
    used = essential_inputs(truth_table, n)
    answers = symmetric_outputs(read_at(truth_table, used, n), len(used))
    if answers is None:
        return None
    lift = answers[0] == "1"
    leaves: list[TemplateToken] = [_INPUT] * n + ["#1"] * lift
    if len(leaves) > 16 or len(used) + lift > 15:
        return None
    word, bits, grouped = _mingled([([leaf], 0) for leaf in leaves])
    kept = [bits[slot] for slot in used] + bits[n:]
    if kept != bits:
        word = [*grouped, f"~#{sum(1 << bit for bit in kept)}"]
    constant = int(answers[::-1], 2) if lift else int(answers[:0:-1], 2)
    return _polite(
        [
            (".1 <- ", *word),
            f'READ OUT "#{constant}~\'?".1~.1"\'"',
            "GIVE UP",
        ]
    )


_TOKEN = re.compile(r"[A-Z]+|[.,;#][0-9]+|<-|@+|[0-9]+|[^\s]")


def _intercal_tokens(program: str) -> list[str]:
    """Return whole keywords, decimal operands, and expression punctuation."""
    return _TOKEN.findall(program)


def balance_intercal(default: TemplateLayout) -> TemplateLayout:
    """Return the lowest-``balance_score`` of four packed wraps of ``default``.

    Statements are token-wrapped (:func:`_wrap_layout`), then consecutive
    lines share a row up to the width: a line break is a token boundary
    and a statement starts at ``DO`` or ``PLEASE``, so short statements
    no longer cost a row each.  The square width is about 1.2-1.3 times
    ``sqrt(2 * characters)``; wraps at 1.1, 1.2, 1.3 and 1.4 times it stay within
    7% of the best width on the measured tables (see
    [ablations.balance_packed_rows]).
    """
    root = (2 * len(default.source)) ** 0.5
    candidates = []
    for scale in (1.1, 1.2, 1.3, 1.4):
        width = max(1, round(root * scale))
        wrapped = _wrap_layout(default, width)
        candidates.append(
            TemplateLayout(
                _pack_rows(wrapped.source, width), wrapped.spans, wrapped.setters
            )
        )
    return min(candidates, key=lambda candidate: balance_score(candidate.source))


def _pack_rows(program: str, width: int) -> str:
    """Join consecutive lines with a space while a row fits ``width``."""
    rows: list[str] = []
    for line in program.splitlines():
        if rows and len(rows[-1]) + 1 + len(line) <= width:
            rows[-1] += " " + line
        else:
            rows.append(line)
    return "\n".join(rows)


def _wrap_layout(program: TemplateLayout, width: int) -> TemplateLayout:
    """Break over-wide statements only at C-INTERCAL token boundaries."""

    def parts() -> Iterator[TemplateToken]:
        for i, line in enumerate(program.lines()):
            if i:
                yield "\n"
            if len(line.source) <= width:
                yield from line.fragments()
                continue
            tokens: list[TemplateToken] = []
            for part in line.fragments():
                if isinstance(part, InputSlot):
                    tokens.append(part)
                else:
                    tokens.extend(_intercal_tokens(part))
            yield from layout_tokens(
                tokens, width, char=descriptor.TEMPLATE_CHAR
            ).fragments()

    return layout_fragments(parts(), char=descriptor.TEMPLATE_CHAR)


def _mux(
    selector: _Expr,
    zero: _Expr,
    one: _Expr,
    negated: "_Expr | None" = None,
    mask: "_Expr | None" = None,
) -> _Expr:
    """Select one Boolean child, folding constants before shared-mask use."""
    if mask is not None:
        if zero == _ZERO and one == _ONE:
            return selector
        return _Expr("select", children=(zero, one, mask))
    if negated is None:
        negated = _Expr("not", children=(selector,))
    if zero == _ZERO:
        return selector if one == _ONE else _Expr("and", children=(selector, one))
    if one == _ZERO:
        return negated if zero == _ONE else _Expr("and", children=(negated, zero))
    if zero == _ONE:
        return _Expr("or", children=(negated, one))
    if one == _ONE:
        return _Expr("or", children=(selector, zero))
    mask = mask or _Expr("mingle", children=(selector, negated))
    return _Expr("select", children=(zero, one, mask))


def _intercal_shared(
    truth_table: str, perm: tuple[int, ...], *, flip: bool = False
) -> TemplateLayout | None:
    """Name profitable folded expressions after planning selector aliases.

    ``flip`` prints the result's NOT, so the program computes the complement.

    Graph readers are lower bounds on rendered uses; unnamed parents can
    duplicate their children. Both alias and node passes take O(T) work.
    """
    n = _validate_truth_table(truth_table)
    nodes, root = reduced_diagram(truth_table, n)
    selectors = [_Expr("input", n - 1 - perm[level]) for level in range(n)]
    negated, mask_names = _aliases(nodes, selectors)
    masks = [
        None if name is None else _Expr("element", text=f":{name}")
        for name in mask_names
    ]
    first = n + 2 + sum(name is not None for name in negated)
    readers = [0] * len(nodes)
    for _level, zero, one in _interior(nodes):
        readers[zero] += 1
        readers[one] += 1

    text = [2, 2] + [0] * (len(nodes) - 2)
    names: dict[int, int] = {}
    for node in range(2, len(nodes)):
        level, zero, one = nodes[node]
        inline = _mux_chars(
            nodes[node], selectors[level], _variable(negated[level]), masks[level], text
        )
        name = first + len(names)
        spelled = len(f".{name}")
        statement = len(f"DO .{name} <- ") + _STATEMENT_OVERHEAD
        count = readers[node]
        if (count - 1) * inline > statement + count * spelled:
            names[node] = name
            text[node] = spelled
        else:
            text[node] = inline

    top = first + len(names) - 1
    width = _spill(top)
    if width > _VARIABLE_MAX or any(
        k is not None and k > _VARIABLE_MAX for k in negated
    ):
        return None
    complements = [_variable(name) for name in negated]
    exprs = [_ZERO, _ONE]
    for level, zero, one in _interior(nodes):
        low = _reference(names.get(zero), width) or exprs[zero]
        high = _reference(names.get(one), width) or exprs[one]
        exprs.append(
            _mux(selectors[level], low, high, complements[level], masks[level])
        )
    assigned: list[tuple[int | str, _Expr]] = [
        (name, _Expr("not", children=(selector,)))
        for selector, name in zip(selectors, negated, strict=True)
        if name is not None
    ]
    assigned.sort(key=lambda pair: pair[0])
    assigned += [
        (
            f":{name}",
            _Expr(
                "mingle",
                children=(
                    selectors[level],
                    complements[level] or _Expr("not", children=(selectors[level],)),
                ),
            ),
        )
        for level, name in enumerate(mask_names)
        if name is not None
    ]
    assigned += [(names[node], exprs[node]) for node in names]
    result = _Expr("not", children=(exprs[root],)) if flip else exprs[root]
    return _program(n, assigned, result, width)


def _interior(nodes: Sequence[_Node]) -> Sequence[_Node]:
    """Return the nodes after the two constants (ids 0 and 1)."""
    return nodes[2:]


def _mux_chars(
    node: _Node,
    selector: _Expr,
    complement: _Expr | None,
    mask: _Expr | None,
    text: list[int],
) -> int:
    """Price a folded mux without re-rendering either child's subtree."""
    _, zero, one = node
    selected = len(selector.render())
    if mask is not None:
        if zero == 0 and one == 1:
            return selected
        return 6 + len(mask.render()) + text[zero] + text[one]
    negated = len(complement.render()) if complement is not None else 11 + selected
    if zero == 0:
        return selected if one == 1 else 9 + selected + text[one]
    if one == 0:
        return negated if zero == 1 else 9 + negated + text[zero]
    if zero == 1:
        return 9 + negated + text[one]
    if one == 1:
        return 9 + selected + text[zero]
    frame = 9 + selected + negated
    return frame + text[zero] + text[one]


class _Usage(NamedTuple):
    """Fold categories whose local frames respond differently to aliasing."""

    positive: int = 0
    negative: int = 0
    complement: int = 0
    full: int = 0


class _AliasCost(NamedTuple):
    """One level's local prices; no graph state survives the alias choice."""

    uses: _Usage
    selector: int
    negated: int
    raw: int
    mask: int

    def __call__(self, mode: tuple[bool, bool]) -> tuple[int, int]:
        neg, named = mode
        positive, negative, complement, full = self.uses
        if named:
            definition = (
                7 + _STATEMENT_OVERHEAD + self.mask + 3 + self.selector + self.raw
            )
            total = definition + (positive + negative) * (8 + self.mask)
            total += complement * (10 + self.mask) + full * (6 + self.mask)
        else:
            child = self.negated if neg else self.raw
            total = (7 + _STATEMENT_OVERHEAD + self.negated + self.raw) if neg else 0
            total += positive * (9 + self.selector) + negative * (9 + child)
            total += complement * child + full * (9 + self.selector + child)
        return total, int(neg) + int(named)


def _aliases(
    nodes: Sequence[_Node], selectors: list[_Expr]
) -> tuple[list[int | None], list[int | None]]:
    """Price inline, negation-only or mask-only local spellings.

    A named mask also shortens constant folds except a bare selector, so its
    complement is used only once and cannot justify a separate alias.
    """
    n = len(selectors)
    uses = [_Usage() for _ in range(n)]
    for level, zero, one in _interior(nodes):
        current = uses[level]
        if zero == 0 and one == 1:
            continue
        if zero == 1 and one == 0:
            current = current._replace(complement=current.complement + 1)
        elif zero == 0 or one == 1:
            current = current._replace(positive=current.positive + 1)
        elif one == 0 or zero == 1:
            current = current._replace(negative=current.negative + 1)
        else:
            current = current._replace(full=current.full + 1)
        uses[level] = current
    negated: list[int | None] = [None] * n
    masks: list[int | None] = [None] * n
    count = 0
    for level in range(n - 1, -1, -1):
        selector = selectors[level]
        raw = len(_Expr("not", children=(selector,)).render())
        scalar = n + 2 + count
        mask = selector.value + 1
        prices = _AliasCost(
            uses[level], len(selector.render()), len(f".{scalar}"), raw, len(f":{mask}")
        )
        neg, named = min(
            ((False, False), (True, False), (False, True)), key=prices.__call__
        )
        if neg:
            negated[level] = scalar
            count += 1
        if named:
            masks[level] = mask
    return negated, masks


def _variable(name: int | None) -> _Expr | None:
    """Return the expression reading ``.name``, or ``None`` for no name."""
    return None if name is None else _Expr("input", name - 1)


def _spill(top: int) -> int:
    """Return the array width for names up to ``top``; 0 when all fit as variables.

    ``S = top - 65535`` names spill; ``ceil(sqrt(S))`` per array keeps one
    element write at O(sqrt(S)), the interpreter copying the array and the
    array map per write.
    """
    spilled = top - _VARIABLE_MAX
    return isqrt(spilled - 1) + 1 if spilled > 0 else 0


def _target(name: int | str, width: int) -> str:
    """Spell a scalar/shared array target, or preserve a colon-mask target."""
    if isinstance(name, str):
        return name
    if name <= _VARIABLE_MAX:
        return f".{name}"
    index = name - _VARIABLE_MAX - 1
    return f",{index // width + 1} SUB #{index % width + 1}"


def _reference(name: int | None, width: int) -> _Expr | None:
    """Return the expression reading shared ``name``, or ``None`` for no name."""
    if name is None or name <= _VARIABLE_MAX:
        return _variable(name)
    return _Expr("element", text=_target(name, width))


def _program(
    n: int, assigned: list[tuple[int | str, _Expr]], result: _Expr, width: int = 0
) -> TemplateLayout:
    """Return the polite template: inputs, arrays, shared names, result, output."""
    statements: list[_Statement] = [(f".{n - i} <- ", _INPUT) for i in range(n)]
    if width:
        last = max(name for name, _ in assigned if isinstance(name, int))
        arrays = (last - _VARIABLE_MAX - 1) // width + 1
        statements += [f",{j} <- #{width}" for j in range(1, arrays + 1)]
    statements += [
        f"{_target(name, width)} <- {expr.render()}" for name, expr in assigned
    ]
    statements.append(f".{n + 1} <- {result.render()}")
    statements += [f"READ OUT .{n + 1}", "GIVE UP"]
    return _polite(statements)


def _polite(statements: list[_Statement]) -> TemplateLayout:
    """Mark one statement in five PLEASE, rounding up."""
    polite = max(1, (len(statements) + 4) // 5)

    def parts() -> Iterator[TemplateToken]:
        for i, statement in enumerate(statements):
            if i:
                yield "\n"
            yield "PLEASE " if i < polite else "DO "
            if isinstance(statement, str):
                yield statement
            else:
                yield from statement

    return layout_fragments(parts(), char=descriptor.TEMPLATE_CHAR)


def _same_layout(template: str, plain: str, _layout: object) -> bool:
    """Compare whole statements in the supplied layout."""
    return _intercal_tokens(template) == _intercal_tokens(plain)


def intercal_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _raced(request.table, request.width)


def intercal_balance_request(request: BalanceRequest) -> TemplateLayout:
    """Pack rows and preserve the ordered input slots."""
    return balance_intercal(request.template_source())
