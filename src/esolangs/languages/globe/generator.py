"""Globe Boolean program generator: a parity filter halving the table per input.

The initial string is the inputs, ``A`` or ``B`` with level subscripts,
then the table: ``X`` or ``Y`` per row, or one symbol per block of ``2^d``
rows.  Level k's state makes ``Bₖ`` odd, so every table symbol follows
``bit_k`` odd inputs.  The essential inputs run last first.

The first d levels decode blocks: a block becomes its even rows at parity
0 and its odd rows at parity 1, so the inputs' bits select the rows whose
low index bits match, in order.  A block whose rows pair up equally is
named for its half and needs no rule; the others get fresh letters.  The
remaining levels, ``S₋``, make every row odd too: the row at index j
follows ``bit_k + j`` odd symbols, and ``S₋1X:@1`` and ``S₋1Y:@1`` delete
those at odd parity.  One row is left, and in ``F``, where only ``Y`` is
odd, the state change prints its ``0`` or ``1``.  Complementary
blocks also race one name, the second spelled ``Δ`` before the first: ``Δ`` is
even until ``F``, so it is deleted with its row or flips the row printed
(n=12 random xor halves: 823 chars against 1,054).  A constant half of
the first input is raced as a table of the other half: level 0 then runs
in ``L``, which turns the last row into the constant on that side.
With neither half constant, a constant quarter of the first two inputs
is raced as three live blocks: ``L`` keeps an outer row or turns the middle
block's ``Z``/``W`` row into the constant.

A table symmetric in its essential inputs instead halves their count and
one answer a count together (:func:`_counted`): majority at n=12 737 -> 179
chars.  A table a small state machine answers may walk it instead
(:func:`_walked`): at n=12, "11 occurs" takes 423 chars against 715.

Size:
    O(T/2^d) table symbols, the decode rules, O(n log n) more; d deepens
    while that shrinks the program: O(T);
    from sixteen inputs the first candidate packs a power of two near n/2
    rows per cell, keeping the live symbol string linear in bits;
    n=4 parity: 149 chars, n=10 random 1847: 764 chars; n=16 random 1847: 12,275 chars

Decisions:
    One state per level filters in one step: the screen's read, then
    keep-even or keep-odd, states took three.  Blocks decode in their own
    levels ([ablations.blocks_20261129]: 797 chars, against 1378 unpacked
    and 2488 for the screen).
"""

from itertools import groupby, pairwise
from string import ascii_letters

from esolangs.generation.helpers import _validate_truth_table, constant_span_test
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import STATES, machine
from esolangs.generation.projection import (
    SignedSum,
    WeightedLookup,
    essential_inputs,
    input_weights,
    read_at,
    signed_sums,
)
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import (
    InputSlot,
    TemplateLayout,
    TemplateToken,
    layout_fragments,
)
from esolangs.generation.wrap import balance_score
from esolangs.languages.globe.descriptor import PAIR, TEMPLATE_CHAR

_INPUT = InputSlot(1, PAIR)
_SUBSCRIPTS = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")
#: One-character names for blocks, at most one a byte: ``A`` and ``B`` are
#: inputs, ``X`` and ``Y`` rows.  Past ASCII come the accented Latin letters.
_FRESH: list[str] = [
    c
    for c in (*ascii_letters, *map(chr, range(0xC0, 0x250)))
    if (c.islower() or c.isupper()) and c not in "ABXY"
][:256]
#: Spells a block as its complement's name; ``_FRESH`` never takes it.
_NOT = "Δ"
#: The state change printing ``'0'``; ``'1'`` takes one ``+`` more.
_ZERO = "+" * ord("0")
#: The state and bracket of each counting pass (:func:`_counted`).
_PASSES = tuple(zip("IJKLM", "CDEGH", strict=True))


def _level(index: int) -> str:
    """Level 0 has no subscript; level k > 0 has k - 1's."""
    return str(index - 1).translate(_SUBSCRIPTS) if index else ""


def _fresh(index: int) -> str:
    letter, rest = _FRESH[index % len(_FRESH)], index // len(_FRESH)
    return letter + _level(rest)


