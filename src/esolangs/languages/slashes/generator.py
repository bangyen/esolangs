"""/// Boolean program generator: rewrite rules turn the inputs into a row number.

A ``/pattern/replacement/`` rule rewrites the rest of the program until the
pattern is gone, so the program is a list of rules followed by its data:
the inputs as ``a`` (0) and ``b`` (1), a cursor ``>``, and the table as
``qA`` (0) and ``qB`` (1).  For ``0110`` on inputs 1, 0 the rules take the
data from ``ba>qAqBqBqA`` through

    a*a>qAqBqBqA     /b/a*/      a 1 becomes a and a star
    aa**>qAqBqBqA    /*a/a**/    a star doubles as it passes an a
    **>qAqBqBqA      /a//        the a's go: row 2 is two stars
    >qBqA            sweeps      each star deletes the entry at the cursor
    1                decode      the entry at the cursor is its digit

A subtable spelled in two parents gets a one-character symbol and a
``/s/halves/`` rule ahead of the rest (:func:`_shared`); those rules grow
the literal table before the unary rules run.  Constants parse
the input letters as a rule pattern that cannot match their literal answer.
A symmetric table races a count instead: ``/b/*//a//`` leaves one star per
set input, and the same sweeps index its n+1 outputs by set count
(:func:`_counted`); it ships for every symmetric table from n=5, and counts
only the essential inputs of one symmetric on those alone.  Inputs the table
cannot tell apart otherwise share a weight, the stars a set one leaves, over
the outputs by a count a class.  A negative weight's stars are a clear one's.

A state machine races too (:func:`_walk`): the inputs stay data, and a
macro of its moves runs once an input: two adjacent ones at n=12, 236 -> 106
chars.  Two numbers' bits go in step, the first one's by name: a < b on six
bits each, 537 -> 170 chars.

Size:
    Through n = 4, (n + 5)k + n + 9 chars for the k <= T/2 minority rows.
    Beyond, O(T) chars: run sweeps expand from one fixed macro
    ([ablations.sweep_macro_runs_20261102]), nested rules spell the run
    ([ablations.nested_runs]) and shared subtables shrink the table
    ([ablations.shared_subtables]); n=10 random
    1847: 509 chars, n=12 random 1847: 1,281 chars, n=14 random 1847:
    3,773 chars.  Counted: n=10
    parity, 111 chars.
    Constants: n + 4 chars and three commands.
    First half's count above the second's, twelve inputs: 324 -> 117 chars.

Decisions:
    ``balance=True`` prefixes a rule deleting every later newline, and
    folds the whole program square ([ablations.balance_newline_rule]).
    A trailing run of the table cannot be trimmed: the cursor ``>`` is left
    undecoded (116 of 126 wrong).
"""

from itertools import chain, islice, pairwise

from esolangs.generation.helpers import _validate_truth_table, subtree_ids
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import machine
from esolangs.generation.projection import (
    WeightedLookup,
    counted_lookup,
    input_weights,
    named_orders,
    read_at,
    signed_lookups,
)
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import (
    InputSlot,
    TemplateLayout,
    TemplateToken,
    layout_fragments,
)
from esolangs.generation.token_balance import balanced_token_width
from esolangs.generation.wrap import balance_score, wrap_character_slots
from esolangs.languages.slashes.descriptor import PAIR

#: Binary to unary, most significant bit first: the row as that many ``*``.
_UNARY = "/b/a*//*a/a**//a//"
#: One sweep: a star deletes a ``qA`` at the cursor, then one deletes a
#: ``qB``.  The pattern's ``\>`` keeps this sweep from rewriting later ones:
#: unescaped, they become ``/>/>/`` and every non-constant row through n=2
#: hangs (60 of 72).
_SWEEP = "/*\\>qA/>//*\\>qB/>/"
#: Quoting preserves the backslash that shields later sweep patterns.
_SWEEP_DEF = "/S/" + _SWEEP.replace("\\", "\\\\").replace("/", "\\/") + "/"
#: Mark the entry at the cursor, delete the others, print the mark's digit.
_DECODE = "/>qA/C//>qB/D//qA///qB///C/0//D/1/"
#: Deletes an ignored input's ``X``-marked bit before the unary sweep reads it.
_IGNORE = "/Xa///Xb//"


