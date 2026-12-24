"""Thue Boolean program generator: nineteen rules that halve one table.

The table is the starting state, one character an entry; reading a bit
replaces each adjacent *pair* with one of the two, so the state halves per
input and the last character is the answer.  Entries are bit-reversed: pairs
differ in the *least* significant index bit, inputs arrive most significant
first, and no rewrite can select a half.

Thue draws which rewrite to make; these rules leave nothing to draw (every
state reached has one rule at one position), so the answer is reproducible
unpinned, as the classics tests assert to ``n = 3`` under several draws.

A constant half is stored once (:func:`_fold`, shorter from nine inputs) on
table layouts. From seven inputs those layouts store each entry pair as one symbol
(``cdef``) that ``R`` expands on its first sweep left: four rules for half the
table ([ablations.pair_packing]).  Symbols pair again, one rule a distinct
pair, while the program shrinks ([ablations.deep_packing]).

A table few states answer is walked instead, two rules a state
(:mod:`esolangs.languages.thue.walk`, [ablations.state_machine]).

Size:
    Through n = 3, ``(n + 7)T + 18n - 4`` characters: one rule a row.
    Then ``T + 187`` characters below seven inputs, ``T/2 + 223`` from seven,
    ``T/4 + 367`` from ten and ``T/8 + 2671`` from fifteen; n=4
    random 1847: 170 chars, n=10 random 1847: 623 chars, n=10 and: 76 chars.
    Constants use n+35 chars, 2n+1 rewrites and 8(n+2)+bl(2n) written bits.
    Narrow queues expand before reading.
    Inputs the table cannot tell apart strip a weight a class, a
    negative one on a 0, from the outputs
    by a count a class ([ablations.class_weights]): n=8 parity: 74 chars,
    n=8 and: 74 chars, both walked. A small symmetric table instead matches a rule
    a count.
    Where the leading inputs leave only two tables, one is stripped or halved to
    the digit that reads the other.

Decisions:
    A named repeated block, expanded before lookup, saved 0% on random tables
    and 7.9% at n=12 on exact repeats of a 2^10-row block, but 10.2% / 11.5%
    at n=14 with 2^11 / 2^12-row blocks, so it races the lookup.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from itertools import pairwise
from math import isqrt
from string import ascii_letters

from esolangs.generation.grid import grid_width
from esolangs.generation.helpers import _validate_truth_table, subtree_ids
from esolangs.generation.lookup import constant_output, counted_outputs
from esolangs.generation.projection import (
    SplitLookup,
    WeightedLookup,
    _residual_ids,
    counted_lookup,
    essential_inputs,
    input_weights,
    read_at,
    signed_lookups,
    split_lookups,
    split_tables,
)
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.token_balance import CELL_ASPECT
from esolangs.generation.wrap import balance_score
from esolangs.languages.thue.walk import walked
from esolangs.runtime._program import Program

#: Entries are ``a``/``b`` so a ``0``/``1`` input line is never mistaken for
#: one; ``L``/``E`` are sentinels, ``M``/``R`` and the read ``0``/``1`` markers.
_RULES = "\n".join(
    [
        # One entry left: print it and empty the state, which halts.
        "LRaE::=~0",
        "LRbE::=~1",
        # Start a round, over two entries so neither print rule above can also
        # match: one ``LR`` rule collided, and a draw then read an n+1st input.
        "LRaa::=LMaa",
        "LRab::=LMab",
        "LRba::=LMba",
        "LRbb::=LMbb",
        "M::=:::",
        # The line read is the marker: ``0`` keeps the first of each pair, ``1``
        # the second; the suffix left stays even, so none meets one entry.
        "0aa::=a0",
        "0ab::=a0",
        "0ba::=b0",
        "0bb::=b0",
        "0E::=RE",
        "1aa::=a1",
        "1ab::=b1",
        "1ba::=a1",
        "1bb::=b1",
        "1E::=RE",
        # Carry the marker back to the left sentinel for the next round.
        "aR::=Ra",
        "bR::=Rb",
        "::=",
    ]
)

#: The rules for a queue of rounds between ``L`` and ``R``, the next one
#: beside ``R``: ``K`` starts a halving round where ``LR`` did, and ``S``
#: reads a line and deletes it -- the digit lands beside ``R``, never an
#: entry, so no halving rule can fire on it.
_QUEUED_RULES = "\n".join(
    [
        *(
            "K" + rule[1:].replace("::=LM", "::=M") if "::=LM" in rule else rule
            for rule in _RULES.splitlines()[:-1]
        ),
        "SR::=MR",
        "0R::=R",
        "1R::=R",
        "::=",
    ]
)


#: Pair symbols of a packed layout, with the rules expanding each as ``R`` sweeps
#: left over it: four rules replace half the table.
_PAIRS = {"aa": "c", "ab": "d", "ba": "e", "bb": "f"}
_PACK_RULES = tuple(f"{symbol}R::=R{pair}" for pair, symbol in _PAIRS.items())


#: Most distinct symbols a level may name.
_LEVEL_SYMBOLS = 256
#: Symbols past the pairs': no table, control, chunk-name or syntax character.
_DEEP_SYMBOLS = "23456789!\"#$%&'()*+,-./;<>?@[\\]^_`{|}"


def _packed(entries: str, depth: int | None = None) -> tuple[str, tuple[str, ...], int]:
    """Return ``(symbols, rules, depth)`` with entries paired ``depth`` times.

    The first pairing takes the fixed :data:`_PAIRS`.  A later one names each
    distinct pair of symbols, ``gR::=cdR``, so ``R`` goes on to expand ``d``
    and ``c`` as it sweeps left.  Without ``depth``, pairing repeats while the
    total shrinks.
    """
    if depth == 0:
        return entries, (), 0
    text = "".join(_PAIRS[entries[i : i + 2]] for i in range(0, len(entries), 2))
    rules, level, issued = _PACK_RULES, 1, 0
    while level != depth and text[1:]:
        pairs = [text[i : i + 2] for i in range(0, len(text), 2)]
        names = {
            pair: (
                _DEEP_SYMBOLS[k]
                if k < len(_DEEP_SYMBOLS)
                else chr(0x100 + k - len(_DEEP_SYMBOLS))
            )
            for k, pair in enumerate(dict.fromkeys(pairs), issued)
        }
        # A rule is nine characters with its line break, so stop unless the
        # state gives up more pairs than that; a symbol carries at most 8 bits.
        if depth is None and not pairs[9 * len(names) :]:
            break
        if len(names) > _LEVEL_SYMBOLS:
            break
        issued += len(names)
        rules += tuple(f"{name}R::={pair}R" for pair, name in names.items())
        text = "".join(names[pair] for pair in pairs)
        level += 1
    return text, rules, level


#: Chunk-name symbols: no table or control symbol.  A queued layout also
#: leaves out matched ``K``/``S`` and reserves ``J`` to keep chunk names stable.
_NAME_ALPHABET = "".join(c for c in ascii_letters if c not in "abLMRECD")
_QUEUED_NAME_ALPHABET = "".join(c for c in _NAME_ALPHABET if c not in "KSJ")
_FOLD_NAME_ALPHABET = "".join(c for c in _QUEUED_NAME_ALPHABET if c not in "ZYWV")


def _chunk_marker(index: int, digits: int, alphabet: str) -> str:
    """Return a fixed-width name containing no table or control symbol."""
    name = []
    for _ in range(digits):
        index, digit = divmod(index, len(alphabet))
        name.append(alphabet[digit])
    return "".join(reversed(name))


def _width_limit(width: int | None) -> int | None:
    """Return ``width`` when it constrains the layout, else ``None``."""
    return width if width and width > 0 else None


def _constant(inputs: int, bit: str, width: int | None) -> str:
    """Read a queue, restoring its marker after each input, then print."""
    rules = ["SR::=:::", "0::=R", "1::=R", f"LR::=~{bit}"]
    state = "L" + "S" * inputs + "R"
    if width is not None and len(state) > max(8, width):
        alphabet = "".join(c for c in ascii_letters if c not in "LSR")
        digits = _marker_digits(inputs, len(alphabet))
        payload = max(1, max(8, width) - 2 * digits - 3)
        for index, offset in enumerate(range(0, inputs, payload)):
            name = _chunk_marker(index, digits, alphabet)
            following = (
                _chunk_marker(index + 1, digits, alphabet)
                if offset + payload < inputs
                else "R"
            )
            rules.append(f"{name}::=" + "S" * min(payload, inputs - offset) + following)
        # R appears only after the unique expansion marker has finished.
        state = "L" + _chunk_marker(0, digits, alphabet)
    return "\n".join([*rules, "::=", state])


#: One rule a row beats every other layout on all tables through three
#: inputs (n = 3: 33,020 chars against 49,530 over 254 tables); at four
#: it loses on all 65,534.
_ROW_RULES_TO = 3
#: Read markers: each consumes its digit, then calls the next read.
_ROW_MARKS = "ABC"


def _row_rules(truth_table: str, n: int) -> str:
    """Read every line behind ordered markers, then match the row whole.

    Every reachable state has one rule at one position: ``I`` is the only
    read, a marker meets one digit, and a row rule needs the last marker.
    """
    rules = ["I::=:::"]
    for mark, after in pairwise(_ROW_MARKS[:n]):
        rules.extend(f"{mark}{bit}::={bit}{after}I" for bit in "01")
    last = _ROW_MARKS[n - 1]
    for row, bit in enumerate(truth_table):
        bits = f"{row:0{n}b}"
        rules.append(f"{bits[:-1]}{last}{bits[-1]}::=~{bit}")
    return "\n".join([*rules, "::=", _ROW_MARKS[0] + "I"])


def thue(truth_table: str, width: int | None = None) -> str:
    """Return a Thue program computing ``truth_table``.

    Reads ``n`` lines, one ``0``/``1`` per input in table order, and prints
    the answer digit. Narrow layouts expand named chunks before reading.
    An ignored input's round reads and halves nothing, so the table is laid
    out at the rest; the queue's five rules lose below that saving.  Plain
    and queued layouts compete on every path, nearest the width first.
    """
    return _render(truth_table, width)


def _count_ones(outputs: str, n: int, used: list[int]) -> str:
    """Read a queue and append one X per set bit before matching the count.

    An ignored input is a ``T``: it reads through ``M`` like a table
    layout's ``S`` round and its digit, beside ``R``, is deleted.  A counted
    digit then rewrites only beside ``X`` or ``E``, so no state matches two
    rules.  The rightmost marker reads first.
    """
    if len(used) == n:
        rules = ["SR::=:::", "0::=R", "1::=RX"]
    else:
        rules = ["SR::=:::", "0X::=RX", "0E::=RE", "1X::=RXX", "1E::=RXE"]
        rules += ["TR::=MR", "M::=:::", "0R::=R", "1R::=R"]
    rules.extend(f"LR{'X' * i}E::=~{bit}" for i, bit in enumerate(outputs))
    queue = "".join("S" if i in used else "T" for i in reversed(range(n)))
    return "\n".join([*rules, "::=", f"L{queue}RE"])


#: The characters :func:`_strip`'s rules leave free, two a weight.
_LETTERS = "STUVWYZCDFGHIJKNOPABcdefghijklmnopqrstuvwxyz23456789"
_NAMED = len(_LETTERS) // 2


def _strip(weights: Sequence[int], outputs: str) -> str:
    """Strip each set input's weight in entries, then print the first one left.

    A weight has a queue letter and a mark: the letter beside ``R`` reads a
    line beside its mark, which a 0 turns into ``R`` and a 1 into ``Q`` and an
    ``X`` a unit.  Each ``X`` beside the table deletes an entry, and ``Q``
    beside it is ``R`` again, so every state has one rule at one position.
    """
    rules, names = _strip_rules(weights)
    return "\n".join([*rules, "::=", f"L{_queue(weights, names)}R{_letters(outputs)}"])


def _split(split: SplitLookup) -> str:
    """Strip one table, whose first entry left strips the next.

    ``<`` stands left of the first queue as ``L`` does of the last.  An entry
    beside it sweeps the rest of its table away as ``(`` or ``)``, and at the
    ``>`` after it becomes ``R`` or the bit's strip.
    """
    first, state, (weights, outputs) = split
    lead = max(i for i, weight in enumerate(first.weights) if weight) + 1
    before, weights = first.weights[:lead], weights[lead:]
    rules, names = _strip_rules([*before, *weights])
    drop = f"Q{'X' * abs(state)}"
    clear, marked = (drop, "R") if state < 0 else ("R", drop)
    rules += ["<Ra::=(", "<Rb::=)", "(a::=(", "(b::=(", ")a::=)", ")b::=)"]
    rules += [f"(>::={clear}", f")>::={marked}"]
    ahead = f"<{_queue(before, names)}R{_letters(first.table)}>"
    start = f"L{_queue(weights, names)}{ahead}{_letters(outputs)}"
    return "\n".join([*rules, "::=", start])


def _halves(bit: str, rest: str) -> str:
    """Halve ``bit``'s table to an entry, the digit that first halves ``rest``'s."""
    rounds, tables = [], []
    for table in (bit, rest):
        n = _validate_truth_table(table)
        kept = essential_inputs(table, n)
        rounds.append("".join("K" if i in kept else "S" for i in reversed(range(n))))
        tables.append(_thue_entries(read_at(table, kept, n)))
    rules = _QUEUED_RULES.removesuffix("::=") + "<RaE::=0\n<RbE::=1\n::="
    # The last round of ``rest``'s, its first input's, is the digit's.
    return f"{rules}\nL{rounds[1][:-1]}<{rounds[0]}R{tables[0]}E{tables[1]}E"


def _strip_length(lookup: WeightedLookup) -> int:
    """Price a table by its entries and its weights' rules."""
    return len(lookup.table) + sum(27 + abs(w) for w in {*lookup.weights})


