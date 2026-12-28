"""/// Boolean program generator: rewrite rules turn the inputs into an answer.

A ``/pattern/replacement/`` rule rewrites the rest of the program until the
pattern is gone, so the program is a list of rules followed by its data, the
inputs as ``a`` (0) and ``b`` (1).  Few ones take a rule each, which turns
that row's letters into a 1 (:func:`_row_rules`).

Otherwise the rules make a row number: the data are the inputs, a cursor
``>``, and the table as ``a`` (0) and ``B`` (1).  For ``0110`` on inputs 1,
0 they take the data from ``ba>aBBa`` through

    a*a>aBBa     /b/a*/      a 1 becomes a and a star
    aa**>aBBa    /*a/a**/    a star doubles as it passes an a: row 2
    aa>Ba        sweeps      each star deletes the entry at the cursor
    1            decode      the entry at the cursor is its digit, and the
                             a's go with the other entries

A subtable spelled in two parents gets a one-character symbol and a
``/s/halves/`` rule ahead of the rest (:func:`_shared`); those rules grow
the literal table before the unary rules run.  From fourteen inputs or so a name
for every six entries is shorter (:func:`_sixes`).  Constants parse
the input letters as a rule pattern that cannot match their literal answer.

Where few weighted sums of the inputs decide the table, the number of ones
if it is symmetric, each set input leaves its weight in stars, and the same
sweeps index the answers by the sum (:func:`_counted`; the first half's count
above the second's, twelve inputs: 324 -> 117 chars, 2026-12-26; 88 since).
A negative weight's stars are a clear input's.  A count's entries are ``A``
and ``B``: its own rules delete the input letters.

Size:
    (n + 5)k + n + 9 chars for k ones, where they are few.
    Otherwise O(T) chars: run sweeps expand from one fixed macro
    ([ablations.sweep_macro_runs_20261102]), nested rules spell the run
    ([ablations.nested_runs]) and shared subtables shrink the table
    ([ablations.shared_subtables]), entries take one character each
    ([ablations.one_character_entries_20261227]); n=10 random
    1847: 481 chars, n=12 random 1847: 1,251 chars, n=14 random 1847:
    3,313 chars.  Ten-input parity takes 101.
    Constants: n + 4 chars and three commands.

Decisions:
    ``balance=True`` prefixes a rule deleting every later newline, and
    folds the whole program square ([ablations.balance_newline_rule]).
    A trailing run of the table cannot be trimmed: the cursor ``>`` is left
    undecoded (116 of 126 wrong).
"""

from itertools import chain, pairwise

