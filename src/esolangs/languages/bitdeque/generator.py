"""Bitdeque Boolean template generator: a deque load, then a pop-and-GOTO tree.

The default load pushes each bit as the fixed pair ``PUSH INVERT`` / ``INVERT
PUSH`` (``2n`` commands); narrow short loads use 15n commands with jumps.
Each node pops one bit and
``GOTO``s its one-subtree, and a leaf drains the deque, pushes the answer and
returns through a low-address trampoline to two final inversions. Split order
is input order
(a greedy reorder saved 0.9% at n=8, 60 random tables); rotations happen
inside the tree, so the load is byte-identical under every order.  Constant
subtrees are one leaf and a repeated subtree at its level is reached by
``GOTO``.  A node over both constants echoes where that is shorter: it
injects its bit at the head and pops the rest once (x1 at n=8: 269 -> 207).

From six inputs the tree races unary selectors and shared suffix words.
A table symmetric in its essential inputs instead pops one stored answer
a set input (:func:`_counted`): majority at n=12 1,206 -> 679 chars.
A table few states answer races a loop over the inputs (:mod:`.walk`): two
adjacent ones at n=12 811 -> 432 chars, two numbers compared 2,629 -> 662,
their bits in step.

Size:
    O(n) for parity and and, O(T) for dense tables;
    n=8 zero: 136 chars; n=10 parity: 349 chars,
    n=10 and: 356 chars, n=10 random 1847: 4,657 chars.

Decisions:
    A deque's ``EJECT``/``INJECT`` work the head, so any bit reaches an end at
    two commands per position: measured, not modelled.  Sharing: n=4, all
    65,536 tables, none longer ([ablations.subtree_sharing]).  A linear
    discard lookup raced the tree and won on 0 of 215 tables (random, parity,
    and, majority; n=5..9): retired.
"""

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from itertools import islice
from math import isqrt

from esolangs._bindings import TEMPLATE_CHAR, runs
from esolangs.generation.decision import DecisionLayers, decision_layers
from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import symmetric_outputs
from esolangs.generation.machine import STATES, machine
from esolangs.generation.projection import (
    SignedSum,
    essential_inputs,
    input_weights,
    named_orders,
    read_at,
    signed_sums,
)
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import (
    InputSlot,
    TemplateLayout,
    TemplateToken,
    layout_fragments,
    layout_tokens,
)
from esolangs.generation.token_balance import CELL_ASPECT, rendered_side
from esolangs.generation.wrap import balance_score
from esolangs.languages.bitdeque._banks import bank_bits, bank_tokens
from esolangs.languages.bitdeque.walk import walk

__all__ = ["BITDEQUE_PAIR", "bitdeque", "bitdeque_setters"]


BITDEQUE_PAIR = ("PUSH INVERT", "INVERT PUSH")

_BITDEQUE_SHORT_PAIR = ("POP  ", "EJECT")
_PRELUDE_LEN = 5
#: One setter run: a token of template text, two commands once filled.
_SETTER = InputSlot(len(BITDEQUE_PAIR[0]), BITDEQUE_PAIR)
_SHORT_SETTER = InputSlot(5, _BITDEQUE_SHORT_PAIR)
_SHORT_BLOCK = 15
#: ``INVERT``, a newline and ``PUSH`` padded to ``INVERT``'s six.
_SPLIT_PAIR = 13


def bitdeque(truth_table: str, width: int | None = None) -> str:
    """Build a Bitdeque template for ``truth_table`` (length ``2**n``, MSB first).

    ``width`` wraps the program on a grid; below 11 with n <= 4 it uses the
    short load.
    """
    return _layout(truth_table, width).source


def _layout(truth_table: str, width: int | None) -> TemplateLayout:
    small = len(truth_table) <= 16
    short = small and width is not None and width < len(BITDEQUE_PAIR[0])
    # Raced unwrapped, so padding never changes the tokens.
    best = _raced(truth_table, short=short)
    return best if width is None else _wrapped(_bitdeque_tokens(best.tokens()), width)


def _source_length(layout: TemplateLayout) -> int:
    return len(layout.source)


def _raced(truth_table: str, *, short: bool) -> TemplateLayout:
    """Return the shortest route's one-line layout."""
    return min(_routes(truth_table, short=short), key=_source_length)


