"""Turing Code Boolean program generator: a table on the tape, halved per input.

The tape is a marker ``""``, the inputs (``0`` or ``1``), a second marker,
the table and the end ``"e"``.  An input 0 is the blank, so the reader
marks its place rather than erasing it: ``W`` erases the marker and ``R``
reads the input after it, writing the marker over it; ``P`` or ``Q``
carries its bit right past the second marker into ``K`` (bit 0) or ``D``
(bit 1), which sweep the table to ``"e"``; ``B`` and ``W`` walk back to the
first marker.  When ``R`` meets the second, ``C`` erases it and the end
and writes 1 over a surviving false or 2 over a true, so the
tape prints ``[1]`` or ``[2]``: every route's answers, the least nonzero
pair, since the printed tape drops its blank ends, and one width so its
shape tells nothing.

A cell holds one block of ``2^d`` rows, numbered by hash-consed content:
the first d inputs decode it, ``K`` keeping the half where that input is
0 and ``D`` the other.  The rest filter rows, one number each (1 true):
``K`` keeps the live cells at even places and ``D`` those at odd ones,
erasing the others, so cells run in bit-reversed row order.  An
inessential input is erased unread behind a ``3`` cell.

A candidate puts the table first and the inputs after it
(:func:`_table_first`): the walk back is the reader, the sweeps turn on the
blank left of the tape and erased cells are ``""``, so the marker, the end
and four states go.  It walks the top cells once an input, so it wins
where they are few: random n=8 0.873 (2026-12-27), none at n=10 and over.

A table that few states answer (:mod:`esolangs.generation.machine`) is not on
the tape: the head walks the inputs and the state is the answer
(:func:`_walk`), divisibility by 5 at n=12 2,535 -> 196 chars
(2026-12-26).

Size:
    O(T/2^d) table cells and the rules for the distinct blocks (:func:`_depth`):
    O(T).  n=4 parity: 96 chars, n=6 parity: 100 chars,
    n=8 random 1847: 558 chars (table first; 643 without),
    n=10 random 1847: 1,385 chars, n=16 random 1847: 36,325 chars.

Decisions:
    The answers are the least nonzero cells, 1 and 2 (minimal answers,
    docs/limitations.md).  A constant table's ``C`` erases the inputs,
    reading 0 and 1, and writes the answer on the marker after them by a
    rule rather than finding it on the tape.
    The screen's forward decision graph (n+1 steps) measured 9,554 chars
    at n=10 and its string table swept per input 4,572; size comes first.
    Blocks decode in their own levels ([ablations.blocks_20261129]).
    Retired for the 12 benchmark tables' bar of 10%: a walk from the last input
    and shorter names for frequent blocks saved nothing, trying every depth
    1.6%, two numbers' bits put in step 9.3% on one table.
"""

import itertools
import re
from collections.abc import Iterator

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import machine
from esolangs.generation.projection import read_at, readings
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import (
    InputSlot,
    TemplateLayout,
    layout_fragments,
)
from esolangs.generation.token_balance import balanced_token_width
from esolangs.generation.wrap import balance_score
from esolangs.languages.turing_code.descriptor import PAIR, TEMPLATE_CHAR

_HEAD = "!!DTM\nset tape ["
_INPUT = InputSlot(1, PAIR)
_MARK, _END = '""', '"e"'
#: Before an inessential input; only the input-side states see it.
_SKIP = 3
#: After the inputs when the table is first: inputs are 0 or 1, and 0 is also
#: the blank past the tape.
_LAST = 2
_TRUE = 1
#: The cells the halted tape keeps for a 0 and a 1: the least nonzero
#: pair, so the dump never drops them, one digit each.
_ANSWER = (1, 2)


class _Blocks:
    """Blocks of rows, hash-consed: ids 0 and 1 are rows, others pairs.

    ``join(a, b)`` puts ``b``'s rows after ``a``'s at a new innermost
    bit, so the halves split on the outermost bit; each is built from the
    parts' halves, so a distinct block costs O(1).
    """

    def __init__(self) -> None:
        self.ids: dict[tuple[int, int], int] = {}
        self.halves: list[tuple[int, int]] = [(0, 0), (1, 1)]

    def join(self, left: int, right: int) -> int:
        key = (left, right)
        if key not in self.ids:
            if left < 2:
                halves = key
            else:
                (l0, l1), (r0, r1) = self.halves[left], self.halves[right]
                halves = (self.join(l0, r0), self.join(l1, r1))
            self.ids[key] = len(self.halves)
            self.halves.append(halves)
        return self.ids[key]