def _letters(outputs: str) -> str:
    return outputs.translate(str.maketrans("01", "ab"))


def _queue(weights: Sequence[int], names: dict[int, tuple[str, str]]) -> str:
    return "".join(names[weight][0] for weight in reversed(weights))


def _strip_rules(
    weights: Sequence[int],
) -> tuple[list[str], dict[int, tuple[str, str]]]:
    """Return :func:`_strip`'s rules and each weight's queue letter and mark."""
    letters = zip(
        *[iter(_LETTERS)] * 2,
        strict=False,
    )
    names = dict(zip(sorted({*weights}), letters, strict=False))
    rules = ["M::=:::"]
    for weight, (letter, mark) in names.items():
        drop = f"Q{'X' * abs(weight)}" if weight else "R"
        clear, marked = (drop, "R") if weight < 0 else ("R", drop)
        rules += [f"{letter}R::=M{mark}", f"0{mark}::={clear}", f"1{mark}::={marked}"]
    rules += ["Xa::=", "Xb::=", "Qa::=Ra", "Qb::=Rb", "LRa::=~0", "LRb::=~1"]
    return rules, names


def _render(
    truth_table: str, width: int | None, *, tables: list[_Layout] | None = None
) -> str:
    """Render the best fit, reusing the balanced request's table plan."""
    n = _validate_truth_table(truth_table)
    limit = _width_limit(width)
    constant = None
    if (bit := constant_output(truth_table)) is not None:
        constant = _constant(n, bit, limit)
        if limit is None or n > 3 or grid_width(constant) <= limit:
            return constant
    counted = None
    used = essential_inputs(truth_table, n)
    if (
        outputs := counted_outputs(read_at(truth_table, used, n), len(used))
    ) is not None:
        counted = _count_ones(outputs, n, used)
    projected = input_weights(truth_table, n)
    classed = counted_lookup(projected)
    if tables is None:
        tables = _tables(truth_table)
    layouts = [_thue_layout(*layout, width) for layout in tables]
    if counted is not None:
        layouts.append(counted)
    weighted = [classed, *signed_lookups(projected)]
    # So many weights have names; more would mean 2^12 entries or more.
    layouts += [
        _strip(*lookup)
        for lookup in weighted
        if lookup is not None and len({*lookup.weights}) <= _NAMED
    ]
    layouts += [
        _split(split)
        for split in split_lookups(projected, _strip_length)
        if len({*split.first.weights, *split.second.weights}) <= _NAMED
    ]
    layouts += [_halves(bit, rest) for _, bit, rest in split_tables(truth_table, n)]
    layouts.extend(
        shared
        for layout in tables
        if (shared := _shared_layout(*layout, n)) is not None
    )
    if (walk := walked(truth_table, n, used)) is not None:
        layouts.append(walk)
    if constant is not None:
        layouts.append(constant)
    elif n <= _ROW_RULES_TO:
        layouts.append(_row_rules(truth_table, n))

    def overshoot(layout: str) -> int:
        return 0 if limit is None else max(0, grid_width(layout) - limit)

    return min(layouts, key=lambda layout: (overshoot(layout), len(layout)))


