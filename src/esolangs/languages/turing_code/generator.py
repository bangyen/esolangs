"""Turing Code Boolean program generator: a table on the tape, halved per input.

The tape is the inputs (``1`` or ``2``), the marker ``""``, the table and
the end ``"e"``.  ``R`` reads and erases the leftmost unread input; ``P``
or ``Q`` carries its bit right past the marker into ``K`` (bit 0) or
``D`` (bit 1), which sweep the table to ``"e"``; ``B`` and ``W`` walk back
to the next input.  When ``R`` meets the marker, ``C`` erases the marker,
the end and a surviving false, so the tape prints ``[1]`` or ``[]``.

A cell holds one block of ``2^d`` rows, numbered by hash-consed content:
the first d inputs decode it, ``K`` keeping the half where that input is
0 and ``D`` the other.  The rest filter rows, one number each (1 true):
``K`` keeps the live cells at even places and ``D`` those at odd ones,
erasing the others, so cells run in bit-reversed row order.  An
inessential input is erased unread behind a ``3`` cell.

A table that few states answer (:mod:`esolangs.generation.machine`) is not on
the tape: the head walks the inputs in either direction and the state is the
answer (:func:`_walks`), divisibility by 5 at n=12 1,197 -> 196 chars.
Four states first put two numbers' bits in step (:func:`_paired`): a < b
1,784 -> 324 chars.

Size:
    O(T/2^d) table cells and the rules for the distinct blocks; d
    covers all alphabets that fit, then deepens while the program shrinks: O(T).
    From sixteen inputs the tape starts with a power of two near n/2 rows
    per cell, so address and symbol widths cost O(T) bits together.
    n=4 parity: 96 chars, n=6 parity: 100 chars, n=10 random 1847: 1,370 chars
    n=16 random 1847: 35,717 chars

Decisions:
    The screen's forward decision graph (n+1 steps) measured 9,554 chars
    at n=10 and its string table swept per input 4,572; size comes first.
    Blocks decode in their own levels ([ablations.blocks_20261129]: 1370
    chars, against 2369 unpacked).
"""

import itertools
import re
from collections import Counter, defaultdict
from collections.abc import Iterator

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import STATES, machine
from esolangs.generation.projection import essential_inputs, named_orders, read_at
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import (
    InputSlot,
    TemplateLayout,
    layout_fragments,
)
from esolangs.generation.token_balance import balanced_token_width
from esolangs.generation.wrap import balance_score
from esolangs.languages.turing_code.descriptor import PAIR, TEMPLATE_CHAR

_INPUT = InputSlot(1, PAIR)
_MARK, _END = '""', '"e"'
#: Before an inessential input; only the input-side states see it.
_SKIP = 3
_TRUE = 1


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


def _tape_names(counts: Counter[int]) -> list[int]:
    """Give frequent blocks the shortest decimal names; keep ties in encounter order."""
    groups: dict[int, list[int]] = defaultdict(list)
    for block, count in counts.items():
        groups[count].append(block)
    # k distinct positive frequencies need at least k(k+1)/2 tape cells.
    return [block for count in sorted(groups, reverse=True) for block in groups[count]]