def _reversed_order(bits: int) -> list[int]:
    """Return the bit-reversal permutation of ``range(2**bits)``, in O(2**bits)."""
    order = [0]
    for _ in range(bits):
        order = [2 * x for x in order] + [2 * x + 1 for x in order]
    return order


def _rule(read: object, write: object, move: str, state: str) -> str:
    return f"{read},{write},{move},{state}"


def _state(name: str, rules: list[str]) -> str:
    return f"{name}{{{'|'.join(rules)}}}\n"


def _program(blocks: _Blocks, cells: list[int], depth: int, *, skips: bool) -> str:
    """Emit the tape's end and the rules for ``cells`` of ``2**depth`` rows."""
    levels = [list(dict.fromkeys(cells))]
    for _ in range(depth):
        below = dict.fromkeys(h for b in levels[-1] for h in blocks.halves[b])
        levels.append(list(below))
    levels[-1] = [0, 1]
    numbers = {_TRUE: _TRUE}
    for block in (b for level in levels for b in level):
        numbers.setdefault(block, len(numbers) + 1)
    # B walks back over the blocks the sweeps leave: every level below the
    # tape's, or the rows themselves when nothing decodes.
    seen_back = [b for level in levels[1:] or levels for b in level]
    marked = [_SKIP] if skips else []
    keep, drop = [], []
    for block in (b for level in levels[:-1] for b in level):
        zero, one = blocks.halves[block]
        keep.append(_rule(numbers[block], numbers[zero], "R", "K"))
        drop.append(_rule(numbers[block], numbers[one], "R", "D"))
    for row in (0, 1):
        keep.append(_rule(numbers[row], numbers[row], "R", "D"))
        drop.append(_rule(numbers[row], 0, "R", "K"))
    turn = _rule(_END, _END, "L", "B")
    clean = [
        _rule(numbers[0], _ANSWER[0], "R", "C"),
        _rule(_TRUE, _ANSWER[1], "R", "C"),
    ]
    rules = [
        _state(
            "R",
            [
                _rule(0, _MARK, "R", "P"),
                _rule(1, _MARK, "R", "Q"),
                _rule(_MARK, 0, "R", "C"),
                *(_rule(_SKIP, 0, "R", "S") for _ in marked),
            ],
        ),
        *(_state("S", [_rule(0, 0, "R", "R"), _rule(1, 0, "R", "R")]) for _ in marked),
        *(
            _state(
                name,
                [
                    *(_rule(s, s, "R", name) for s in (0, 1, *marked)),
                    _rule(_MARK, _MARK, "R", sweep),
                ],
            )
            for name, sweep in (("P", "K"), ("Q", "D"))
        ),
        _state("K", [*keep, _rule(0, 0, "R", "K"), turn]),
        _state("D", [*drop, _rule(0, 0, "R", "D"), turn]),
        _state(
            "B",
            [
                _rule(0, 0, "L", "B"),
                *(_rule(numbers[b], numbers[b], "L", "B") for b in seen_back),
                _rule(_MARK, _MARK, "L", "W"),
            ],
        ),
        _state(
            "W",
            [
                *(_rule(s, s, "L", "W") for s in (0, 1, *marked)),
                _rule(_MARK, 0, "R", "R"),
            ],
        ),
        _state("C", [_rule(0, 0, "R", "C"), *clean, _rule(_END, 0, "Z", "H")]),
    ]
    tape = "".join(f"{numbers[b]}," for b in cells)
    return f"{_MARK},{tape}{_END}]\nset state W\n{''.join(rules)}"


def _depth(m: int) -> int:
    """Return the inputs a cell packs of ``m``: the most ``d`` with 2^d + d <= m - 4.

    A cell of ``2^d`` rows may take ``2^2^d`` values, two rules each, so the
    ``2^(m-d)`` cells must outnumber them 16 to 1.
    """
    return max((d for d in range(m) if (1 << d) + d <= m - 4), default=0)