#: Rules for a constant half, on top of :data:`_QUEUED_RULES`.  ``Z`` reads the
#: first essential line: the half that survives is left whole, the other digit
#: deletes the entries to one (``V``) which the constant restores.  A queued
#: ``K`` meeting that single entry only reads and deletes its line, as ``S`` does.
_FOLD_RULES = (
    "ZR::=MWR",
    "VRa::=VR",
    "VRb::=VR",
    "KRaE::=MRaE",
    "KRbE::=MRbE",
)


def _fold(truth_table: str) -> tuple[str, str, tuple[str, ...]] | None:
    """Return ``(kept half, rounds, extra rules)`` storing one half of a table.

    The fold's eight rules cost 78 characters, so it wins from nine
    inputs ([ablations.constant_half_fold]); ``None`` when no half is
    constant.
    """
    n = _validate_truth_table(truth_table)
    essential = essential_inputs(truth_table, n)
    return _fold_projected(read_at(truth_table, essential, n), n, essential)


def _fold_projected(
    table: str, n: int, essential: list[int]
) -> tuple[str, str, tuple[str, ...]] | None:
    """Fold a constant half after projecting away ignored inputs."""
    if len(essential) < 2:
        return None
    half = len(table) // 2
    low, high = table[:half], table[half:]
    if (constant := constant_output(high)) is not None:
        kept, keep = low, "0"
    elif (constant := constant_output(low)) is not None:
        kept, keep = high, "1"
    else:
        return None
    other = "1" if keep == "0" else "0"
    rounds = "".join(
        "Z" if i == essential[0] else "K" if i in essential else "S"
        for i in reversed(range(n))
    )
    extra = (
        *_FOLD_RULES,
        f"{keep}WR::=R",
        f"{other}WR::=VR",
        f"VRE::=R{'ab'[constant == '1']}E",
    )
    return kept, rounds, extra