_INPUT = InputSlot(1, PAIR)

#: Row rules beat the sweeps on every table through four inputs, none
#: losing of 65,534; at five they lose on 17 of 64 random tables.
_ROW_RULES_TO = 4
#: Delete the input letters a default row leaves before its answer digit.
_DROP_INPUTS = "/a///b//"


def _row_rules(truth_table: str, n: int) -> list[TemplateToken]:
    """One ``/row c/m/`` rule per minority-answer row, ``c`` the other answer.

    Rules after the first see only distinct n-letter patterns and digits, so
    a rule can rewrite nothing but the input, which it turns into a digit.
    """
    minority = "1" if 2 * truth_table.count("1") <= len(truth_table) else "0"
    default = "10"[minority == "1"]
    letters = str.maketrans("01", "ab")
    rules = "".join(
        f"/{f'{row:0{n}b}'.translate(letters)}{default}/{minority}/"
        for row, bit in enumerate(truth_table)
        if bit == minority
    )
    return [rules + _DROP_INPUTS, *(_INPUT,) * n, default]


def _sweeps(bits: str) -> int:
    """Sweeps that delete the first ``len(bits) - 1`` entries.

    Each rule repeats, so a sweep consumes one ``0*1*`` block; only a
    ``10`` transition in the required prefix needs another sweep.
    """
    return 1 + bits.count("10", 0, len(bits) - 1) if len(bits) > 1 else 0


def _sweep_rules(bits: str) -> str:
    """Spell repeated sweeps directly until their fixed macro is shorter."""
    count = _sweeps(bits)
    if len(_SWEEP_DEF) + count < len(_SWEEP) * count:
        return _SWEEP_DEF + "S" * count
    return _SWEEP * count


#: Symbols for a run's rules: characters no other rule, slot or entry uses.
_RUNS = "!&+-:=?@^|~"


def _run(count: int) -> tuple[str, str]:
    """Return the rules and the spelling of ``count`` sweeps, fewest characters.

    Each rule spells ``radix`` of the symbol below it, larger symbols first,
    so the spelling is ``count``'s digits and the rules leave exactly ``count``.
    """

    def spell(radix: int, depth: int) -> tuple[str, str]:
        symbols = "S" + _RUNS[:depth]
        rules = [f"/{high}/{low * radix}/" for low, high in pairwise(symbols)]
        top, rest = divmod(count, radix**depth)
        digits = [symbols[depth] * top]
        for place in range(depth - 1, -1, -1):
            digit, rest = divmod(rest, radix**place)
            digits.append(symbols[place] * digit)
        return "".join(reversed(rules)), "".join(digits)

    # A rule costs ``radix + 4``: past ten it loses to two smaller ones.
    plans = [
        (radix, depth)
        for radix in range(2, 11)
        for depth in range(1, len(_RUNS) + 1)
        if radix**depth <= count
    ]
    spelled = [("", "S" * count), *(spell(*plan) for plan in plans)]
    return min(spelled, key=lambda pair: len(pair[0]) + len(pair[1]))


#: State names past the two that are their answer: letters and ideographs no
#: other rule or slot spells.
_STATES = "ABCDEFGHIJKLNOPQRSTUVWXYZcdefghijklmnopqrstuvwxyz23456789"