def _layout(truth_table: str) -> TemplateLayout:
    n = _validate_truth_table(truth_table)
    if (constant := constant_output(truth_table)) is not None:
        # ``C`` erases the inputs and writes the answer on the marker after
        # them: an answer cell on the tape would be a 1 that ``C`` erases as
        # an input.  The page's newlines stay.
        answer = _rule(_MARK, _ANSWER[int(constant)], "Z", "H")
        erase = [_rule(0, 0, "R", "C"), _rule(1, 0, "R", "C"), answer]
        tail = f",{_MARK}]\nset state C\n" + _state("C", erase)
        inputs = [*(_INPUT, ",") * n][:-1]
        return layout_fragments([_HEAD, *inputs, tail], char=TEMPLATE_CHAR)
    reads = readings(truth_table, n)
    layouts = [_looked_up(truth_table, used, n) for used in reads]
    layouts += [_table_first(truth_table, used, n) for used in reads]
    if (walk := _walk(truth_table)) is not None:
        tokens = [_HEAD, *(_INPUT, ",") * n, walk]
        layouts.append(layout_fragments(tokens, char=TEMPLATE_CHAR))
    return min(layouts, key=lambda layout: len(layout.source))


def _looked_up(truth_table: str, used: list[int], n: int) -> TemplateLayout:
    """Lay out the table of the ``used`` inputs, a skip cell before the others."""
    m = len(used)
    tokens: list[str | InputSlot] = [f"{_HEAD}{_MARK},"]
    for slot in range(n):
        if slot not in used:
            tokens.append(f"{_SKIP},")
        tokens.extend((_INPUT, ","))
    blocks = _Blocks()
    cells = [int(row) for row in read_at(truth_table, used, n)]
    depth = _depth(m)
    for _ in range(depth):
        cells = _pack(blocks, cells)
    cells = [cells[i] for i in _reversed_order(m - depth)]
    tokens.append(_program(blocks, cells, depth, skips=m < n))
    return layout_fragments(tokens, char=TEMPLATE_CHAR)


def _table_first(truth_table: str, used: list[int], n: int) -> TemplateLayout:
    """Lay out the table before the inputs, the reader being the walk back.

    The head starts on the table's first cell.  ``B`` walks right over erased
    inputs (``""``) and the table and erases the input it meets; ``K`` or
    ``D`` sweeps left and turns on the blank 0 left of the tape.  ``B``
    meeting the ``2`` after the last input (an input 0 is the blank, so the
    blank cannot end them) enters ``C``, which cleans
    leftward, writing 1 or 2 over the surviving row, and halts where no rule
    matches.  So there is no marker, no end cell and no ``R``, ``P``, ``Q``
    or ``W``; numbers start at 3, past the inputs and the ``2``, or at 4 past
    the skip cell.
    """
    m = len(used)
    blocks = _Blocks()
    cells = [int(row) for row in read_at(truth_table, used, n)]
    depth = _depth(m)
    for _ in range(depth):
        cells = _pack(blocks, cells)
    cells = [cells[i] for i in _reversed_order(m - depth)]
    skips = m < n
    levels = [list(dict.fromkeys(cells))]
    for _ in range(depth):
        below = dict.fromkeys(h for b in levels[-1] for h in blocks.halves[b])
        levels.append(list(below))
    levels[-1] = [0, 1]
    numbers: dict[int, int] = {}
    for block in (b for level in levels for b in level):
        numbers.setdefault(block, _SKIP + skips + len(numbers))
    keep, drop = [], []
    for block in (b for level in levels[:-1] for b in level):
        zero, one = blocks.halves[block]
        keep.append(_rule(numbers[block], numbers[zero], "L", "K"))
        drop.append(_rule(numbers[block], numbers[one], "L", "D"))
    for row in (0, 1):
        keep.append(_rule(numbers[row], numbers[row], "L", "D"))
        drop.append(_rule(numbers[row], _MARK, "L", "K"))
    marked = [_SKIP] if skips else []
    rules = [
        _state(
            "B",
            [
                _rule(_MARK, _MARK, "R", "B"),
                *(_rule(s, s, "R", "B") for s in dict.fromkeys(numbers.values())),
                _rule(0, _MARK, "L", "K"),
                _rule(1, _MARK, "L", "D"),
                *(_rule(_SKIP, _MARK, "R", "S") for _ in marked),
                _rule(_LAST, 0, "L", "C"),
            ],
        ),
        *(
            _state("S", [_rule(0, _MARK, "R", "B"), _rule(1, _MARK, "R", "B")])
            for _ in marked
        ),
        _state("K", [*keep, _rule(_MARK, _MARK, "L", "K"), _rule(0, 0, "R", "B")]),
        _state("D", [*drop, _rule(_MARK, _MARK, "L", "D"), _rule(0, 0, "R", "B")]),
        _state(
            "C",
            [
                _rule(_MARK, 0, "L", "C"),
                _rule(numbers[0], _ANSWER[0], "L", "C"),
                _rule(numbers[1], _ANSWER[1], "L", "C"),
            ],
        ),
    ]
    tokens: list[str | InputSlot] = [_HEAD]
    tokens.extend(f"{numbers[b]}," for b in reversed(cells))
    for slot in range(n):
        if slot not in used:
            tokens.append(f"{_SKIP},")
        tokens.extend((_INPUT, ","))
    tokens[-1] = f",{_LAST}]\nset state B\n{''.join(rules)}"
    return layout_fragments(tokens, char=TEMPLATE_CHAR)