#: ``(table, rounds, extra rules, pairing levels)``.
_Layout = tuple[str, str | None, tuple[str, ...], int]


def _tables(truth_table: str) -> list[_Layout]:
    """Return the ``(table, rounds, extra rules, pairing levels)`` layouts.

    Queued only if an input is ignored; folded only if a half is constant;
    each also packed once the table is long enough for its four rules to pay,
    and as deep as shrinks it.
    """
    n = _validate_truth_table(truth_table)
    layouts: list[_Layout] = [(truth_table, None, (), 0)]
    essential = essential_inputs(truth_table, n)
    projected = (
        read_at(truth_table, essential, n) if len(essential) < n else truth_table
    )
    if len(essential) < n:
        rounds = "".join("K" if i in essential else "S" for i in reversed(range(n)))
        layouts.append((projected, rounds, (), 0))
    if (fold := _fold_projected(projected, n, essential)) is not None:
        layouts.append((*fold, 0))
    deeper = [
        (layout[0], layout[1], layout[2], depth)
        for layout in layouts
        if len(layout[0]) >= 64
        for depth in sorted({1, _packed(_thue_entries(layout[0]))[2]})
    ]
    return layouts + deeper


def _contracted(rules: str, *, queued: bool) -> str:
    """Return ``rules`` with the start rules shortened to one symbol.

    Only a completed return sweep contracts: ``D`` restores ``L`` before
    reading, so the shorter start rules cannot fire on ``R`` in the interior.
    """
    if queued:
        # ``KR`` and ``LR`` contract once a sweep completes.
        short = rules.replace("KR", "C").replace("LR", "C")
        return short.removesuffix("::=") + "KR::=C\nLR::=C\n::="
    short = rules.replace("LR", "C").replace("::=LM", "::=D")
    return short.removesuffix("::=") + "LR::=C\nD::=LM\n::="