def _walk(
    truth_table: str, n: int, *, back: bool = False, halves: bool = False
) -> TemplateLayout | None:
    """A state beside the inputs, one rule a move in a macro used once an input.

    The rules of a state take it and the input beside it to the next state.
    Where that state's rules are still to come, or are these ones, ``__``
    keeps them off until the macro's last rule drops it.  ``!`` in a pattern
    keeps a rule off later copies of itself.  ``back`` reads the last input
    first, the state behind the inputs.  Contains 01011 at n=12: 294 -> 172
    chars.  ``halves`` names the first half's inputs by a rule each and writes
    the names between the second half's.
    """
    order = list(range(n))[::-1] if back else list(range(n))
    if halves:
        _, order, *_ = named_orders(order)
    found = machine(read_at(truth_table, order, n), len(_STATES))
    if found is None:
        return None
    states = range(len(found.answers))
    names: dict[int, str] = {}
    for digit in "01":
        state = next((s for s in states if found.answers[s] == (digit == "1")), None)
        if state is not None:
            names[state] = digit
    spare = iter(_STATES)
    for state in states:
        names[state] = names.get(state) or next(spare)
    body = ""
    marked = False
    # Most moves lead onward, so the later states' rules go first.
    for state in reversed(states):
        for letter, half in zip("ab", found.moves, strict=True):
            if (to := half[state]) is None:
                continue
            mark = "_!_" if to <= state else ""
            marked = marked or bool(mark)
            if back:
                body += f"|{letter}!{names[state]}|{mark}{names[to]}|"
            else:
                body += f"|{names[state]}!{letter}|{names[to]}{mark}|"
    if marked:
        body += "|_!_||"
    # ``|`` and ``!`` become the delimiter and the escape once the copies exist.
    plain = body.replace("!", "\\\\")
    escapes = "/!/\\\\/"
    if len(escapes) + len(body) < len(plain):
        rules = f"/M/{body}//|/\\///!/\\\\/" + "M" * n
    else:
        rules = f"/M/{plain}//|/\\//" + "M" * n
    rules += "".join(
        f"/{names[s]}/{int(answer)}/"
        for s, answer in enumerate(found.answers)
        if answer is not None and names[s] not in "01"
    )
    slots: tuple[TemplateToken, ...] = (_INPUT,) * n
    start = names[found.start]
    if halves:
        held = "".join(islice(spare, n // 2))
        if len(held) < n // 2:
            return None
        named = [part for name in held for part in (f"/{name}/", _INPUT, "/")]
        slots = tuple(part for name in held for part in (name, _INPUT))
        return layout_fragments((*named, rules + start, *slots))
    return layout_fragments((rules, *slots, start) if back else (rules + start, *slots))


def slashes(truth_table: str) -> str:
    """Return the rules, then the input slots, the cursor and the table.

    Each sweep deletes at least one entry while stars remain, so the sweeps
    that clear the first 2^m - 1 entries (at most 2^m - 1) reach any row of
    the 2^m entries for the m inputs the table depends on.
    The unary rules use letters the table and decoder never contain.
    """
    return _layout(truth_table).source


def _layout(truth_table: str) -> TemplateLayout:
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        # The a/b pattern is parsed but cannot match the literal digit.
        return layout_fragments(("/", *(_INPUT,) * n, "//" + bit))
    projected = input_weights(truth_table, n)
    # A lone essential input is its own count.
    lone = len(projected.table) == 2
    classed = projected if lone else counted_lookup(projected)
    counted = _counted(classed) if classed else None
    if n <= _ROW_RULES_TO:
        tree = layout_fragments(_row_rules(truth_table, n))
    else:
        tree = _rows(truth_table, n)
    layouts = [tree] if counted is None else [tree, counted]
    layouts += map(_counted, signed_lookups(projected))
    walks = (_walk(truth_table, n, back=back) for back in (False, True))
    layouts += filter(None, walks)
    if n % 2 == 0:
        layouts += filter(None, [_walk(truth_table, n, halves=True)])
    return min(layouts, key=lambda layout: len(layout.source))


def _stars(mark: str, weight: int) -> str:
    """Rules leaving a marked input's weight, on a 0 for a negative one."""
    gone, kept = "ab" if weight > 0 else "ba"
    return f"/{mark}{kept}/{'*' * abs(weight)}//{mark}{gone}//"


def _counted(classed: WeightedLookup) -> TemplateLayout:
    """Turn each set input into its weight in stars and sweep to that entry.

    An ignored input is ``X``-marked and deleted before the count, and one of
    any weight but the commonest is marked and rewritten before it too.
    """
    weights, outputs = classed
    table = "".join("qA" if bit == "0" else "qB" for bit in outputs)
    ignore = _IGNORE if 0 in weights else ""
    plain, *marked = sorted({*weights} - {0}, key=weights.count, reverse=True)
    marks = {0: "X", plain: "", **dict(zip(marked, _SYMBOLS, strict=False))}
    classes = "".join(_stars(marks[weight], weight) for weight in marked)
    count = _stars("", plain)
    rules = ignore + classes + count + _sweep_rules(outputs) + _DECODE
    slots: list[TemplateToken] = []
    for weight in weights:
        slots += [marks[weight], _INPUT] if marks[weight] else [_INPUT]
    return layout_fragments((rules, *slots, ">" + table))


#: Symbols for shared subtables: characters no other rule, slot or entry uses.
#: Ideographs follow: every one is a single character, with no space or newline.
_SYMBOLS = "cdefghijklmnoprstuvwxyzEFGHIJKLMNOPRTUVWYZ23456789"
_IDEOGRAPHS = range(0x4E00, 0xA000)


def _shared(bits: str) -> tuple[str, str]:
    """Expansion rules and the table they grow from.

    A subtable spelled in two parents' halves gets a symbol and a
    ``/s/halves/`` rule once its spelling outweighs the rule; parents come
    first, so each rule rewrites its symbol where an earlier one put it.
    Out of symbols, the rest is spelled through the rules already made, or
    the literal if that is shorter.
    """
    ids = subtree_ids(bits)
    last = len(ids) - 1
    halves: dict[tuple[int, int], tuple[tuple[int, int], tuple[int, int]]] = {}
    uses: dict[tuple[int, int], int] = {}
    for d in range(last):
        below = ids[d + 1]
        for k, node in enumerate(ids[d]):
            if (d, node) not in halves:
                pair = (d + 1, below[2 * k]), (d + 1, below[2 * k + 1])
                halves[(d, node)] = pair
                for half in pair:
                    uses[half] = uses.get(half, 0) + 1
    text = {(last, leaf): ("qA", "qB")[leaf] for leaf in ids[last]}
    rules: list[str] = []
    symbols = chain(_SYMBOLS, map(chr, _IDEOGRAPHS))
    for key in sorted(halves, reverse=True):  # deepest level first
        zero, one = halves[key]
        spelled = text[zero] + text[one]
        refs = uses.get(key, 0)
        if (
            refs > 1
            and len(spelled) * (refs - 1) > refs + 4
            and (symbol := next(symbols, None)) is not None
        ):
            rules.append(f"/{symbol}/{spelled}/")
            spelled = symbol
        text[key] = spelled
    shared = "".join(reversed(rules)), text[(0, ids[0][0])]
    literal = "", "".join(("qA", "qB")[int(bit)] for bit in bits)
    return min(shared, literal, key=lambda pair: len(pair[0]) + len(pair[1]))


def _rows(truth_table: str, n: int) -> TemplateLayout:
    weights, bits = input_weights(truth_table, n)
    expand, table = _shared(bits)
    prefix = _IGNORE if 0 in weights else ""
    sweeps = _sweep_rules(bits)
    if sweeps.startswith(_SWEEP_DEF):
        rules, run = _run(_sweeps(bits))
        expand, sweeps = rules + expand, _SWEEP_DEF + run
    parts: list[TemplateToken] = [expand + prefix + _UNARY + sweeps + _DECODE]
    for weight in weights:
        if not weight:
            parts.append("X")
        parts.append(_INPUT)
    parts.append(">" + table)
    return layout_fragments(parts)


#: Deletes every later newline, so the rest wraps anywhere.
_NEWLINES = "/\n//"


def slashes_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)


def slashes_balance_request(request: BalanceRequest) -> TemplateLayout:
    """Compare the original with a character fold guarded by a newline rule."""
    layout = request.template_source()
    prefixed = TemplateLayout(
        _NEWLINES + layout.source,
        tuple(
            (start + len(_NEWLINES), end + len(_NEWLINES))
            for start, end in layout.spans
        ),
        layout.setters,
    )
    folded = wrap_character_slots(prefixed, balanced_token_width(list(prefixed.source)))
    return min(layout, folded, key=lambda candidate: balance_score(candidate.source))