#: Row symbols: ``X``/``Y``, and a quarter fold's middle block ``Z``/``W``.
_ROWS = "XYZW"
_FRESH4 = [c for c in _FRESH if c not in _ROWS]


def _fresh4(index: int) -> str:
    letter, rest = _FRESH4[index % len(_FRESH4)], index // len(_FRESH4)
    return letter + _level(rest)


class _Blocks:
    """Blocks of rows, hash-consed: ids 0 and 1 are rows, others pairs.

    Each block's halves (its even rows, its odd rows) are built from its
    parts' halves, so a distinct block costs O(1).
    """

    def __init__(self, leaves: int = 2) -> None:
        self.ids: dict[tuple[int, int], int] = {}
        self.leaves = leaves
        self.halves: list[tuple[int, int]] = [(row, row) for row in range(leaves)]
        #: Each joined block's parts, and the complements found so far.
        self.keys: list[tuple[int, int]] = []
        self.flipped: dict[int, int] = {}

    def join(self, left: int, right: int) -> int:
        key = (left, right)
        if key not in self.ids:
            if left < self.leaves:
                halves = key
            else:
                (le, lo), (re, ro) = self.halves[left], self.halves[right]
                halves = (self.join(le, re), self.join(lo, ro))
            self.ids[key] = len(self.halves)
            self.halves.append(halves)
            self.keys.append(key)
        return self.ids[key]

    def complement(self, block: int) -> int:
        """Return the block of the opposite rows, adding it if new."""
        if block not in self.flipped:
            if block < self.leaves:
                self.flipped[block] = 1 - block
            else:
                left, right = self.keys[block - self.leaves]
                other = self.join(self.complement(left), self.complement(right))
                self.flipped[block], self.flipped[other] = other, block
        return self.flipped[block]

    def plain(self, block: int) -> bool:
        """Whether the block is a row, or names its equal halves."""
        return block < self.leaves or self.halves[block][0] == self.halves[block][1]


def _decode(
    blocks: _Blocks, table: list[int], depth: int, *, shared: bool = False
) -> tuple[list[str], list[str]]:
    """Return the table's symbols and the decode rules of levels depth..1.

    ``shared`` gives a block and its complement one name, :data:`_NOT` apart.
    """
    reps: dict[int, tuple[str, int]] = {}

    def split(block: int) -> tuple[str, int]:
        """Return the mark and the block that carries the name."""
        if not shared or block < blocks.leaves or blocks.plain(block):
            return "", block
        if block not in reps:
            reps[block] = ("", block)
            reps[blocks.complement(block)] = (_NOT, block)
        return reps[block]

    present, by_depth = list(dict.fromkeys(split(b)[1] for b in table)), []
    for _ in range(depth):
        fresh = [block for block in present if not blocks.plain(block)]
        by_depth.append(fresh)
        present = list(
            dict.fromkeys(split(h)[1] for b in present for h in blocks.halves[b])
        )
    names: dict[int, str] = dict(enumerate(_ROWS[: blocks.leaves]))
    for block in [b for fresh in by_depth for b in fresh]:
        index = len(names) - blocks.leaves
        names.setdefault(block, _fresh(index) if blocks.leaves == 2 else _fresh4(index))

    def name(block: int) -> str:
        mark, block = split(block)
        return mark + names[block] if block in names else name(blocks.halves[block][0])

    rules = [
        f"{_decoder(depth - j)}{p}{names[block]}:{name(blocks.halves[block][p])}"
        for j, fresh in enumerate(by_depth)
        for block in fresh
        for p in (0, 1)
    ]
    return [name(block) for block in table], rules


def _decoder(depth: int) -> str:
    return "D" + _level(depth - 1)


