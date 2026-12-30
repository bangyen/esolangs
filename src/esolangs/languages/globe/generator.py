"""Globe Boolean program generator: the inputs read by ``?``, then the table halved.

A reader of n + 12 rules (:func:`_reader`) reads the inputs with the page's
``?``, a ``0``/``1`` stream and one newline after it, and writes each as a
plain ``A`` or ``B`` before the marker ``Z``; a count of the inputs left starts
the main program after the last.  The
reader writes the same symbol for every input, so the main program cannot give
an input its own subscript.

The main string is the inputs, then the table, ``X`` or ``Y`` a row; ``I``
expands it where a symbol stands for k rows.  In ``S`` every row and each ``B``
is odd, and :data:`_PREFIX_PARITY` turns each input into the parity of those
before it, so the rows kept follow the total parity of that step
(:func:`_mixed`).  In ``T`` only the rows are odd: a lone one goes on to ``F``,
where only ``Y`` is odd, and the state change prints its ``0`` or ``1``.

A table by a weighted sum of its inputs, the same symbols between every two of
them, instead halves the sum and one answer a sum together (:func:`_summed`):
majority at n=12 is 276 chars against 904, div3's alternating weights 329
against 878 (2026-12-29).

Size:
    O(T/k) table symbols, a rule a distinct one, O(n log n) more, and the
    reader's n + 12 rules: O(T);
    n=4 parity: 231 chars, n=10 random 1847: 662 chars; n=16 random 1847: 13,748 chars

Decisions:
    * The inputs come through ``?``, the page's input, as the contract
      requires wherever the page's I/O can carry them; it is not a size
      choice.
    * Symbols of k rows expand first, one rule each: a state a level and
      symbols decoded in the levels took more ([ablations.one_state_20261225]).
"""

from itertools import groupby, pairwise
from string import ascii_letters
from typing import NamedTuple

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.projection import (
    WeightedLookup,
    counted_lookups,
    input_weights,
)
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.wrap import balance_score

_SUBSCRIPTS = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")
#: The symbol the reader writes each input before; no main rule names it.
_MARK = "Z"
#: One-character names for blocks: ``A`` and ``B`` are inputs, ``X`` and ``Y``
#: rows, ``Z`` the reader's marker.
_FRESH = [c for c in ascii_letters if c not in "ABXYZ"]
#: The state change printing ``'0'``; ``'1'`` takes one ``+`` more.
_ZERO = "+" * ord("0")
#: The state and bracket of each counting pass (:func:`_summed`).
_PASSES = tuple(zip("IJKLM", "CDEGH", strict=True))
#: The halving state's rules in :func:`_mixed`: ``B`` is odd, ``A`` at odd parity
#: becomes ``B`` and ``B`` at even parity ``A``, so each input becomes the parity
#: of the inputs before it.  Found once by enumerating every two-symbol pair
#: (notes/size-round-19/globe/tsearch.py); a frozen constant.
_PREFIX_PARITY = ("S1A:B", "S0B:A@1")
#: The reader's first state, which reads the first input.
_START = "j"
#: The reader's count of inputs left, leftmost in the string; the main program
#: never names it, and ``Z`` with a subscript is never a fresh name.
_COUNT = _MARK


class _Route(NamedTuple):
    """The main program, for the reader to write its inputs into.

    The string before and after the inputs, the start state, the rules, and
    the symbols the reader writes before each input.
    """

    head: str
    tail: str
    start: str
    rules: list[str]
    before: str = ""


def _reader(start: str, n: int, before: str = "") -> list[str]:
    """Read the n inputs, a ``0``/``1`` stream and a newline, before :data:`_MARK`.

    ``?`` skips the next 48 or 49 uses after a ``0`` or ``1`` and swaps the next
    step, so a byte shows only by where the next read lands: ``q`` and ``r``
    spend the skips in turn, and the swapped step is in ``r`` after a ``0`` and
    in ``q`` after a ``1``, each writing its input.  The last input's next read
    is the newline's.  The count, ``Z`` with n + 1 under it, falls on every
    swapped step (``-1``): the first read's and each input's.  ``a``, entered
    without a read, finds it odd at 0, deletes it and starts the main program;
    else its use of ``?`` is the next byte's first skip.  No state entered by a
    read has an odd symbol, as ``?`` requires.
    """
    return [
        f"{_START}0:k?",
        "k1:q",
        "q0:r?",
        "r0:q?",
        f"r1{_MARK}:{before}A{_MARK}",
        f"q1{_MARK}:{before}B{_MARK}",
        "r1:a",
        "q1:a",
        "a0:r?",
        f"a1:{start}",
        f"a0{_count(0)}:@1",
        *(f"-1{_count(m)}:{_count(m - 1)}" for m in range(1, n + 2)),
    ]


def _count(m: int) -> str:
    """The count symbol for m: :data:`_COUNT` with m as a subscript."""
    return _COUNT + str(m).translate(_SUBSCRIPTS)


def _read(route: _Route, n: int) -> str:
    """Return the program: the reader before the main program's rules."""
    head, tail, start, rules, before = route
    header = f"{_count(n + 1)}{head}{_MARK}{tail} {_START}\n"
    return header + "\n".join([*_reader(start, n, before), *rules]) + "\n"


def _level(index: int) -> str:
    """Level 0 has no subscript; level k > 0 has k - 1's."""
    return str(index - 1).translate(_SUBSCRIPTS) if index else ""