def _program(
    blocks: _Blocks, cells: list[int], depth: int, *, skips: bool
) -> tuple[str, str, int]:
    """Emit the tape and rules, and price this depth in encounter order."""
    counts = Counter(cells)
    levels = [list(counts)]
    for _ in range(depth):
        below = dict.fromkeys(h for b in levels[-1] for h in blocks.halves[b])
        levels.append(list(below))
    # Lower alphabets retain their numbering. Each top name occurs twice
    # in the rules, so only its multiplicity on the tape affects the choice.
    encounter_digits = len(cells)
    if len(counts) > 8:  # codes 2 through 9 have equal width
        encounter_digits = sum(
            count * len(str(code)) for code, count in enumerate(counts.values(), 2)
        )
        levels[0] = _tape_names(counts)
    numbers = {_TRUE: _TRUE}
    for block in (b for level in levels for b in level):
        numbers.setdefault(block, len(numbers) + 1)
    rows = levels[-1]
    inner = [b for level in levels[:-1] for b in level]
    # B walks back over the blocks the sweeps leave: every level below the
    # tape's, or the rows themselves when nothing decodes.
    seen_back = [b for level in levels[1:] or levels for b in level]
    marked = [_SKIP] if skips else []
    keep, drop = [], []
    for block in inner:
        zero, one = blocks.halves[block]
        keep.append(_rule(numbers[block], numbers[zero], "R", "K"))
        drop.append(_rule(numbers[block], numbers[one], "R", "D"))
    for row in rows:
        keep.append(_rule(numbers[row], numbers[row], "R", "D"))
        drop.append(_rule(numbers[row], 0, "R", "K"))
    turn = _rule(_END, _END, "L", "B")
    clean = [_rule(numbers[row], numbers[row] if row else 0, "R", "C") for row in rows]
    rules = [
        _state(
            "R",
            [
                _rule(1, 0, "R", "P"),
                _rule(2, 0, "R", "Q"),
                _rule(_MARK, 0, "R", "C"),
                *(_rule(_SKIP, 0, "R", "S") for _ in marked),
            ],
        ),
        *(_state("S", [_rule(1, 0, "R", "R"), _rule(2, 0, "R", "R")]) for _ in marked),
        *(
            _state(
                name,
                [
                    *(_rule(s, s, "R", name) for s in (1, 2, *marked)),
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
            [*(_rule(s, s, "L", "W") for s in (1, 2, *marked)), _rule(0, 0, "R", "R")],
        ),
        _state("C", [_rule(0, 0, "R", "C"), *clean, _rule(_END, 0, "Z", "H")]),
    ]
    transitions = "".join(rules)
    return (
        "".join(f"{numbers[b]}," for b in cells),
        transitions,
        len(transitions) + len(cells) + encounter_digits,
    )


def _layout(truth_table: str) -> TemplateLayout:
    n = _validate_truth_table(truth_table)
    constant = constant_output(truth_table)
    used = [] if constant is not None else essential_inputs(truth_table, n)
    essential = set(used)
    skips = len(used) < n
    tokens: list[str | InputSlot] = ["!!DTM\nset tape ["]
    for slot in range(n):
        if constant is None and slot not in essential:
            tokens.append(f"{_SKIP},")
        tokens.extend((_INPUT, ","))
    if constant is not None:
        tokens[-1] = "]\nset state C\n"
        erase = [_rule(1, 0, "R", "C"), _rule(2, 0, "R", "C")]
        if constant == "1":
            erase.append(_rule(0, _TRUE, "Z", "H"))
        tokens.append(_state("C", erase))
        return layout_fragments(tokens, char=TEMPLATE_CHAR)
    rows = read_at(truth_table, used, n)
    m = len(used)
    blocks = _Blocks()
    cells = [int(row) for row in rows]
    depth = min(m, (n // 2).bit_length() - 1) if n >= 16 else 0
    for _ in range(depth):
        cells = _pack(blocks, cells)
    best_table, best_rules, previous = _program(
        blocks, _bit_reversed(cells, m - depth), depth, skips=skips
    )
    # Try every block alphabet that can fit on the tape. Past that point
    # use encounter-order prices for stopping, so shorter spellings can
    # never exclude a previously visited depth.
    while depth < m:
        deeper = _pack(blocks, cells)
        packed, packed_rules, encounter_size = _program(
            blocks, _bit_reversed(deeper, m - depth - 1), depth + 1, skips=skips
        )
        length = len(packed) + len(packed_rules)
        if length < len(best_table) + len(best_rules):
            best_table, best_rules = packed, packed_rules
        if (1 << (depth + 1)) > m - depth - 1 and encounter_size >= previous:
            break
        depth, cells, previous = depth + 1, deeper, encounter_size
    tail = f"{_MARK},{best_table}{_END}]\nset state R\n{best_rules}"
    # A state can step over an ignored input as one more read, or past a skip
    # cell's own rules, so both spellings of the tape race.
    marks = 2 * (n - m)
    walks = [(len(walk), walk, False) for walk in _walks(truth_table, n)]
    if skips:
        walks += [
            (len(walk) + marks, walk, True) for walk in _walks(rows, m, skips=True)
        ]
    length, walk, marked = min(walks, default=(0, "", False))
    if walk and length < len(tail) + marks:
        tail = walk
        if not marked:
            tokens = [token for token in tokens if token != f"{_SKIP},"]
    layout = layout_fragments([*tokens, tail], char=TEMPLATE_CHAR)
    if n % 2 == 0 and not skips and (stepped := _paired(truth_table, n)) is not None:
        half = n // 2
        paired = [*(_INPUT, ",") * half, f"{_SKIP},", *("0,", _INPUT, ",") * half]
        other = layout_fragments([tokens[0], *paired, stepped], char=TEMPLATE_CHAR)
        layout = min(layout, other, key=lambda layout: len(layout.source))
    return layout


def _names() -> Iterator[str]:
    """Yield state names, shortest first, never the halt state ``H``."""
    letters = "ABCDEFGIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
    for size in itertools.count(1):
        for name in itertools.product(letters, repeat=size):
            yield "".join(name)


def _paired(rows: str, m: int) -> str | None:
    """Return the tape's end and a walk that takes the halves in step, or None.

    A 0 stands before each input of the second half and a skip cell before the
    first 0.  The leftmost input is carried to the first 0 left, until the skip
    cell is leftmost and the walk starts behind it, on the inputs in step.
    """
    _, order, *_ = named_orders(range(m))
    walk = next(_walks(read_at(rows, order, m), m), None)
    if walk is None:
        return None
    end, start, states = walk.split("\n", 2)
    used = states.count("\n")
    take, zero, one, back = itertools.islice(_names(), used, used + 4)
    over = [_rule(cell, cell, "R", "") for cell in (1, 2, _SKIP)]
    carry = [
        _rule(1, 0, "R", zero),
        _rule(2, 0, "R", one),
        _rule(_SKIP, 0, "R", start.removeprefix("set state ")),
    ]
    program = [_state(take, carry)]
    for name, cell in ((zero, 1), (one, 2)):
        stay = [rule + name for rule in over]
        program.append(_state(name, [*stay, _rule(0, cell, "L", back)]))
    stay = [_rule(cell, cell, "L", back) for cell in (1, 2, _SKIP)]
    program.append(_state(back, [*stay, _rule(0, 0, "R", take)]))
    return f"{end}\nset state {take}\n{states}{''.join(program)}"


def _walks(rows: str, m: int, *, skips: bool = False) -> Iterator[str]:
    """Yield the tape's end and a machine for each direction it can walk.

    A state erases an input and moves on; past the inputs it writes its answer,
    on the marker or on the 0 left of the tape.  Every symmetric table has a
    machine of a state a count.  A skip cell, met only on the way right, sends
    each state through its own two-rule detour.
    """
    limit = max(STATES, m + 1)
    for move, order in (("R", range(m)), ("L", range(m)[::-1])):
        if skips and move == "L":
            continue
        found = machine(read_at(rows, list(order), m), limit)
        if found is None:
            continue
        states = range(len(found.answers))
        names = _names()
        rules = []
        begin = name = next(names)
        if move == "L":
            name = next(names)
            turn = [_rule(1, 1, "R", begin), _rule(2, 2, "R", begin)]
            rules.append(_state(begin, [*turn, _rule(_MARK, 0, "L", name)]))
        # The machine starts in its state 0.
        named = [name, *itertools.islice(names, len(states) - 1)]
        for state, detour in zip(states, names, strict=False):
            body = [
                _rule(bit + 1, 0, move, named[to])
                for bit, to in enumerate(moves[state] for moves in found.moves)
                if to is not None
            ]
            if (answer := found.answers[state]) is not None:
                end = _MARK if move == "R" else 0
                body.append(_rule(end, int(answer), "Z", "H"))
            if skips:
                body.append(_rule(_SKIP, 0, "R", detour))
                back = [_rule(bit, 0, "R", named[state]) for bit in (1, 2)]
                rules.append(_state(detour, back))
            rules.append(_state(named[state], body))
        yield f"{_MARK}]\nset state {begin}\n{''.join(rules)}"


def _pack(blocks: _Blocks, cells: list[int]) -> list[int]:
    """Pair rows differing in the last unpacked input."""
    half = len(cells) // 2
    return [
        blocks.join(left, right)
        for left, right in zip(cells[:half], cells[half:], strict=True)
    ]


def _bit_reversed(cells: list[int], bits: int) -> list[int]:
    return [cells[i] for i in _reversed_order(bits)]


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
