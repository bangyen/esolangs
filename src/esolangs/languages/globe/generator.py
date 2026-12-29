"""Globe Boolean program generator: one state halves the table by each input.

The initial string is the inputs, ``A`` or ``B`` with level subscripts, then the
table, ``X`` or ``Y`` a row; ``I`` expands it where a symbol stands for k rows.
In ``S`` the rows at odd parity go.  Every row is odd there and so is a plain
``B``, the last input left, so the even rows stay after an ``A`` and the odd ones
after a ``B``.  That step deletes this ``B`` and takes a level off the others,
all before it.  In ``T`` only the rows are odd: a lone one goes on to ``F``,
where only ``Y`` is odd, and the state change prints its ``0`` or ``1``.

A table by a weighted sum of its inputs instead halves the sum and one answer
a sum together (:func:`_summed`): majority at n=12 737 -> 179 chars
(2026-12-26).  Inputs without subscripts that one step turns into the parity
of those before it put the table in mixed order instead (:func:`_mixed`):
random n=8 0.827 (2026-12-27).

Size:
    O(T/k) table symbols, a rule a distinct one, O(n log n) more: O(T);
    n=4 parity: 126 chars, n=10 random 1847: 511 chars; n=16 random 1847: 13,543 chars

Decisions:
    A state a level took three rules each, and symbols decoded in the levels
    two rules a symbol ([ablations.one_state_20261225]).
"""

