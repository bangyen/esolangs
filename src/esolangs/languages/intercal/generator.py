"""INTERCAL Boolean generator: the table as sixteen-row words.

The last five inputs select a bit of each pair of words, the five before them one
of 32 such bits mingled together, and so on (:func:`_words`).  Two more programs
are raced against it: a table
symmetric in its essential inputs reads the answer off how many are set
(:func:`_counted`), and where few states read the inputs one at a time an array
holds the moves (:func:`_walked`).

Size:
    O(T) for dense tables;
    n=8 zero: 129 chars; n=10 parity: 104 chars,
    n=10 random 1847: 959 chars.

Decisions:
    Inputs remain in physical order.
    ``balance=True`` packs short statements into shared rows
    ([ablations.balance_packed_rows]).
"""

import re
from collections.abc import Iterator, Sequence

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output, symmetric_outputs
from esolangs.generation.machine import Machine, machine, stays
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import (
    InputSlot,
    TemplateLayout,
    TemplateToken,
    layout_fragments,
    layout_tokens,
)
from esolangs.generation.wrap import balance_score
from esolangs.languages.intercal import descriptor

_INPUT = InputSlot(2, descriptor.PAIR)
type _Statement = str | tuple[TemplateToken, ...]


def intercal(truth_table: str, width: int | None = None) -> str:
    """Return a polite C-INTERCAL template computing ``truth_table``.

    A ``width`` breaks over-wide statements between tokens.
    """
    return _layout(truth_table, width).source


def _layout(truth_table: str, width: int | None) -> TemplateLayout:
    """Return the shortest of the words, the counted select and the walk."""
    n = _validate_truth_table(truth_table)
    if (answer := constant_output(truth_table)) is not None:
        # [ablations.constant_table_audit_20261101]: all setters overwrite .1.
        best = _polite([*[(".1 <- ", _INPUT)] * n, f"READ OUT #{answer}", "GIVE UP"])
    else:
        kept = essential_inputs(truth_table, n)
        table = read_at(truth_table, kept, n)
        forms = [_words(table, n, kept)]
        if (counted := _counted(table, n, kept)) is not None:
            forms.append(counted)
        if (found := machine(table)) is not None:
            forms.append(_walked(found, n, kept))
        best = min(forms, key=lambda form: len(form.source))
    return best if width is None else _wrap_layout(best, width)


def _words(table: str, n: int, kept: Sequence[int]) -> TemplateLayout:
    """Select the answer's bit from every 32 rows, then one of 32 answers, and so on.

    ``table`` is over the inputs in ``kept``; an ignored one is set aside.  Each
    five of the others, from the last back, set one bit of the mask ``:number``.
    """
    groups = [kept[max(0, end - 5) : end] for end in range(len(kept), 0, -5)]
    places = {
        slot: (number, at)
        for number, group in enumerate(groups, 1)
        for at, slot in enumerate(group)
    }
    statements: list[_Statement] = []
    mask: tuple[TemplateToken, ...] = ("#1",)
    number = len(groups)
    for slot in range(n):
        if slot not in places:
            if len(mask) > 1:
                statements.append((f":{number}<-", *mask))
                mask = (f":{number}",)
            statements.append((".1<-", _INPUT))
            continue
        number, at = places[slot]
        # The mask's bit goes up to an odd place, and one place down on a 1; the
        # fifth input would need bit 31, so it goes down on a 0.
        change: tuple[TemplateToken, ...] = (f"?#{(1 << (1 << at)) - 1}$", _INPUT)
        if at == 4:
            change = ("V#65534$'#1$", _INPUT, "'")
        mask = ("'\"", *mask, '$#0"~"', *change, "\"'")
        if slot == groups[number - 1][-1]:
            statements.append((f":{number}<-", *mask))
            mask = ("#1",)
    span = 1 << len(groups[0])
    nodes = []
    for at in range(0, len(table), span):
        bits = _by_place(table[at : at + span])
        halves = [bits] if span < 32 else [bits[::2], bits[1::2]]
        literals = [(f"#{int(''.join(half), 2)}", 0) for half in halves]
        nodes.append(_selected(literals, 1))
    for number, group in enumerate(groups[1:], 2):
        span = 1 << len(group)
        nodes = [
            _selected(_by_place(nodes[at : at + span]), number)
            for at in range(0, len(nodes), span)
        ]
    return _polite([*statements, f"READ OUT {nodes[0][0]}", "GIVE UP"])