from esolangs.generation.helpers import _validate_truth_table, subtree_ids
from esolangs.generation.lookup import constant_output
from esolangs.generation.projection import (
    WeightedLookup,
    input_weights,
    readings,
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
#: One-character entries: a lookup's are ``a`` (0), the input letter, so the
#: decode's ``/a//`` deletes the inputs the unary leaves too, and ``B`` (1); a
#: count's are ``A`` and ``B``, as its own rules delete the letters.  The
#: subtables are planned for one-character and for two-character entries, and
#: the shorter kept (:func:`_shared`).
_SHORT_ENTRIES = True


def _entries(*, counted: bool = False) -> tuple[str, str]:
    """Return the entries for 0 and 1."""
    if not _SHORT_ENTRIES:
        return "qA", "qB"
    return ("A" if counted else "a"), "B"


def _sweep(entries: tuple[str, str]) -> str:
    r"""Return one sweep: a star deletes a 0 entry at the cursor, then one a 1.

    The pattern's ``\>`` keeps this sweep from rewriting later ones:
    unescaped, they become ``/>/>/`` and every non-constant row through n=2
    hangs (60 of 72).
    """
    zero, one = entries
    return f"/*\\>{zero}/>//*\\>{one}/>/"


def _decode(entries: tuple[str, str]) -> str:
    """Return the decode: the entry at the cursor becomes its digit, the rest go."""
    zero, one = entries
    return f"/>{zero}/0//>{one}/1//{zero}///{one}//"


def _unary(entries: tuple[str, str]) -> str:
    """Return the unary rules, less their ``/a//`` where the decode has it."""
    return _UNARY.removesuffix("/a//") if "a" in entries else _UNARY


#: Deletes an ignored input's ``X``-marked bit before the unary sweep reads it.
_IGNORE = "/Xa///Xb//"


_INPUT = InputSlot(1, PAIR)

#: Delete the input letters a default row leaves before its answer digit.
_DROP_INPUTS = "/a///b//"


def _row_rules(truth_table: str, n: int) -> TemplateLayout:
    """One ``/row 0/1/`` rule a row that answers 1.

    Rules after the first see only distinct n-letter patterns and digits, so
    a rule can rewrite nothing but the input, which it turns into a digit.
    """
    letters = str.maketrans("01", "ab")
    rules = "".join(
        f"/{f'{row:0{n}b}'.translate(letters)}0/1/"
        for row, bit in enumerate(truth_table)
        if bit == "1"
    )
    return layout_fragments((rules + _DROP_INPUTS, *(_INPUT,) * n, "0"))


def _sweeps(bits: str) -> int:
    """Sweeps that delete the first ``len(bits) - 1`` entries.

    Each rule repeats, so a sweep consumes one ``0*1*`` block; only a
    ``10`` transition in the required prefix needs another sweep.
    """
    return 1 + bits.count("10", 0, len(bits) - 1) if len(bits) > 1 else 0


def _sweep_rules(bits: str, sweep: str) -> tuple[str, str]:
    """Return the rules to lead with and the sweeps, repeated or by a macro."""
    count = _sweeps(bits)
    repeated = "", sweep * count
    return min(repeated, _macro(count, sweep), key=lambda pair: len(pair[0] + pair[1]))


def _macro(count: int, sweep: str) -> tuple[str, str]:
    rules, run = _run(count)
    # Quoting preserves the backslash that shields later sweep patterns.
    quoted = sweep.replace("\\", "\\\\").replace("/", "\\/")
    return rules, f"/S/{quoted}/" + run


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
    lookups = [
        input_weights(truth_table, n, essential=kept)
        for kept in readings(truth_table, n)
    ]
    layouts = [_row_rules(truth_table, n), *map(_rows, lookups)]
    best = min(filter(None, layouts), key=lambda layout: len(layout.source))
    # A table of entries longer than the best program is not written out.
    width = len(_entries(counted=True)[0])
    counts = [
        _counted(weighed)
        for lookup in lookups
        for weighed in signed_lookups(lookup)
        if width * len(weighed.table) < len(best.source)
    ]
    return min([best, *counts], key=lambda layout: len(layout.source))


def _stars(mark: str, weight: int) -> str:
    """Rules leaving a marked input's weight, on a 0 for a negative one."""
    gone, kept = "ab" if weight > 0 else "ba"
    return f"/{mark}{kept}/{'*' * abs(weight)}//{mark}{gone}//"


def _counted(weighed: WeightedLookup) -> TemplateLayout:
    """Turn each set input into its weight in stars and sweep to that entry.

    An ignored input is ``X``-marked and deleted before the count, and one of
    any weight but the commonest is marked and rewritten before it too.
    """
    weights, outputs = weighed
    entries = _entries(counted=True)
    table = "".join(entries[int(bit)] for bit in outputs)
    ignore = _IGNORE if 0 in weights else ""
    plain, *marked = sorted({*weights} - {0}, key=weights.count, reverse=True)
    marks = {0: "X", plain: "", **dict(zip(marked, _SYMBOLS, strict=False))}
    marked_rules = "".join(_stars(marks[weight], weight) for weight in marked)
    count = _stars("", plain)
    lead, sweeps = _sweep_rules(outputs, _sweep(entries))
    rules = lead + ignore + marked_rules + count + sweeps + _decode(entries)
    slots: list[TemplateToken] = []
    for weight in weights:
        slots += [marks[weight], _INPUT] if marks[weight] else [_INPUT]
    return layout_fragments((rules, *slots, ">" + table))


#: Symbols for shared subtables: characters no other rule, slot or entry uses.
#: Ideographs follow: every one is a single character, with no space or newline.
_SYMBOLS = "cdefghijklmnoprstuvwxyzEFGHIJKLMNOPRTUVWYZ23456789"
_IDEOGRAPHS = range(0x4E00, 0xA000)


def _shared(bits: str) -> tuple[str, str]:
    """Expansion rules and the table they grow from, in the current entries.

    One-character entries race two plans: subtables chosen for those entries,
    and those chosen as if each entry took two characters, with two-character
    ``qa`` written ``a`` after; ties keep the first.
    """
    if not _SHORT_ENTRIES:
        return _shared_plan(bits, ("qA", "qB"))
    plans = [_shared_plan(bits, ("a", "B")), _shared_plan(bits, ("qa", "qB"))]
    plans[1] = (plans[1][0].replace("q", ""), plans[1][1].replace("q", ""))
    return min(plans, key=lambda pair: len(pair[0]) + len(pair[1]))


def _shared_plan(bits: str, leaves: tuple[str, str]) -> tuple[str, str]:
    """Expansion rules and the table they grow from, with entries ``leaves``.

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
    text = {(last, leaf): leaves[leaf] for leaf in ids[last]}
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
    literal = "", "".join(leaves[int(bit)] for bit in bits)
    return min(
        shared, literal, _sixes(bits), key=lambda pair: len(pair[0]) + len(pair[1])
    )


def _sixes(bits: str) -> tuple[str, str]:
    """Return the table as a name for every six entries, and the names' rules.

    A name grows into two of three entries, one of those into one of two and an
    entry, and that into its entries: 76 rules at most.  Entries past the last
    are never reached, so the table is filled up to a multiple of six.
    """
    runs = [bits[at : at + 6].ljust(6, "0") for at in range(0, len(bits), 6)]
    threes = [run[at : at + 3] for run in dict.fromkeys(runs) for at in (0, 3)]
    twos = [run[:2] for run in dict.fromkeys(threes)]
    # Latin-1 letters follow, so every name fits in eight bits.
    symbols = chain(_SYMBOLS, map(chr, range(0xC0, 0x100)))
    names = dict(zip("01", _entries(), strict=True))
    names |= zip(dict.fromkeys(runs + threes + twos), symbols, strict=False)
    rules = ""
    for run, name in names.items():
        if len(run) > 1:
            half = (len(run) + 1) // 2
            rules += f"/{name}/{names[run[:half]]}{names[run[half:]]}/"
    return rules, "".join(map(names.__getitem__, runs))


def _rows(lookup: WeightedLookup) -> TemplateLayout:
    weights, bits = lookup
    entries = _entries()
    expand, table = _shared(bits)
    prefix = _IGNORE if 0 in weights else ""
    rules, sweeps = _sweep_rules(bits, _sweep(entries))
    head = rules + expand + prefix + _unary(entries)
    parts: list[TemplateToken] = [head + sweeps + _decode(entries)]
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