from itertools import groupby, pairwise
from string import ascii_letters

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.projection import (
    WeightedLookup,
    counted_lookups,
    essential_inputs,
    input_weights,
    read_at,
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
#: One-character names for blocks: ``A`` and ``B`` are inputs, ``X`` and ``Y`` rows.
_FRESH = [c for c in ascii_letters if c not in "ABXY"]
#: The state change printing ``'0'``; ``'1'`` takes one ``+`` more.
_ZERO = "+" * ord("0")
#: The state and bracket of each counting pass (:func:`_summed`).
_PASSES = tuple(zip("IJKLM", "CDEGH", strict=True))
#: Race :func:`_mixed` against the level chain.
_MIXED = True
#: The halving state's rules in :func:`_mixed`: ``B`` is odd, ``A`` at odd parity
#: becomes ``B`` and ``B`` at even parity ``A``, so each input becomes the parity
#: of the inputs before it.  Found once by enumerating every two-symbol pair
#: (notes/size-round-19/globe/tsearch.py); a frozen constant.
_PREFIX_PARITY = ("S1A:B", "S0B:A@1")


def _level(index: int) -> str:
    """Level 0 has no subscript; level k > 0 has k - 1's."""
    return str(index - 1).translate(_SUBSCRIPTS) if index else ""


def _fresh(index: int) -> str:
    letter, rest = _FRESH[index % len(_FRESH)], index // len(_FRESH)
    return letter + _level(rest)


def _layout(truth_table: str, chunks: int | None = None) -> TemplateLayout:
    """Return the shorter of the table's layout and the best weighted sum's.

    ``chunks`` forces the table's (:func:`_laid_out`).
    """
    layouts = [_laid_out(truth_table, chunks or 0)]
    if chunks is None and constant_output(truth_table) is None:
        n = len(truth_table).bit_length() - 1
        lookups = counted_lookups(WeightedLookup(*input_weights(truth_table, n)))
        layouts += filter(None, map(_summed, lookups))
        if _MIXED:
            layouts.append(_mixed(truth_table, n))
    return min(layouts, key=lambda layout: len(layout.source))


def _summed(lookup: WeightedLookup) -> TemplateLayout | None:
    """Halve the weighted sum of the inputs and the answers together.

    The string is the inputs, then an answer a sum, padded to a power of two.
    In every ``S`` state each ``B`` and each answer is odd, so the answer at
    index j follows sum + j odd symbols.  A step deletes the answers at odd
    parity, leaving those with j = sum mod 2, and turns each ``B`` at even
    parity into ``A``, leaving sum // 2: the answer at the sum keeps index sum.
    After log2 of the answers one is left, and ``F`` prints it.
    A weight but one first takes a step of its own: a symbol odd in that state
    alone brackets each run of its inputs, whose ``B`` becomes its weight in
    ``B``, or ``A`` where ignored.  None past the passes named.
    Two classes of six at n=12: 1,082 -> 283 chars (2026-12-26).
    """
    weights, answers = lookup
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
    for state, after in pairwise(states):
        rules += [f"{state}0:{after}", f"{state}1:{after}"]
    rules.remove(f"{states[-2]}0:F")  # As in :func:`_body`.
    rules += ["F0Y:Y@1", "F0:$!", "F1:$+!"]
    tail = f"{rows} {opening[0]}\n" + "\n".join(rules) + "\n"
    return layout_fragments((*filter(None, head), tail), char=TEMPLATE_CHAR)


def _mixed_index(row: int, n: int) -> int:
    """Return the position of input word ``row`` in the table after the S steps.

    Step j sees the total parity t_j of the inputs, each then turned into the
    parity of those before it; bit j - 1 of the position is t_j.  The vector
    of those parities t = (1^T P^(j-1) x)_j, P the strict prefix sum over
    GF(2), has its row j end in a 1 at position n - j: a bijection.
    """
    word = [(row >> (n - 1 - i)) & 1 for i in range(n)]
    index = 0
    for step in range(n):
        parity, before = 0, []
        for bit in word:
            before.append(parity)
            parity ^= bit
        index |= parity << step
        word = before
    return index


def _mixed_order(m: int) -> list[int]:
    """Return :func:`_mixed_index` of every row, in O(1) each.

    The position is linear over GF(2) in the row, so a row's is its lowest
    bit's XOR the rest's: :func:`_mixed_index` per row took O(m^2) each.
    """
    basis = [_mixed_index(1 << bit, m) for bit in range(m)]
    order = [0] * (1 << m)
    for row in range(1, 1 << m):
        low = row & -row
        order[row] = order[row ^ low] ^ basis[low.bit_length() - 1]
    return order


def _mixed(truth_table: str, n: int) -> TemplateLayout:
    """Halve the table by the parity of the inputs, each step mixing them.

    The inputs are plain ``A`` and ``B``: in ``S`` every row and each ``B`` is
    odd, and :data:`_PREFIX_PARITY` turns each input into the parity of those
    before it, so the rows kept follow the total parity of that step.  The m
    parities are a bijection of the m inputs read, so the table lies at
    :func:`_mixed_index`: no subscripts, no rule a level, no rule deleting
    ``B``.  An ignored input takes a subscript no rule names: inert.
    """
    used = essential_inputs(truth_table, n)
    m = len(used)
    table = read_at(truth_table, used, n)
    rows = ["X"] * len(table)
    for at, bit in zip(_mixed_order(m), table, strict=True):
        rows[at] = "XY"[int(bit)]
    string, expanding = _packed("".join(rows))
    each, first = divmod(len(_ZERO), m - 1) if m > 1 else (0, len(_ZERO))
    rules = [*expanding, f"I0:S{'+' * first}", *_PREFIX_PARITY]
    rules += ["S1X:@1", "S1Y:@1", "S0:T", "S1:T"]
    if m > 1:
        rules.append(f"T0:S{'+' * each}")
    rules += ["T0X:X@1", "T0Y:Y@1", "T1:F", "F0Y:Y@1", "F0:$!", "F1:$+!"]
    tokens: list[str | InputSlot] = []
    for slot in range(n):
        tokens.extend((_INPUT, "" if slot in used else _level(1)))
    tokens.append("".join(string) + " I\n" + "\n".join(rules) + "\n")
    return layout_fragments(tokens, char=TEMPLATE_CHAR)


def _packed(rows: str) -> tuple[list[str], list[str]]:
    """Return the table's symbols and the rules that expand them.

    A symbol stands for k rows, k the one with the shortest program; rows past the
    last whole symbol stay.
    """
    layouts = []
    for size in range(1, len(rows).bit_length()):
        whole = len(rows) // size * size if size > 1 else 0
        blocks = [rows[i : i + size] for i in range(0, whole, size)]
        names = {block: _fresh(k) for k, block in enumerate(dict.fromkeys(blocks))}
        rules = [f"I0{name}:{block}" for block, name in names.items()]
        layouts.append(([names[block] for block in blocks] + [*rows[whole:]], rules))
    return min(
        layouts, key=lambda layout: len("".join(layout[0]) + "\n".join(layout[1]))
    )


def _laid_out(truth_table: str, chunks: int) -> TemplateLayout:
    """Lay out the program; ``chunks`` > 0 seeds the table through rules.

    That many rule lines carry the table instead of the header: the
    balanced route.
    """
    n = _validate_truth_table(truth_table)
    bit = constant_output(truth_table)
    used = essential_inputs(truth_table, n) if bit is None else []
    levels = {slot: _level(k) for k, slot in enumerate(reversed(used))}
    tokens: list[str | InputSlot] = []
    for slot in range(n):
        # An inessential input takes an unused level's subscript: inert.
        tokens.extend((_INPUT, levels.get(slot, _level(len(used)))))
    if bit is not None:
        tokens.append(f"{'XY'[int(bit)]} I\nI0:${_ZERO}{'+' * int(bit)}!\n")
        return layout_fragments(tokens, char=TEMPLATE_CHAR)
    rows = read_at(truth_table, used, n).translate(str.maketrans("01", "XY"))
    tokens.append(_body(len(used), *_packed(rows), chunks))
    return layout_fragments(tokens, char=TEMPLATE_CHAR)


def _body(m: int, string: list[str], expanding: list[str], chunks: int) -> str:
    """Return the table and the rules that halve it once an input."""
    # T goes back to S once an input but the last, and prints a share each time.
    each, first = divmod(len(_ZERO), m - 1) if m > 1 else (0, len(_ZERO))
    rules = [*expanding, f"I0:S{'+' * first}"]
    if chunks:
        header = _SEED + _level(m + 1) + f" {_SOW}\n"
        rules = [*_sow(string, chunks, m + 1), *rules]
    else:
        header = "".join(string) + " I\n"
    rules += ("S0B:@1", "S1X:@1", "S1Y:@1", "S0:T", "S1:T")
    # The last input left is the one without a subscript.
    rules += (f"S0B{_level(k)}:B{_level(k - 1)}" for k in range(1, m))
    if m > 1:
        rules.append(f"T0:S{'+' * each}")
    rules += ("T0X:X@1", "T0Y:Y@1", "T1:F", "F0Y:Y@1", "F0:$!", "F1:$+!")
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