def _by_place[T](rows: Sequence[T]) -> list[T]:
    """Return ``rows`` from the mask's highest place down."""
    if len(rows) < 32:
        return [*rows]
    return [rows[at ^ 1] for at in range(32)]


def _selected(nodes: list[tuple[str, int]], number: int) -> tuple[str, int]:
    """Mingle ``nodes``, the highest place first, and select one by ``:number``.

    A node is an expression and how deep its quotes nest, which alternate.
    """

    def group(node: tuple[str, int]) -> str:
        text, depth = node
        quote = "'\""[depth % 2] if depth else ""
        return f"{quote}{text}{quote}"

    while half := len(nodes) // 2:
        nodes = [
            (f"{group(odd)}${group(even)}", odd[1] + 1)
            for odd, even in zip(nodes[:half], nodes[half:], strict=True)
        ]
    return f"{group(nodes[0])}~:{number}", nodes[0][1] + 1


def _walked(found: Machine, n: int, kept: Sequence[int]) -> TemplateLayout:
    """Return a statement an input that looks the next state up in an array.

    A state's code is odd exactly where it answers 1, and ``,1`` is indexed
    by the code mingled with the bit.  An ignored input is set aside in ``.2``.
    """
    codes = [2 * state + 2 - bool(bit) for state, bit in enumerate(found.answers)]
    entries = [
        (int(f"{codes[state]:b}", 4) << 1 | bit, codes[to])
        for bit, moves in enumerate(stays(found))
        for state, to in enumerate(moves)
    ]
    statements: list[_Statement] = [
        f",1<-#{max(entries)[0]}",
        *(f",1SUB#{index}<-#{code}" for index, code in entries),
        f".1<-#{codes[found.start]}",
    ]
    step = ('.1<-,1SUB".1$', _INPUT, '"')
    statements += [step if i in kept else (".2<-", _INPUT) for i in range(n)]
    return _polite([*statements, 'READ OUT ".1~#1"', "GIVE UP"])


def _mingled(
    leaves: Sequence[TemplateToken],
) -> tuple[list[TemplateToken], list[int], list[TemplateToken]]:
    """Mingle ``leaves`` in a balanced tree.

    Returns the tokens, each leaf's bit in the value, and the tokens quoted
    as an operand.
    """
    # A node: its tokens, each leaf's bit in its value, and its height.
    nodes: list[tuple[list[TemplateToken], list[int], int]] = [
        ([leaf], [0], 0) for leaf in leaves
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


def _counted(table: str, n: int, kept: Sequence[int]) -> TemplateLayout | None:
    """Pack the set inputs with a select and read the answer off their count.

    ``table`` is over the inputs in ``kept``; None unless it is symmetric.  The
    inputs and a ``#1`` mingle into one 16-bit word, in a tree so no operand
    passes 16 bits; a select by a mask drops the ignored ones.  ``w~w`` packs
    the ones low, and the unary XOR of that, each bit against its neighbour,
    keeps the last of them and bit 15, so selecting a constant by it reads the
    bit at the count.  Bit 15 must stay clear: at most 14 inputs count.
    """
    answers = symmetric_outputs(table, len(kept))
    if answers is None or n > 15 or len(kept) > 14:
        return None
    inputs: list[TemplateToken] = [_INPUT] * n
    word, bits, grouped = _mingled([*inputs, "#1"])
    if len(kept) < n:
        mask = sum(1 << bits[slot] for slot in (*kept, n))
        word = [*grouped, f"~#{mask}"]
    return _polite(
        [
            (".1 <- ", *word),
            f'READ OUT "#{int(answers[::-1], 2)}~\'?".1~.1"\'"',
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
    return _layout(request.table, request.width)


def intercal_balance_request(request: BalanceRequest) -> TemplateLayout:
    """Pack rows and preserve the ordered input slots."""
    return balance_intercal(request.template_source())