def _fresh(index: int) -> str:
    letter, rest = _FRESH[index % len(_FRESH)], index // len(_FRESH)
    return letter + _level(rest)


def _layout(truth_table: str, chunks: int | None = None) -> str:
    """Return the shortest of the routes.

    ``chunks`` forces the prefix parity route, its table seeded through that
    many rules if positive (:func:`_sow`).
    """
    n = _validate_truth_table(truth_table)
    bit = constant_output(truth_table)
    if bit is not None:
        rows = "XY"[int(bit)]
        return _read(_Route("", rows, "I", [f"I0:${_ZERO}{'+' * int(bit)}!"]), n)
    routes: list[_Route] = []
    if chunks is None:
        lookups = counted_lookups(WeightedLookup(*input_weights(truth_table, n)))
        routes += filter(None, map(_summed, lookups))
    # Last: ties keep the sums.
    routes.append(_mixed(truth_table, n, chunks or 0))
    return min((_read(route, n) for route in routes), key=len)


def _summed(lookup: WeightedLookup) -> _Route | None:
    """Halve the weighted sum of the inputs and the answers together.

    The string is the inputs, then an answer a sum, padded to a power of two.
    In every ``S`` state each ``B`` and each answer is odd, so the answer at
    index j follows sum + j odd symbols.  A step deletes the answers at odd
    parity, leaving those with j = sum mod 2, and turns each ``B`` at even
    parity into ``A``, leaving sum // 2: the answer at the sum keeps index sum.
    After log2 of the answers one is left, and ``F`` prints it.
    A weight but one first takes a step of its own: a symbol odd in that state
    alone brackets each run of its inputs, whose ``B`` becomes its weight in
    ``B``, or ``A`` where ignored.  None past the passes named, or where the
    reader cannot write the brackets: the same before every input.
    Two classes of six at n=12: 1,082 -> 283 chars (2026-12-26).
    """
    weights, answers = lookup
    passes = dict(zip(sorted(set(weights) - {1}), _PASSES, strict=False))
    if len(passes) < len(set(weights) - {1}):
        return None
    # The symbols before the first input, between two, and after the last.
    pieces = [""]
    for weight, run in groupby(weights):
        bracket = passes[weight][1] if weight in passes else ""
        pieces[-1] += bracket
        pieces += [""] * len(list(run))
        pieces[-1] += bracket
    head, *between, tail = pieces
    if len(set(between)) > 1:
        return None
    each = between[0] if between else ""
    if not head.endswith(each):
        return None
    steps = (len(answers) - 1).bit_length()
    rows = answers.ljust(1 << steps, "0").translate(str.maketrans("01", "XY"))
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
    rules.remove(f"{states[-2]}0:F")  # As in :func:`_mixed`.
    rules += ["F0Y:Y@1", "F0:$!", "F1:$+!"]
    return _Route(head[: len(head) - len(each)], tail + rows, opening[0], rules, each)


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


def _mixed(truth_table: str, n: int, chunks: int) -> _Route:
    """Halve the table by the parity of the inputs, each step mixing them.

    The inputs are plain ``A`` and ``B``: in ``S`` every row and each ``B`` is
    odd, and :data:`_PREFIX_PARITY` turns each input into the parity of those
    before it, so the rows kept follow the total parity of that step.  The n
    parities are a bijection of the n inputs, so the table lies at
    :func:`_mixed_index`.  ``chunks`` > 0 seeds the table through that many
    rule lines instead of the header: the balanced route.
    """
    rows = ["X"] * len(truth_table)
    for at, bit in zip(_mixed_order(n), truth_table, strict=True):
        rows[at] = "XY"[int(bit)]
    string, expanding = _packed("".join(rows))
    each, first = divmod(len(_ZERO), n - 1) if n > 1 else (0, len(_ZERO))
    rules = [*expanding, f"I0:S{'+' * first}", *_PREFIX_PARITY]
    rules += ["S1X:@1", "S1Y:@1", "S0:T", "S1:T"]
    if n > 1:
        rules.append(f"T0:S{'+' * each}")
    rules += ["T0X:X@1", "T0Y:Y@1", "T1:F", "F0Y:Y@1", "F0:$!", "F1:$+!"]
    if chunks:
        return _Route("", _SEED + _level(1), _SOW, [*_sow(string, chunks, 1), *rules])
    return _Route("", "".join(string), "I", rules)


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


#: The balanced route's seed symbols (``A`` with a subscript) and the state that
#: unrolls them; no other rule names either.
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
    """Build a Globe program reading its inputs and printing ``truth_table[row]``."""
    return _layout(truth_table)


def globe_request(request: GenerationRequest) -> str:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)


def globe_balance_request(request: BalanceRequest) -> str:
    """The squarest of the header layout and the table seeded through rules.

    The header cannot wrap, so k = 1, 2, 4, ... rule lines up to its length
    carry the table instead.
    """
    best = request.text_source()
    if constant_output(request.table) is not None:
        return best
    greedy = _layout(request.table, 0)
    header = max(len(program.split("\n", 1)[0]) for program in (best, greedy))
    if balance_score(greedy) < balance_score(best):
        best = greedy
    k = 1
    while k <= header:
        layout = _layout(request.table, k)
        if balance_score(layout) < balance_score(best):
            best = layout
        k *= 2
    return best