def _chunked(
    rules_text: str,
    entries: str,
    rounds: str | None,
    alphabet: str,
    limit: int,
) -> str:
    """Return a program expanding named chunks of ``entries`` before reading."""
    length = len(entries)
    digits = _marker_digits(length, len(alphabet))
    # Payload covers its names' overhead, keeping even the narrowest source O(T).
    payload = max(digits, limit - digits - max(digits, 2) - 3)
    rules = rules_text.splitlines()[:-1]
    for index, offset in enumerate(range(0, length, payload)):
        marker = _chunk_marker(index, digits, alphabet)
        following = (
            _chunk_marker(index + 1, digits, alphabet)
            if offset + payload < length
            else "RE"
        )
        rules.append(f"{marker}::={entries[offset : offset + payload]}{following}")
    # No input marker exists until expansion finishes and R sweeps back to L.
    head = "L" + (rounds or "")
    return "\n".join([*rules, "::=", head + _chunk_marker(0, digits, alphabet)])


def _thue_layout(
    table: str,
    rounds: str | None,
    extra: tuple[str, ...],
    depth: int,
    width: int | None,
) -> str:
    """Return one layout: plain, or queued with a ``K``/``S`` round per input."""
    queued = rounds is not None
    entries = _thue_entries(table)
    base = _QUEUED_RULES if queued else _RULES
    if queued and len(entries) == 1:
        # No essential input: every round is a read-and-delete, so no sweep
        # or halving rule can fire and only the one printed answer is needed.
        base = "\n".join(
            [
                f"LR{entries}E::=~{'ab'.index(entries)}",
                # Chunk expansion puts R after the entry, before any read.
                f"{entries}R::=R{entries}",
                "SR::=MR",
                "M::=:::",
                "0R::=R",
                "1R::=R",
                "::=",
            ]
        )
    start, end = (f"L{rounds}R", "E") if queued else ("LM", "E")
    packing: tuple[str, ...] = ()
    if depth:
        # The state is a finished read's: ``R`` expands each pair on its way left.
        entries, packing, _ = _packed(entries, depth)
        start, end = f"L{rounds or ''}", "RE"
    if extra or packing:
        base = "\n".join([base.removesuffix("\n::="), *extra, *packing, "::="])
    program = f"{base}\n{start}{entries}{end}"
    limit = _width_limit(width)
    if limit is None or grid_width(program) <= limit:
        return program
    # Contracting would merge the fold's ``KRaE`` with the final ``LRaE``.
    rules_text = base if extra else _contracted(base, queued=queued)
    narrow = f"{rules_text}\n{start}{entries}{end}"
    if grid_width(narrow) <= limit:
        return narrow
    # One-symbol nodes fit only bounded arities (-40% at n=3, widths 1-8;
    # -22% at width 9); larger trees retain chunks.
    if not queued and len(entries) <= 8 and limit < 10:
        return _thue_short_tree(table)
    return _chunked(rules_text, entries, rounds, _alphabet(rounds, extra, depth), limit)