def _routes(truth_table: str, *, short: bool) -> list[TemplateLayout]:
    """Return the one-line layouts, without a route sure to be longer."""
    routes = [layout_tokens(_bitdeque_ordered(truth_table, short=short))]
    n = len(truth_table).bit_length() - 1
    if not short:
        routes += map(layout_tokens, _counted(truth_table, n))
    if truth_table.count(truth_table[0]) == len(truth_table):
        return routes
    # As given and, for two numbers, with the halves in step.
    orders = islice(named_orders(range(n)), 0 if short else 2 - n % 2)
    for step, order in enumerate(orders):
        # A lane is an EJECT, an INVERT and a GOTO, 20 characters.
        states = min(STATES, min(map(_source_length, routes)) // 20)
        found = machine(read_at(truth_table, order, n), states)
        if found is not None:
            routes.append(layout_tokens(walk(found, n, _SETTER, halves=step > 0)))
    if n < 6:
        return routes
    essential = essential_inputs(truth_table, n)
    positions = (
        [essential, list(range(n))] if 6 <= len(essential) < n else [list(range(n))]
    )
    for inputs in positions:
        _, suffix = bank_bits(len(inputs))
        # Each table word costs a POP and a GOTO, including their separators.
        words = 1 << (len(inputs) - suffix)
        if min(map(_source_length, routes)) > 11 * words:
            projected = read_at(truth_table, inputs, n)
            routes.append(layout_tokens(bank_tokens(projected, inputs, n, _SETTER)))
    return routes


def _bitdeque_short_load(n: int) -> list[TemplateToken]:
    """Bracket stored inputs with head one/tail zero before each setter.

    Loads each input via POP/EJECT on fresh zero/one endpoints, 15 commands each.
    """
    tokens: list[TemplateToken] = []
    for i in range(n):
        # The block's first command, counted from 1 as ``GOTO`` counts.
        at = _PRELUDE_LEN + 1 + _SHORT_BLOCK * i
        # POP/EJECT selects zero/one. Both branches remove the other
        # sentinel, append the selected bit, and restore register zero.
        tokens.extend(
            [
                "INVERT",
                "INJECT",
                "INVERT",
                "PUSH",
                _SHORT_SETTER,
                f"GOTO {at + 11}",
                "EJECT",
                "INVERT",
                "PUSH",
                "INVERT",
                f"GOTO {at + 14}",
                "POP",
                "INVERT",
                "PUSH",
                "INVERT",
            ]
        )
    return tokens


def _cell_pair(size: int) -> tuple[str, str]:
    """Return the balanced grid's pair of ``size`` characters.

    Thirteen spells a pair split over a row end; the grid's cells are at
    least seven wide, so a pair inside a row takes fourteen or more.
    """
    gap = "\n" if size == _SPLIT_PAIR else " " * (size - 12)
    return f"PUSH  {gap}INVERT", f"INVERT{gap}PUSH  "


def bitdeque_setters(template: str, n: int) -> tuple[tuple[str, str], ...]:
    """Resolve each run's pair by its length, or the short load by its prefix."""
    sizes = [len(run) for run in re.findall(re.escape(TEMPLATE_CHAR) + "+", template)]
    if len(sizes) == n and all(size >= _SPLIT_PAIR for size in sizes):
        return tuple(map(_cell_pair, sizes))
    normalized = " ".join(template.split())
    header = re.match(r"GOTO 4 INVERT GOTO 5 GOTO [0-9]+ INVERT ", normalized)
    short_count = template.count(TEMPLATE_CHAR) // 5
    short_load = layout_tokens(_bitdeque_short_load(short_count)).source
    short = header is not None and normalized[header.end() :].startswith(
        short_load + " "
    )
    pair = _BITDEQUE_SHORT_PAIR if short else BITDEQUE_PAIR
    setters = (pair,) * n
    if template.count(TEMPLATE_CHAR) == 5 * n:
        # Called only to raise if the runs do not match the setters.
        runs(template, TEMPLATE_CHAR, setters)
    return setters


@dataclass
class _BitdequeTreeBuilder:
    """Emit the pop-and-GOTO tree, remembering where each subtree was placed.

    ``placed`` maps a subtree id to the command address (counted from 1) of
    its first emitted copy; a repeat is reached by ``GOTO`` to that copy
    instead of being emitted again, so the walk's address arithmetic and
    the placement table live here rather than in shared closure cells.
    """

    n: int
    diagram: DecisionLayers
    placed: dict[int, int] = field(default_factory=dict)
    #: Print the last bit itself, or its complement, at a last level whose
    #: leaves differ.  Only while at most one constant kind sits above the
    #: leaves: with both placed, a node reaches them by two ``GOTO`` stubs,
    #: which is shorter ([ablations.last_level_forms]).
    last_forms: bool = False
    #: Echo a node over both constants: ``INJECT`` its bit at the head and
    #: pop the rest once, instead of a leaf of n+1 pops each.
    echo: bool = False

    def leaf(self, answer: str) -> list[str]:
        """Emit a leaf for ``answer``."""
        # Drain n+1 POPs, push the answer, INVERT restores the register, and
        # GOTO 1 halts through the low-address trampoline.
        out = ["POP"] * (self.n + 1)
        if answer == "1":
            out.append("INVERT")
        out.append("PUSH")
        if answer == "0":
            out.append("INVERT")
        out.append("GOTO 1")
        return out

    def walk(self, level: int, key: int, at: int) -> list[str]:
        """Emit the subtree ``key`` at ``level``, its first command at ``at``.

        A subtree already emitted is reached by ``GOTO`` to its first copy:
        a one-child's node operand, or ``INVERT GOTO`` where a zero-child
        falls in (``GOTO`` is taken on a one, and the register holds the
        zero just popped).  Every subtree opens with a pop, so it ignores
        the register it is entered with.  Equal halves drop the node's
        ``GOTO``: the zero subtree is the only one.
        """
        if key in self.placed:
            return ["INVERT", f"GOTO {self.placed[key]}"]
        self.placed[key] = at
        if key < 2:
            return self.leaf(str(key))
        zero_key, one_key = self.diagram.children[level][key]
        if self.last_forms and level == self.n - 1:
            flip = [] if (zero_key, one_key) == (0, 1) else ["INVERT"]
            return ["POP", *flip, "PUSH", "GOTO 1", "INVERT", "GOTO 1"]
        rotation = "POP" if level == self.n - 1 else "EJECT"
        if (
            self.echo
            and level < self.n - 1
            and {zero_key, one_key} == {0, 1}
            and not self.placed.keys() & {0, 1}
        ):
            # The register holds the popped bit; ``GOTO 1 INVERT GOTO 1``
            # leaves on either value of the last bit popped.
            flip = ["INVERT"] if zero_key else []
            rest = ["POP"] * (self.n - 1 - level)
            return [rotation, *flip, "INJECT", *rest, "GOTO 1", "INVERT", "GOTO 1"]
        if zero_key == one_key and zero_key not in self.placed:
            return [rotation, *self.walk(level + 1, zero_key, at + 1)]
        below = at + 2
        zero = self.walk(level + 1, zero_key, below)
        if one_key in self.placed:
            return [rotation, f"GOTO {self.placed[one_key]}", *zero]
        one = self.walk(level + 1, one_key, below + len(zero))
        return [rotation, f"GOTO {below + len(zero)}", *zero, *one]

    def build(self, start: int) -> list[str]:
        """Emit the whole tree, its first command at address ``start``."""
        return self.walk(0, self.diagram.root, start)


def _bitdeque_ordered(truth_table: str, *, short: bool = False) -> list[TemplateToken]:
    """Return the shorter tree, with and without echoes; see :func:`_tree`."""
    plain = _tree(truth_table, short=short, echo=False)
    echoed = _tree(truth_table, short=short, echo=True)
    return min(plain, echoed, key=lambda tokens: len(layout_tokens(tokens).source))


def _tree(truth_table: str, *, short: bool, echo: bool) -> list[TemplateToken]:
    """Emit the Bitdeque template; see :func:`bitdeque`.

    Level ``i`` consumes input ``i`` from the head (``EJECT``); the last
    level's lone bit is popped.  Bits are pushed in stream order so ``EJECT``
    yields the MSB first; the register flips after every load block, so
    odd load positions push complemented;
    the tree reads the table with those inputs complemented back
    (``row ^ mask``), a relabelling that folds as the table did.
    """
    n = _validate_truth_table(truth_table)
    if not short and truth_table.count(truth_table[0]) == len(truth_table):
        # [ablations.constant_table_audit_20261101]: no branch needs a trampoline.
        tokens: list[TemplateToken] = [*[_SETTER] * n, *["POP"] * (n + 1)]
        tokens += (["INVERT"] if truth_table[0] == "1" else []) + ["PUSH"]
        return tokens
    # Level ``level`` tests input ``level``, whose load position is its name;
    # the row bit for a level is ``n - 1 - level``.
    mask = 0 if short else sum(1 << (n - 1 - level) for level in range(n) if level % 2)
    seen = "".join(truth_table[row ^ mask] for row in range(2**n))

    # Commands count from 1.  Initially command 1 falls through on zero and
    # commands 2/3 skip the trampoline.  A leaf returns with one, so ``GOTO
    # 1`` reaches command 4; only that command carries the widening end
    # address.
    prelude = ["GOTO 4", "INVERT", "GOTO 5", "GOTO@END", "INVERT"]
    # The setters read the route off the prelude's opening ``GOTO 4``.
    load = _bitdeque_short_load(n) if short else [_SETTER] * n
    # Each linear run fills to two commands.
    load_len = _SHORT_BLOCK * n if short else 2 * n

    # A node spends its EJECT/POP and its ``GOTO`` before either
    # subtree. Commands count from 1; the load occupies ``load_len`` commands
    # ahead of the tree, so the ``GOTO`` operands are right after substitution.
    diagram = decision_layers(seen)
    constants = {key for layer in diagram.children for key in layer if key < 2}
    builder = _BitdequeTreeBuilder(
        n=n,
        diagram=diagram,
        last_forms=len(constants) < 2,
        echo=echo,
    )
    tree = builder.build(len(prelude) + load_len + 1)
    end = len(prelude) + load_len + len(tree) + 1
    prelude[3] = f"GOTO {end}"
    # Land on real commands, restoring the register before falling through.
    return [*prelude, *load, *tree, "INVERT", "INVERT"]


def _counted(truth_table: str, n: int) -> list[list[TemplateToken]]:
    """Pop each set input's weight in answers off the tail, a program a sum.

    After the load the answers are pushed behind the inputs, sum 0's last;
    a negative weight pops on a clear input.  Each read ejects its
    input and jumps over the ``POP``s on a 1 in the register, so an input at an
    odd load position, stored complemented, pops when set, and one at an
    even position takes an ``INVERT`` first.  Negating every weight,
    answers reversed, moves that ``INVERT`` to the odd positions.
    The last ``POP`` takes the answer and branches to one of two leaves,
    which drain what is left: the other answers and any trailing inputs.
    """
    used = essential_inputs(truth_table, n)
    symmetric = symmetric_outputs(read_at(truth_table, used, n), len(used))
    if symmetric is None:
        lookups = signed_sums(input_weights(truth_table, n))
    elif len(set(symmetric)) < 2:
        return []
    else:
        lookups = [SignedSum(tuple(int(i in used) for i in range(n)), 0, symmetric)]
    prelude = ["GOTO 4", "INVERT", "GOTO 5", "GOTO@END", "INVERT"]

    def body(weights: Sequence[int], answers: str) -> list[str]:
        out: list[str] = []
        register = str(n % 2)
        # The tail answers for no pops.
        for answer in reversed(answers):
            if answer != register:
                out.append("INVERT")
                register = answer
            out.append("PUSH")
        at = len(prelude) + 2 * n + len(out) + 1
        for slot in range(used[-1] + 1):
            # The stored bit is the input at even load positions.
            direct = (slot % 2 == 0) == (weights[slot] < 0)
            pops = ["POP"] * abs(weights[slot])
            if slot not in used:
                block = ["EJECT"]
            elif direct:
                block = ["EJECT", f"GOTO {at + 2 + len(pops)}", *pops]
            else:
                block = ["EJECT", "INVERT", f"GOTO {at + 3 + len(pops)}", *pops]
            out += block
            at += len(block)
        # One past the most left: the last drain pops an empty deque.
        drain = ["POP"] * (len(answers) + n - 1 - used[-1])
        zero = [*drain, "PUSH", "INVERT", "GOTO 1"]
        return [
            *out,
            "POP",
            f"GOTO {at + 2 + len(zero)}",
            *zero,
            *drain,
            "INVERT",
            "PUSH",
            "GOTO 1",
        ]

    bodies = []
    for weights, _, answers in lookups:
        bodies.append(body(weights, answers))
        bodies.append(body([-weight for weight in weights], answers[::-1]))
    programs: list[list[TemplateToken]] = []
    for out in bodies:
        prelude[3] = f"GOTO {len(prelude) + 2 * n + len(out) + 1}"
        programs.append([*prelude, *[_SETTER] * n, *out, "INVERT", "INVERT"])
    return programs


def _bitdeque(program: str, width: int) -> str:
    """Wrap Bitdeque on a grid, keeping each ``GOTO`` with its target operand."""
    return _wrapped(_bitdeque_tokens(program.split()), width).source


def _is_pair(token: TemplateToken) -> bool:
    """Whether ``token`` is an unfilled load pair: two commands in one run."""
    return len(token) == len(BITDEQUE_PAIR[0]) and (
        isinstance(token, InputSlot) or token == TEMPLATE_CHAR * len(token)
    )


def _cell(tokens: Sequence[TemplateToken]) -> int:
    """Return the longest command's width, at least seven for :func:`_cell_pair`."""
    return max([7, *(len(token) for token in tokens if not _is_pair(token))])


def _wrapped(tokens: Sequence[TemplateToken], width: int) -> TemplateLayout:
    """Lay out as many command columns as ``width`` holds.

    A pair takes two cells but keeps the default single-spaced fill, so one
    that meets the row end moves down whole and leaves its row short.
    """
    cell = _cell(tokens)
    per_row = max(1, (width + 1) // (cell + 1))
    parts: list[TemplateToken] = []
    used = pad = 0
    for token in tokens:
        span = 2 if _is_pair(token) else 1
        if used and used + span > per_row:
            parts.append("\n")
            used = 0
        elif used:
            parts.append(" " * pad)
        parts.append(token)
        used += span
        pad = span * (cell + 1) - len(token)
    return layout_fragments(parts)


def _full_grid(tokens: Sequence[TemplateToken], columns: int) -> TemplateLayout:
    """Lay out ``columns`` commands on every row but the last.

    ``GOTO N`` is then row ``(N - 1) // columns``, column ``(N - 1) %
    columns``.  A pair at the row end carries the newline in its fill.
    """
    cell = _cell(tokens)
    parts: list[TemplateToken] = []
    at = pad = 0
    for token in tokens:
        if at:
            parts.append(" " * pad if at % columns else "\n")
        if _is_pair(token):
            split = at % columns == columns - 1
            size = _SPLIT_PAIR if split else cell + 7
            parts.append(InputSlot(size, _cell_pair(size)))
            at += 2
            pad = cell - 5
        else:
            parts.append(token)
            at += 1
            pad = cell + 1 - len(token)
    return layout_fragments(parts)


def _bitdeque_tokens(program: Iterable[TemplateToken]) -> list[TemplateToken]:
    """Return Bitdeque commands with their attached branch operands."""
    tokens: list[TemplateToken] = []
    for token in program:
        if tokens and tokens[-1] == "GOTO" and isinstance(token, str):
            tokens[-1] = f"GOTO {token}"
        else:
            tokens.append(token)
    return tokens


def bitdeque_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table, request.width)


def bitdeque_balance_request(request: BalanceRequest) -> TemplateLayout:
    """Return the squarest grid of any route, its rows holding equal commands."""
    # The shortest may have the most commands: side 120 of 327 characters,
    # where another route's is 31.
    routes = [request.template_source(), *_routes(request.table, short=False)]
    return min(map(_squarest, routes), key=lambda grid: balance_score(grid.source))


def _squarest(layout: TemplateLayout) -> TemplateLayout:
    tokens = _bitdeque_tokens(layout.tokens())
    stride = _cell(tokens) + 1
    size = len(tokens) + sum(map(_is_pair, tokens))
    root = isqrt(CELL_ASPECT * size // stride)

    def rank(columns: int) -> tuple[int, int]:
        rows = -(-size // columns)
        return rendered_side(columns * stride - 1, rows), columns

    # Width grows and height falls with the columns; they cross at the root.
    return _full_grid(tokens, min(range(max(1, root - 1), root + 3), key=rank))
