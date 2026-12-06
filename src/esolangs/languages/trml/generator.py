"""Consume source-bound bits with row rules, a prefix tree or a parity state.

Root rewrites select a child, discard an ignored input, or unwrap the leaf.
A parity state flips on a selected one. Only the root matches a rule.

Size:
    From n = 2 through 5, at most (n + 3)k + 4n + 8 characters for the
    k <= T/2 minority rows, fewer when an ignored input folds rows into one
    metavariable, raced against the tree. Otherwise at most
    146 + 2T + 2n characters for T rows and n inputs.
    Parity uses 121 + 2n characters, rows (n + 3)T/2 + 4n + 8 at most.
    n=4 parity: 80 chars. The n=22 to 24 counters emit 8,324,262,
    16,523,776 and 33,084,742 characters. The exact n=25 maximum is
    66,039,989 characters, attained by the shared route. The n=26
    through n=29 counters emit trees of 131,841,498, 261,483,624,
    525,107,598 and 1,047,997,500 characters.
    Where shorter, a shared route (:mod:`.shared`) names each distinct
    subtable: mod3_narrow n=16 1,280 chars against 109,404.
"""

from collections.abc import Iterator

from esolangs.generation.algebraic import parity_bias
from esolangs.generation.helpers import _validate_truth_table, constant_span_test
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.template import (
    InputSlot,
    TemplateLayout,
    TemplateToken,
    layout_fragments,
)
from esolangs.languages.trml.descriptor import PAIR
from esolangs.languages.trml.shared import shared_trml

_INPUT_TERMS = "0;1;N;C(b)(r);D(b)(r);"
_TREE_HEADER = _INPUT_TERMS + (
    "P(a)(b);Z(r)(t);"
    "ZC0(r)P(a)(b):Z(r)(a);ZC1(r)P(a)(b):Z(r)(b);ZD(b)(r)(t):Z(r)(t);ZC(b)(r)0:Z(r)0;ZC(b)(r)1:Z(r)1;ZN(a):(a);$"
)

_PARITY_HEADER = _INPUT_TERMS + (
    "E(r);O(r);"
    "EC0(r):E(r);EC1(r):O(r);OC0(r):O(r);OC1(r):E(r);"
    "ED(b)(r):E(r);OD(b)(r):O(r);EN:0;ON:1;$"
)


def _fragments(table: str) -> Iterator[TemplateToken]:
    arity = len(table).bit_length() - 1
    used = essential_inputs(table, arity)
    if len(used) != arity:
        table = read_at(table, used, arity)
    bias = parity_bias(table) if used else None
    selected = set(used)
    yield _TREE_HEADER + "Z" if bias is None else _PARITY_HEADER + "EO"[bias]
    for slot in range(arity):
        yield "C" if slot in selected else "D"
        yield InputSlot(1, PAIR)
    yield "N"
    if bias is not None:
        return

    is_constant = constant_span_test(table)

    def write(start: int, stop: int) -> Iterator[str]:
        if is_constant(start, stop):
            yield table[start]
            return
        mid = (start + stop) // 2
        yield "P"
        yield from write(start, mid)
        yield from write(mid, stop)

    yield from write(0, len(table))


#: Through this many inputs, rules for the minority answer's rows race the
#: tree: they win every table through n = 4 and lose five-input parity.
_ROW_RULES_TO = 5


def _row_rules(table: str, arity: int) -> Iterator[TemplateToken]:
    """``row:answer`` rules for the minority answer, then a default.

    Rules list the essential bits; an ignored slot is a metavariable, so the
    rule count follows the projected table.  Every rule spans all n slots,
    so the one-digit answer matches none; the leftmost tie falls to
    declaration order, which puts the default last.
    """
    used = essential_inputs(table, arity)
    projected = read_at(table, used, arity)
    minority = "1" if 2 * projected.count("1") <= len(projected) else "0"
    default = "10"[minority == "1"]
    variables = [f"({chr(ord('a') + slot)})" for slot in range(arity)]

    def pattern(row: int) -> str:
        bits = dict(zip(used, f"{row:0{len(used)}b}", strict=True))
        return "".join(bits.get(slot, variables[slot]) for slot in range(arity))

    rules = "".join(
        f"{pattern(row)}:{minority};"
        for row, bit in enumerate(projected)
        if bit == minority
    )
    yield f"0;1;{rules}{''.join(variables)}:{default};$"
    for _ in range(arity):
        yield InputSlot(1, PAIR)


def trml(truth_table: str) -> TemplateLayout:
    """Render an ordered slot per input and the selected root rules.

    The shared route (:mod:`.shared`) races the others; ties keep them.
    """
    arity = _validate_truth_table(truth_table)
    layouts = [layout_fragments(_fragments(truth_table), char="@")]
    if 2 <= arity <= _ROW_RULES_TO and len(set(truth_table)) == 2:
        layouts.append(layout_fragments(_row_rules(truth_table, arity), char="@"))
    shared = shared_trml(truth_table)
    if shared is not None:
        layouts.append(shared)
    return min(layouts, key=lambda layout: len(layout.source))


def trml_request(request: GenerationRequest) -> TemplateLayout:
    """Render the requested Boolean table."""
    return trml(request.table)