def _names() -> Iterator[str]:
    """Yield state names, shortest first, never the halt state ``H``."""
    letters = "ABCDEFGIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
    for size in itertools.count(1):
        for name in itertools.product(letters, repeat=size):
            yield "".join(name)


def _walk(rows: str) -> str | None:
    """Return the tape's end and a machine over the inputs, None past its cap.

    A state erases an input and moves on; the last writes its answer, 1 or 2,
    on the marker.
    """
    if (found := machine(rows)) is None:
        return None
    names = [*itertools.islice(_names(), len(found.answers))]
    rules = []
    # The machine starts in its state 0.
    for state, (name, answer) in enumerate(zip(names, found.answers, strict=True)):
        body = [
            _rule(bit, 0, "R", names[to])
            for bit, to in enumerate(moves[state] for moves in found.moves)
            if to is not None
        ]
        if answer is not None:
            body.append(_rule(_MARK, _ANSWER[int(answer)], "Z", "H"))
        rules.append(_state(name, body))
    return f"{_MARK}]\nset state {names[0]}\n{''.join(rules)}"


def _pack(blocks: _Blocks, cells: list[int]) -> list[int]:
    """Pair rows differing in the last unpacked input."""
    half = len(cells) // 2
    return [
        blocks.join(left, right)
        for left, right in zip(cells[:half], cells[half:], strict=True)
    ]


def turing_code_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)


#: Widths tried either side of the plain wrap's, which counts no indent: 6
#: found the best of all widths on 86 tables at n=1..12, 4 missed by 6.7%.
_NEAR = 6
_SYMBOL = r'(?:"(?:[^"\\]|\\.)*"|\d+)'
#: Units a line break may follow: the parser skips whitespace after each, but
#: not inside a number, a string or ``name{``.  A rule stays whole.  ``set
#: state X`` keeps its trailing space so the next block's name stays apart.
_TOKEN = re.compile(
    rf"!!DTM|set tape \[|set state \w+ |\w+\{{|{_SYMBOL},{_SYMBOL},[RLZ],\w+\|?"
    rf"|{_SYMBOL}|[,\]}}]"
)


def turing_code_balance_request(request: BalanceRequest) -> TemplateLayout:
    """Refold the tape and blocks to a near-square width between tokens."""
    tokens: list[str | InputSlot] = []
    for fragment in request.template_source().fragments():
        if isinstance(fragment, InputSlot):
            tokens.append(fragment)
            continue
        text = re.sub(r"(set state \w+)\n", r"\1 ", fragment).replace("\n", "")
        found = _TOKEN.findall(text)
        if "".join(found) != text:
            raise AssertionError(f"Turing Code balance cannot tokenize {text!r}")
        tokens.extend(found)
    width = balanced_token_width(
        [
            "x" * len(token) if isinstance(token, InputSlot) else token
            for token in tokens
        ]
    )
    return min(
        (_folded(tokens, max(1, width + step)) for step in range(-_NEAR, _NEAR + 1)),
        key=lambda layout: balance_score(layout.source),
    )


def _folded(tokens: list[str | InputSlot], width: int) -> TemplateLayout:
    """Wrap at ``width`` so states show, as Markont's blocks do.

    A line inside a state is indented one space, a ``}`` that would end a line
    opens the next, and the last has its own.  This costs 7.7% in side
    at the median (Balanced layouts, docs/limitations.md).
    """
    out: list[str | InputSlot] = []
    column = 0
    inside = False
    for token in tokens:
        size = len(token)
        # A line holding only ``}`` takes the next state's name.
        if column and column + size > width and (column > 1 or out[-1] != "}"):
            last = out[-1]
            if last == "}":
                out[-1:] = ["\n", "}"]
                column = 1
            else:
                if isinstance(last, str):
                    out[-1] = last.rstrip(" ")
                column = int(inside and token != "}")
                out.append("\n" + " " * column)
        out.append(token)
        column += size
        if isinstance(token, str):
            inside = token.endswith("{") or (inside and token != "}")
    if out[-1] == "}" and column > 1:
        out[-1:] = ["\n", "}"]
    return layout_fragments(out, char=TEMPLATE_CHAR)