def _alphabet(rounds: str | None, extra: tuple[str, ...], depth: int) -> str:
    """Return the chunk-name symbols no rule of the layout matches."""
    if extra:
        alphabet = _FOLD_NAME_ALPHABET
    else:
        alphabet = _NAME_ALPHABET if rounds is None else _QUEUED_NAME_ALPHABET
    return "".join(c for c in alphabet if c not in "cdef") if depth else alphabet


def _shared_layout(
    table: str, rounds: str | None, extra: tuple[str, ...], depth: int, n: int
) -> str | None:
    """Expand one named aligned block through a unique frontier before lookup.

    Pairs past the first level name repeats themselves.
    """
    entries = _thue_entries(table)
    if len(entries) < 2 or depth > 1:
        return None
    packed = depth == 1
    # Pair symbols halve every span; the two extra frontier rules cost 18.
    unit = 2 if packed else 1
    ids = subtree_ids(entries.translate(str.maketrans("ab", "01")))
    best: tuple[int, int, int] | None = None
    saved = 0
    for depth, layer in enumerate(ids[:-1]):
        span = 1 << (len(ids) - 1 - depth)
        counts = Counter(layer)
        for index, state in enumerate(layer):
            copies = counts[state]
            saving = (copies - 1) * span // unit - copies - 31 - 9 * (unit - 1) * 2
            if state >= 2 and copies > 1 and saving > saved:
                best, saved = (index * span, span, copies), saving
    if best is None:
        return None
    row, span, copies = best
    length = len(entries)
    # Expand, then return R across the expanded table. Lookup itself costs
    # at most 2L+8n+32, including queued reads and the constant-half rules.
    startup = length + (length - copies * span) + copies + 1
    if (
        2 * length + 8 * n + 32 + startup > 2 * (1 << n) + 2 * n - 1
        or length + n + 8 > 1 << n
    ):
        return None
    alphabet = _alphabet(rounds, extra, depth)
    front, name = alphabet[0], alphabet[1]
    if packed:
        entries, extra = _packed(entries, 1)[0], (*extra, *_PACK_RULES)
        row, span, length = row // 2, span // 2, length // 2
    body = entries[row : row + span]
    encoded = "".join(
        name if entries[i : i + span] == body else entries[i : i + span]
        for i in range(0, length, span)
    )
    base = _QUEUED_RULES if rounds is not None else _RULES
    rules = [
        *base.splitlines()[:-1],
        *extra,
        *(f"{front}{c}::={c}{front}" for c in (_PAIRS.values() if packed else "ab")),
        f"{front}{name}::={body}{front}",
        f"{front}E::=RE",
        "::=",
    ]
    return "\n".join([*rules, "L" + (rounds or "") + front + encoded + "E"])