def _layout(truth_table: str, chunks: int | None = None) -> TemplateLayout:
    """The shortest of the plain layout and each constant-half fold."""
    plain = _laid_out(truth_table, chunks)
    if chunks is not None:
        return plain
    shared = _laid_out(truth_table, None, shared=True)
    n = len(truth_table).bit_length() - 1
    folds = [
        _laid_out(truth_table, None, lead) for lead in _constant_halves(truth_table, n)
    ]
    folds += [_quartered(truth_table, n, q) for q in _constant_quarters(truth_table, n)]
    if (counted := _counted(truth_table, n)) is not None:
        folds.append(counted)
    best = min([plain, shared, *folds], key=lambda layout: len(layout.source))
    # A state's two moves cost 16 characters, so none past this can win.
    walked = _walked(truth_table, n, min(STATES, len(best.source) // 16))
    return best if walked is None or len(best.source) <= len(walked.source) else walked


def _walked(truth_table: str, n: int, states: int) -> TemplateLayout | None:
    """Return a state machine walked a level per input, or None past ``states``.

    One symbol after the inputs is the machine's state.  Level k makes its
    ``Bₖ`` odd, so the symbol's parity is that bit, and one ``S₋`` rule a
    state and bit moves it at every level.  ``F`` makes the symbols of the
    states answering 1 odd.
    """
    if constant_output(truth_table) is not None:
        return None
    used = essential_inputs(truth_table, n)
    if (found := machine(read_at(truth_table, used, n), states)) is None:
        return None
    levels = {slot: _level(k) for k, slot in enumerate(used)}
    tokens: list[str | InputSlot] = []
    for slot in range(n):
        tokens.extend((_INPUT, levels.get(slot, _level(len(used)))))
    names = _FRESH[: len(found.answers)]
    last = [f"S{_level(k)}" for k in range(1, len(used))] + ["F"]
    rules = [f"I0:S{_ZERO}"]
    for bit, half in enumerate(found.moves):
        rules += [
            f"S₋{bit}{name}:{names[to]}"
            for name, to in zip(names, half, strict=True)
            if to is not None and names[to] != name
        ]
    for k, after in enumerate(last):
        here, odd = f"S{_level(k)}", f"B{_level(k)}"
        rules += (f"{here}0{odd}:{odd}@1", f"{here}0:{after}", f"{here}1:{after}")
    rules += [
        f"F0{name}:{name}@1"
        for name, answer in zip(names, found.answers, strict=True)
        if answer
    ]
    rules += ("F0:$!", "F1:$+!")
    tokens.append(f"{names[found.start]} I\n" + "\n".join(rules) + "\n")
    return layout_fragments(tokens, char=TEMPLATE_CHAR)


def _counted(truth_table: str, n: int) -> TemplateLayout | None:
    """Halve the count of set inputs and the answers together, or None.

    A table whose essential inputs interchange, in classes: the string is the inputs,
    then an answer a count, padded to a power of two.  In every ``S`` state
    each ``B`` and each answer is odd, so the answer at index j follows
    count + j odd symbols.  A step deletes the answers at odd parity,
    leaving those with j = count mod 2, and turns each ``B`` at even parity
    into ``A``, leaving count // 2: the answer at the count keeps index
    count.  After log2 of the answers one is left, and ``F`` prints it.
    A class of interchangeable inputs that does not weigh one first takes a
    step of its own: a symbol odd in that state alone brackets each of its
    runs, whose ``B`` becomes its weight in ``B``, or ``A`` where ignored.
    A negative weight takes the place of ``A`` and leaves ``B`` as ``A``.
    Two classes of six at n=12: 1,082 -> 289 chars.
    """
    if constant_output(truth_table) is not None:
        return None
    summed = signed_sums(WeightedLookup(*input_weights(truth_table, n)))
    layouts = [layout for s in summed if (layout := _summed(s)) is not None]
    return min(layouts, key=lambda layout: len(layout.source), default=None)


def _summed(lookup: SignedSum) -> TemplateLayout | None:
    """Return :func:`_counted` by ``lookup``, or None past the passes named."""
    weights, _, answers = lookup
    passes = dict(zip(sorted(set(weights) - {1}), _PASSES, strict=False))
    if len(passes) < len(set(weights) - {1}):
        return None
    steps = (len(answers) - 1).bit_length()
    rows = answers.ljust(1 << steps, "0").translate(str.maketrans("01", "XY"))
    head: list[TemplateToken] = []
    for weight, run in groupby(weights):
        bracket = passes[weight][1] if weight in passes else ""
        head += [bracket, *[_INPUT] * len(list(run)), bracket]
    halvings = [f"S{_level(k + 1)}" for k in reversed(range(steps))]
    opening = [state for state, _ in passes.values()] or ["I"]
    states = [*halvings, "F"]
    rules = [f"{opening[0]}0:{[*opening, *states][1]}{_ZERO}"]
    rules += [
        f"{state}0:{after}" for state, after in pairwise([*opening[1:], states[0]])
    ]
    rules += ["S₋0B:A@1", "S₋1X:@1", "S₋1Y:@1"]
    for weight, (state, bracket) in passes.items():
        rules += [f"{state}{bit}{bracket}:@1" for bit in "01"]
        rules.append(f"{state}1B:{'B' * weight or 'A'}")
        if weight < 0:
            rules.append(f"{state}1A:{'B' * -weight}")
    for state, after in pairwise(states):
        rules += [f"{state}0:{after}", f"{state}1:{after}"]
    rules.remove(f"{states[-2]}0:F")  # As in :func:`_body`.
    rules += ["F0Y:Y@1", "F0:$!", "F1:$+!"]
    tail = f"{rows} {opening[0]}\n" + "\n".join(rules) + "\n"
    return layout_fragments((*filter(None, head), tail), char=TEMPLATE_CHAR)


def _constant_halves(truth_table: str, n: int) -> list[tuple[int, str]]:
    """(side, symbol) for each constant half of the first input, live half not."""
    half = len(truth_table) // 2
    constant = constant_span_test(truth_table)
    return [
        (side, "XY"[int(truth_table[side * half])])
        for side in range(2 if n >= 2 else 0)
        if constant(side * half, (side + 1) * half)
        and not constant((1 - side) * half, (2 - side) * half)
    ]


def _constant_quarters(truth_table: str, n: int) -> list[int]:
    """Each constant quarter of the first two inputs, when neither half is."""
    quarter = len(truth_table) // 4
    constant = constant_span_test(truth_table)
    if n < 3 or constant(0, 2 * quarter) or constant(2 * quarter, 4 * quarter):
        return []
    return [q for q in range(4) if constant(q * quarter, (q + 1) * quarter)]


def _quartered(truth_table: str, n: int, q: int) -> TemplateLayout:
    """Lay out three live quarters; L turns the constant quarter's row.

    With b' = b xor [side is 0] for q = 2s + t, the constant quarter is
    b' = (1, 1).  The table holds b' = (0, 0), (0, 1) in ``Z``/``W``, then
    (1, 0).  Level 1 filters as usual, leaving the outer rows at b1' = 0 or
    the middle one at 1; in ``L``, X and Y are odd and deleted at parity 1,
    so b0' picks an outer row, or keeps the middle row as itself at 0 and
    turns it into the constant at 1.  Level k's odd input is ``A`` where its
    bit is complemented.
    """
    quarter = len(truth_table) // 4
    side, half = divmod(q, 2)
    symbol = "XY"[int(truth_table[q * quarter])]

    def block(b0: int, b1: int) -> list[int]:
        j = 2 * (b0 ^ (1 - side)) + (b1 ^ (1 - half))
        return [int(row) for row in truth_table[j * quarter : (j + 1) * quarter]]

    table = [*block(0, 0), *(2 + row for row in block(0, 1)), *block(1, 0)]
    blocks = _Blocks(4)
    string = [_ROWS[row] for row in table]
    decoding: list[str] = []
    depth = 0
    # Deepen while it shrinks the program, as the plain layout does.
    while depth < n - 2:
        deeper = [blocks.join(table[i], table[i + 1]) for i in range(0, len(table), 2)]
        packed, rules = _decode(blocks, deeper, depth + 1)
        cost = sum(len(rule) + 1 for rule in rules) - sum(
            len(rule) + 1 for rule in decoding
        )
        if len("".join(string)) - len("".join(packed)) <= cost:
            break
        depth, table, string, decoding = depth + 1, deeper, packed, rules
    tokens: list[str | InputSlot] = []
    for slot in range(n):
        tokens.extend((_INPUT, _level(slot)))
    states = ["L", *(f"S{_level(k)}" for k in range(1, n))]
    for j in range(depth):
        states[n - 1 - j] = _decoder(depth - j)
    rules = [
        *decoding,
        f"I0:{states[-1]}{_ZERO}",
        *(f"S₋1{row}:@1" for row in _ROWS),
        "L1X:@1",
        "L1Y:@1",
        "L0Z:X",
        "L0W:Y",
        f"L1Z:{symbol}",
        f"L1W:{symbol}",
    ]
    for k in reversed(range(n)):
        here, after = states[k], states[k - 1] if k else "F"
        odd = ("A" if (side, half)[k] == 0 else "B") if k < 2 else "B"
        rules += (
            f"{here}0{odd}{_level(k)}:{odd}{_level(k)}@1",
            f"{here}0:{after}",
            f"{here}1:{after}",
        )
    rules += ("F0Y:Y@1", "F0:$!", "F1:$+!")
    tokens.append("".join(string) + " I\n" + "\n".join(rules) + "\n")
    return layout_fragments(tokens, char=TEMPLATE_CHAR)


def _laid_out(
    truth_table: str,
    chunks: int | None,
    lead: tuple[int, str] | None = None,
    *,
    shared: bool = False,
) -> TemplateLayout:
    """Lay out the program; ``chunks`` > 0 seeds the table through rules.

    That many rule lines carry the table instead of the header: the
    balanced route.  With ``lead = (side, symbol)`` the table is the first
    input's live half; level 0 runs in ``L``, where the one row left is
    replaced by the constant when the first input's bit is ``side``.
    """
    n = _validate_truth_table(truth_table)
    if lead is not None:
        half = len(truth_table) // 2
        live = truth_table[(1 - lead[0]) * half : (2 - lead[0]) * half]
        rest = essential_inputs(live, n - 1)
        used = [0, *(i + 1 for i in rest)]
        rows = read_at(live, rest, n - 1)
    elif (bit := constant_output(truth_table)) is not None:
        used = []
        rows = bit
    else:
        used = essential_inputs(truth_table, n)
        rows = read_at(truth_table, used, n)
    levels = {slot: _level(k) for k, slot in enumerate(used)}
    tokens: list[str | InputSlot] = []
    for slot in range(n):
        # An inessential input takes an unused level's subscript: inert.
        tokens.extend((_INPUT, levels.get(slot, _level(len(used)))))
    if not used:
        tokens.append(f"{'XY'[int(rows)]} I\nI0:${_ZERO}{'+' * int(rows)}!\n")
        return layout_fragments(tokens, char=TEMPLATE_CHAR)
    blocks = _Blocks()
    table = [int(row) for row in rows]
    levels_left = len(used) - (lead is not None)
    depth = min(levels_left, (n // 2).bit_length() - 1) if n >= 16 else 0
    for _ in range(depth):
        table = [
            blocks.join(left, right)
            for left, right in zip(table[::2], table[1::2], strict=True)
        ]
    string, decoding = (
        _decode(blocks, table, depth, shared=shared)
        if depth
        else (["XY"[row] for row in table], [])
    )
    compactable = chunks is None and not shared
    four_rows = (string, decoding) if depth == 2 and compactable else None
    # Deepen while it shrinks the program; each depth halves the table, so
    # the attempts cost O(T) together.
    while depth < levels_left:
        deeper = [blocks.join(table[i], table[i + 1]) for i in range(0, len(table), 2)]
        packed, rules = _decode(blocks, deeper, depth + 1, shared=shared)
        cost = sum(len(rule) + 1 for rule in rules) - sum(
            len(rule) + 1 for rule in decoding
        )
        if len("".join(string)) - len("".join(packed)) <= cost:
            break
        depth, table, string, decoding = depth + 1, deeper, packed, rules
        if depth == 2 and compactable:
            four_rows = string, rules

    m = len(used)
    body = _body(m, depth, string, decoding, chunks or 0, lead=lead)
    if four_rows is not None:
        # Four-row blocks use only fourteen fresh symbols. Their second
        # decoder fits in E; compare complete bodies, including transitions.
        cells, rules = four_rows
        compact_rules = ["E" + r[2:] if r.startswith("D₀") else r for r in rules]
        candidate = _body(m, 2, cells, compact_rules, 0, compact=True, lead=lead)
        if len(candidate) < len(body):
            body = candidate
    tokens.append(body)
    return layout_fragments(tokens, char=TEMPLATE_CHAR)


def _body(
    m: int,
    depth: int,
    string: list[str],
    decoding: list[str],
    chunks: int,
    *,
    compact: bool = False,
    lead: tuple[int, str] | None = None,
) -> str:
    states = [f"S{_level(k)}" for k in range(m)]
    if lead is not None:
        # Outside the S₋ wildcard: the one row left stays, or turns constant.
        states[0] = "L"
    for j in range(depth):
        states[m - 1 - j] = "E" if compact and depth - j == 2 else _decoder(depth - j)
    rules = [*decoding, f"I0:{states[-1]}{_ZERO}", "S₋1X:@1", "S₋1Y:@1"]
    marked = any(_NOT in symbol for symbol in (*string, *decoding))
    if marked:
        rules.append(f"S₋1{_NOT}:")
    if lead is not None:
        side, symbol = lead
        rules += [f"L{side}X:{symbol}", f"L{side}Y:{symbol}"]
    if chunks:
        header = _SEED + _level(m + 1) + f" {_SOW}\n"
        rules = [*_sow(string, chunks, m + 1), *rules]
    else:
        header = "".join(string) + " I\n"
    for k in reversed(range(m)):
        here, after = states[k], states[k - 1] if k else "F"
        rules += (
            f"{here}0B{_level(k)}:B{_level(k)}@1",
            f"{here}0:{after}",
            f"{here}1:{after}",
        )
    if states[0] == "S":
        # Two rows enter S.  An even total there means a 0 input, which keeps
        # the first: a second step in S keeps it again, on an odd total.
        rules.remove("S0:F")
    rules += ("F0Y:Y@1", "F0:$!", "F1:$+!")
    if marked:
        # Odd at either parity, as a ``Δ`` before the row may follow another.
        rules += (f"F0{_NOT}:{_NOT}@1", f"F1{_NOT}:{_NOT}@1")
    return header + "\n".join(rules) + "\n"


#: The balanced route's seed symbols (``A`` past the input levels) and the
#: state that unrolls them; no other rule names either.
_SEED, _SOW = "A", "G"


def _sow(symbols: list[str], chunks: int, level: int) -> list[str]:
    """Rules that unroll the table in ``chunks`` steps of state ``G``.

    Seed j writes its chunk and seed j + 1; the last seed is odd in ``G``,
    so that step's odd total enters ``I`` with the header's string.
    """
    size = -(-len(symbols) // chunks)
    parts = [symbols[i : i + size] for i in range(0, len(symbols), size)]
    seeds = [_SEED + _level(level + j) for j in range(len(parts))]
    rules = [
        f"{_SOW}0{seed}:{''.join(part)}{nxt}"
        for seed, part, nxt in zip(seeds, parts, seeds[1:], strict=False)
    ]
    return [*rules, f"{_SOW}0{seeds[-1]}:{''.join(parts[-1])}@1", f"{_SOW}1:I"]


def globe(truth_table: str) -> str:
    """Build a Globe program printing ``truth_table[row]`` for the inputs."""
    return _layout(truth_table).source


def globe_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)


def globe_balance_request(request: BalanceRequest) -> TemplateLayout:
    """The squarest of the header layout and the table seeded through rules.

    The header cannot wrap, so k = 1, 2, 4, ... rule lines up to its length
    carry the table instead.
    """
    best = request.template_source()
    if constant_output(request.table) is not None:
        return best
    greedy = _layout(request.table, 0)
    header = max(len(p.source.split("\n", 1)[0]) for p in (best, greedy))
    if balance_score(greedy.source) < balance_score(best.source):
        best = greedy
    k = 1
    while k <= header:
        layout = _layout(request.table, k)
        if balance_score(layout.source) < balance_score(best.source):
            best = layout
        k *= 2
    return best