def _thue_entries(truth_table: str) -> str:
    """Return the table as ``a``/``b`` entries in bit-reversed row order."""
    length = len(truth_table)
    # Increment the row counter in bit-reversed order.
    entries = []
    row = 0
    for _ in range(length):
        entries.append("ab"[truth_table[row] == "1"])
        carry = length >> 1
        while row & carry:
            row ^= carry
            carry >>= 1
        row |= carry
    return "".join(entries)


def _thue_short_tree(truth_table: str) -> str:
    """Return seven-column interned residuals, consuming every input."""
    n = _validate_truth_table(truth_table)
    levels, children, _ = _residual_ids(truth_table, n)
    nodes = [state for level in levels[:-1] for state in level]
    names = ascii_letters.replace("I", "")
    count = len(nodes)
    ready = dict(zip(nodes, names[:count], strict=True))
    waiting = dict(zip(nodes, names[count : 2 * count], strict=True))
    leaves = dict(
        zip(levels[-1], names[2 * count : 2 * count + len(levels[-1])], strict=True)
    )
    rules = ["I::=:::", *(f"{name}::=~{bit}" for bit, name in leaves.items())]
    for node in nodes:
        # Ready and waiting symbols differ: a read can never expand twice.
        rules.append(f"{ready[node]}::={waiting[node]}I")
        for bit in range(2):
            child = children[node][bit]
            target = ready[child] if child in ready else leaves[child]
            rules.append(f"{waiting[node]}{bit}::={target}")
    return "\n".join([*rules, "::=", ready[levels[0][0]]])


def _marker_digits(length: int, base: int) -> int:
    """Return the name length, in ``base``-letter symbols, covering the table."""
    digits, capacity = 1, base
    while capacity < length:
        digits += 1
        capacity *= base
    return digits


def balance_thue(truth_table: str, default: str | None = None) -> str:
    """Balance chunk payloads at their quadratic crossing, plus the small tree.

    H=23+ceil(T/p). Above the rule floor, W=p+2d+3, plus at most one cell for d=1.
    W=CELL_ASPECT*H is quadratic in p; each layout takes the root. A +-CELL_ASPECT
    sweep around it saved 8 of 13,486 side over the corpus (0.06%).
    Each layout (see :func:`_tables`) is tuned at its own rule count.
    """
    layouts = _tables(truth_table)
    if default is None:
        default = _render(truth_table, None, tables=layouts)
    plain = min((_thue_layout(*layout, None) for layout in layouts), key=len)
    candidates = [default, plain, _render(truth_table, 1, tables=layouts)]
    cap = max(grid_width(default), grid_width(plain))
    for table, rounds, extra, depth in layouts:
        symbols, packing, _ = _packed(_thue_entries(table), depth)
        size = len(symbols)
        digits = _marker_digits(size, len(_alphabet(rounds, extra, depth)))
        base = _RULES if rounds is None else _QUEUED_RULES
        rules = len(base.splitlines()) + len(extra) + len(packing)
        offset = CELL_ASPECT * rules - 2 * digits
        root = (offset + isqrt(offset * offset + 4 * CELL_ASPECT * size)) // 2
        overhead = digits + max(digits, 2) + 3
        maximum = max(digits, cap - 1 - overhead)
        candidates.append(
            _thue_layout(
                table,
                rounds,
                extra,
                depth,
                min(maximum, max(digits, root)) + overhead,
            )
        )
    return min(candidates, key=balance_score)


def thue_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    if request.balance:
        return balance_thue(request.table)
    return thue(request.table, request.width)


def thue_balance_request(request: BalanceRequest) -> Program:
    """Balance source emitted by a replacement entrypoint."""
    return balance_thue(request.table, request.text_source())
