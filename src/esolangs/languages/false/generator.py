"""FALSE Boolean generator: a formula, a lookup, a byte fold and a loop.

The formula and lookup read every input first, storing essential
bits and leaving ignored ones on the stack, below anything they reach.
Formulas combine their bits with Boolean operators or ``A x;[%B]?``;
lookup selects a 32-bit chunk, sixteen of them side by side under one
``O``, and multiplies the wanted bit into its sign position
([ablations.picked_chunks]). Both print a normalized answer digit.
A table symmetric in its essential inputs stores nothing: it folds the raw
bytes on the stack (:func:`_symmetric`).  Inputs that interchange only
within classes share a weight and pick among one answer a tuple of class
counts.  Where the leading inputs leave only two tables, one formula finds
which and a second stores that bit for its first read, and so on
(:func:`_split`; ``f ^ g ^ h`` over thirds at n=12: 133 chars, 174 as two).
A table that few states answer
(:mod:`esolangs.generation.machine`) leaves their moves on the stack and a
loop picks one an input (:func:`_walk`; two adjacent ones: 30 chars from n=4),
or one a bit of two numbers (:func:`_stepped`; a shared bit at n=12: 182 -> 68).
A table of few ones, few zeros or few runs is a list of the gaps between those
rows, taken off the row's index in turn (:func:`_listed`; sixteen random ones at
n=12: 386 -> 114).

Formulas hold their inputs in variables, so they split in the best of up to
four orders (:func:`folding_orders`; n=12 a & b == 0: 893 -> 185 chars). Shared
residuals retain ordered input positions, and a command budget preserves the
execution cap.  The alphabet bounds both stored-input routes; past it a table is
its answers on the stack, picked by the row (:func:`_picked`).

Size:
    O(n) for symmetric tables, O(T) for random ones; n=10 parity: 22 chars,
    n=10 random 1847: 458 chars.
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Sequence
from itertools import pairwise
from string import ascii_lowercase

from esolangs.generation.decision import folding_orders
from esolangs.generation.helpers import (
    _ASCII_ZERO,
    _validate_truth_table,
    subtree_ids,
)
from esolangs.generation.lookup import symmetric_outputs
from esolangs.generation.machine import Machine, machine, numberings, paired
from esolangs.generation.projection import (
    SignedSum,
    essential_inputs,
    input_weights,
    read_at,
    signed_sums,
    split_chains,
)
from esolangs.generation.reflow import wrap_program
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.token_balance import balanced_token_width
from esolangs.generation.wrap import _FALSE_COMMAND, _join_tokens, balance_score
from esolangs.runtime._program import Program

_SKIP = "^%"


def false(truth_table: str, width: int | None = None) -> str:
    """Return a FALSE program computing ``truth_table``.

    Reads ``n`` characters, one ``0``/``1`` per input in table order, and prints
    the answer digit.
    """
    n = _validate_truth_table(truth_table)
    ess = essential_inputs(truth_table, n)
    if not ess:
        program = "^" * n + truth_table[0] + "."
        return program if width is None else wrap_program(program, "false", width)
    # Stores no input, so it serves any arity.
    weights, answers = input_weights(truth_table, n, essential=ess)
    program = _picked(SignedSum(tuple(weights), 0, answers))
    # The expression build names its variables by input position, and
    # FALSE variables are a-z: past the alphabet it cannot be built.
    if ess[-1] < len(ascii_lowercase):
        projected = read_at(truth_table, ess, n)
        # The complement build trades 1 char (``~`` on the body) for the
        # cheap polarity of the combines, which favour a clear cofactor.
        for order in folding_orders(projected):
            split = read_at(projected, order, len(ess))
            tested = [ess[i] for i in order]
            for flip_out in (False, True):
                expression = _expression(split, n, tested, flip_out=flip_out)
                if len(expression) < len(program):
                    program = expression
        # [ablations.literal_lookup_build_trick_20261102]; existing routes
        # protect their structured classes, including linear parity.
        literal = _lookup(projected, n, ess)
        if len(literal) < len(program):
            program = literal
    for chain in split_chains(truth_table, n):
        staged = _split(chain)
        if staged is not None and len(staged) < len(program):
            program = staged
    if (found := machine(truth_table)) is not None:
        walk = _walk(found)
        if len(walk) < len(program):
            program = walk
    if (stepped := _stepped(truth_table, n, ess)) and len(stepped) < len(program):
        program = stepped
    for listed in _listed(truth_table, n, ess, len(program)):
        # Its first gap is one token, which a narrower width would split.
        token = max(map(len, re.findall(_FALSE_COMMAND, listed)))
        if len(listed) < len(program) and (width is None or token <= width):
            program = listed
    folded = _symmetric(truth_table, n, ess)
    if folded is None or len(folded) >= len(program):
        return program if width is None else wrap_program(program, "false", width)
    if width is None:
        return folded
    # A fold's literal is one token: narrower than it, the stored build wraps.
    wrapped = wrap_program(folded, "false", width)
    if max(map(len, wrapped.splitlines())) <= width:
        return wrapped
    return wrap_program(program, "false", width)


def _walk(found: Machine) -> str:
    """Walk a state machine's table left on the stack, one loop to the input's end.

    A state is the depth of its move on 0, with its answer above and its move on 1
    below, so adding the bit read picks the move, and the end of input's ``-1`` the
    answer.  ``~`` makes that ``-1`` the loop's only false flag.
    """
    tables = []
    for numbered in (found, *numberings(found)):
        entries = [
            entry
            for zero, one, answer in zip(*numbered.moves, numbered.answers, strict=True)
            for entry in (int(bool(answer)), 3 * (zero or 0) + 1, 3 * (one or 0) + 1)
        ]
        tables.append(_pushes([3 * numbered.start + 1, *entries]))
    return min(tables, key=len) + "[^$~][1&+O]#+O."


def _stepped(table: str, n: int, ess: list[int]) -> str | None:
    """Walk two numbers' bits in step, the first number packed in a variable.

    Its first bit is the highest, and each pass doubles it.  A character's code
    is its bit and 48, which add up to 48 short of a multiple of the bits'
    range.  A state is the depth of the first of its four moves (:func:`_walk`).
    """
    half = len(ess) // 2
    # The loop reads to the end, so the second number is the last inputs.
    if half < 2 or len(ess) % 2 or ess[half:] != list(range(n - half, n)):
        return None
    if (found := paired(read_at(table, ess, n), 2 * half)) is None:
        return None
    place = f"{1 << half - 2}/" if half > 2 else ""
    loop = f"[^$~][1&+a;$$+a:{place}2&+O]#+O."
    entries = [
        entry
        for *moves, answer in zip(*found.moves, found.answers, strict=True)
        for entry in (int(bool(answer)), *(5 * (to or 0) + 1 for to in moves))
    ]
    return (
        _index(n - half, ess)
        + "48+a:"
        + _pushes([5 * found.start + 1, *entries])
        + loop
    )


def _index(n: int, ess: list[int]) -> str:
    """Read ``n`` characters, the essential ones as digits of a binary number."""
    return "".join(
        _SKIP if i not in ess else "^" if i == ess[0] else "$+^+" for i in range(n)
    )


def _listed(table: str, n: int, ess: list[int], limit: int) -> Iterator[str]:
    """Yield programs that hold only the rows of one answer, or where it changes.

    Gaps lie on the stack above a last one, and the loop takes them off the row's
    index one at a time.  At a listed row the index is 0, and there or at the last
    gap, 0, their product ends the loop.  For changes it ends below 0, each gap
    taken flips the answer, and the last is past any index.  A gap is a character
    or more, so no list has ``limit`` of them.
    """
    # Later products stay below 32 bits.
    if len(ess) > 15:
        return
    rows = read_at(table, ess, n)
    index = _index(n, ess)
    # The characters' codes add this to the index.
    base = _ASCII_ZERO * (len(rows) - 1)
    for answer, shown in (("1", "0=_."), ("0", "0=1+.")):
        if rows.count(answer) >= limit:
            continue
        listed = [row for row, bit in enumerate(rows) if bit == answer]
        first, shift = base + listed[0], ""
        if _low_zeros(first) + _most_low_zeros(base, base + len(rows)) >= 32:
            # The first product could be 0 modulo 2**32: index from 1 instead.
            first, shift = listed[0] + 1, f"{base - 1}-"
        gaps = [first, *(after - row for row, after in pairwise(listed)), 0]
        yield f"{_pushes(gaps)}{index}{shift}[$2O*][\\-]#{shown}"
    if rows.count("01") + rows.count("10") >= limit:
        return
    changes = [row for row in range(1, len(rows)) if rows[row] != rows[row - 1]]
    gaps = [base + changes[0], *(after - row for row, after in pairwise(changes))]
    start = "1_" if rows[0] == "0" else "0"
    pushed = _pushes([*gaps, len(rows)])
    yield f"{start}b:{pushed}{index}[$1_>][\\-b;~b:]#b;_."


def _low_zeros(value: int) -> int:
    """Return how many low bits of a positive ``value`` are 0."""
    return (value & -value).bit_length() - 1


def _most_low_zeros(start: int, stop: int) -> int:
    """Return the most low zero bits of a number from ``start`` to ``stop - 1``."""
    zeros = 0
    while (stop - 1) >> zeros + 1 << zeros + 1 >= start:
        zeros += 1
    return zeros


def _pushes(entries: list[int]) -> str:
    """Push ``entries``, the first on top, a repeated one by ``$``.

    One that is a printable character's code is that character quoted.
    """
    text = ""
    last = None
    number = False
    for entry in reversed(entries):
        if entry == last:
            text += "$"
            number = False
        elif 32 < entry < 127:
            text += f"'{chr(entry)}"
            number = False
        else:
            text += f" {entry}" if number else str(entry)
            number = True
        last = entry
    return text


def _split(chain: tuple[str, ...]) -> str | None:
    """Leave each table's answer on the stack, where the next reads first.

    Only a build that stores every input before its formula can take the bit,
    so a later table has no diagram or fold, and none passes the alphabet.
    """
    parts: list[str] = []
    for at, table in enumerate(chain):
        n = len(table).bit_length() - 1
        found, ess = _stored(table, n)
        if not at and (folded := _symmetric(table, n, ess)):
            found.append(folded)
        if not found:
            return None
        best = min(found, key=len)
        if at < len(chain) - 1:
            best = best.removesuffix(".")
        # A later table always reads the bit: ``^1&a:`` leaves ``a:``.
        parts.append(best[3:] if at else best)
    return "".join(parts)


def _stored(table: str, n: int) -> tuple[list[str], list[int]]:
    """Return the formula and lookup builds, and the essential inputs."""
    ess = essential_inputs(table, n)
    if not ess or ess[-1] >= len(ascii_lowercase):
        return [], ess
    projected = read_at(table, ess, n)
    built = [_expression(projected, n, ess, flip_out=flip) for flip in (False, True)]
    return [*built, _lookup(projected, n, ess)], ess


def _symmetric(truth_table: str, n: int, ess: list[int]) -> str | None:
    """Return the byte fold of a table symmetric in its essential inputs.

    No input is stored, so the alphabet does not bound it.  ``&`` and ``|``
    keep the bytes' low bit; ``+`` leaves ``48 m`` plus the count of ones,
    compared against a threshold, masked for parity, or, for any other
    profile, picking one of the ``m + 1`` answers pushed first (``O``).
    Threshold 2 at n=8: 147 -> 22 chars.
    """
    m = len(ess)
    profile = symmetric_outputs(read_at(truth_table, ess, n), m)
    if profile is None:
        lookups = signed_sums(input_weights(truth_table, n, essential=ess))
        return min(map(_picked, lookups), key=len, default=None)

    def fold(op: str) -> str:
        reads = ("^" + op * (i != ess[0]) if i in ess else _SKIP for i in range(n))
        return "".join(reads)

    base = _ASCII_ZERO * m
    low = profile[0]
    step = profile.rfind(low) + 1  # the least count answering the other way
    if profile == low * step + profile[-1] * (m + 1 - step):
        # a threshold when low is 0, else its complement
        if step == m:
            return fold("&") + ("1&." if low == "0" else "~1&.")
        if step == 1:
            return fold("|") + ("1&." if low == "0" else "~1&.")
        test = f"{base + step - 1}>" if low == "0" else f"{base + step}\\>"
        return fold("+") + test + "1&."
    if profile == ((low + profile[1]) * m)[: m + 1]:
        return fold("+") + ("1&." if low == "0" else "~1&.")
    return " ".join(reversed(profile)) + fold("+") + f"{base}-O."


def _picked(lookup: SignedSum) -> str:
    """Pick an answer by the weighted sum; the bytes' 48s leave with the weights'."""
    reads, seen = [], False
    for weight in lookup.weights:
        scale = f"{abs(weight)}*" if abs(weight) > 1 else ""
        add = "+" * seen if weight > 0 else "-" if seen else "_"
        reads.append(f"^{scale}{add}" if weight else _SKIP)
        seen = seen or bool(weight)
    base = _ASCII_ZERO * sum(lookup.weights) + lookup.low
    shift = f"{abs(base)}{'-' if base > 0 else '+'}" if base else ""
    return " ".join(reversed(lookup.outputs)) + "".join(reads) + f"{shift}O."


def _complement(table: str) -> str:
    return table.translate(str.maketrans("01", "10"))


def _expression(
    projected: str,
    n: int,
    ess: list[int],
    *,
    flip_out: bool = False,
) -> str:
    """Return the expression-form build: stored inputs, a formula, a print.

    Each essential input is read, bit-extracted and stored
    (``^1&x:``, 5 chars); each remaining input is drained (``^%``,
    2 chars).  The body is a Boolean formula over the stored bits,
    split in the order of ``ess``, the inputs ``projected`` is read in. Equal
    halves drop the input. A constant half gives a literal, AND or OR, and
    complementary nonconstant halves use xor (``+1&``). Other pairs take
    ``A x;[%B]?``. Variable letters are the inputs' own positions. The xor
    masks with a literal so it also works when variable references are string
    keys.

    Each combine leaves a bit because reads store bits, and the conditional
    selects between two bit-valued bodies. ``flip_out`` builds the complement
    and normalizes the low bit after applying ``~``.
    """
    sub = _complement(projected) if flip_out else projected
    letters = {pos: chr(ord("a") + pos) for pos in ess}

    formula = _OrderedExpression(letters)
    # An ignored read stays on the stack: every used bit is in a variable and
    # nothing after the prologue reaches below what it pushes itself.
    prologue = "".join(f"^1&{letters[i]}:" if i in letters else "^" for i in range(n))
    suffix = "~1&." if flip_out else "."
    budget = (
        (9 * (1 << n)) // 2 + 5 * n - 7 - len(prologue) - len(suffix)
        if n >= 3
        else None
    )
    return prologue + formula.text(sub, tuple(ess), budget=budget) + suffix


_ExpressionKey = tuple[str, tuple[int, ...]]


def _formula_commands(
    nodes: dict[_ExpressionKey, tuple[str | _ExpressionKey, ...]],
    order: list[_ExpressionKey],
    names: dict[_ExpressionKey, str],
    root: _ExpressionKey,
) -> int:
    """A path-independent execution upper bound, including definition setup."""
    costs: dict[_ExpressionKey, int] = {}
    for key in order:
        costs[key] = sum(
            len(part) - part.count("]")
            if isinstance(part, str)
            else costs[part] + (3 if part in names else 0)
            for part in nodes[key]
        )
    return costs[root] + 3 * len(names)


class _OrderedExpression:
    """One projected table's input-order Shannon decomposition."""

    def __init__(self, letters: dict[int, str]) -> None:
        self._letters = letters

    def _parts(
        self, table: str, positions: tuple[int, ...]
    ) -> tuple[str | _ExpressionKey, ...]:
        """Split on the first input and derive the combine from the two halves."""
        if table.count(table[0]) == len(table):
            return (table[0],)
        half = len(table) // 2
        a, b = table[:half], table[half:]
        rest = positions[1:]
        ka, kb = (a, rest), (b, rest)
        if a == b:
            return (ka,)
        fetch = self._letters[positions[0]] + ";"
        invert = "1" + fetch + "-"
        a_constant = a.count(a[0]) == half
        b_constant = b.count(b[0]) == half
        if a_constant and b_constant:
            return (fetch if a[0] == "0" else invert,)
        if a_constant:
            return (kb, fetch + "&" if a[0] == "0" else invert + "|")
        if b_constant:
            return (ka, fetch + "|" if b[0] == "1" else invert + "&")
        if b == _complement(a):
            return (ka, fetch + "+1&")
        return (ka, fetch + "[%", kb, "]?")

    def text(
        self, table: str, positions: tuple[int, ...], *, budget: int | None = None
    ) -> str:
        """Render the chosen formula, extracting identical residual subtrees.

        Keys retain ordered input positions; equal text alone is not a sharing
        test. A command budget preserves the inherited execution cap. Each
        accepted store needs one linear reprice, at most 26 times.
        """
        nodes: dict[_ExpressionKey, tuple[str | _ExpressionKey, ...]] = {}

        def plan(table: str, positions: tuple[int, ...]) -> _ExpressionKey:
            key = (table, positions)
            if key in nodes:
                return key
            parts = self._parts(table, positions)
            for part in parts:
                if not isinstance(part, str):
                    plan(*part)
            nodes[key] = parts
            return key

        root = plan(table, positions)
        order = sorted(nodes, key=lambda key: len(key[1]))
        names: dict[_ExpressionKey, str] = {}
        free = iter(c for c in ascii_lowercase if c not in self._letters.values())

        def lengths() -> dict[_ExpressionKey, int]:
            sizes: dict[_ExpressionKey, int] = {}
            for key in order:
                sizes[key] = sum(
                    len(part)
                    if isinstance(part, str)
                    else 3
                    if part in names
                    else sizes[part]
                    for part in nodes[key]
                )
            return sizes

        def uses() -> dict[_ExpressionKey, int]:
            counts = {root: 1}
            for key in reversed(order):
                factor = 1 if key in names else counts.get(key, 0)
                for part in nodes[key]:
                    if not isinstance(part, str):
                        counts[part] = counts.get(part, 0) + factor
            return counts

        # Exact residual sharing is canonical; the runtime guard preserves
        # the original cap ([ablations.formula_subtree_sharing_trick_20261102]).
        sizes, counts = lengths(), uses()
        runtime_counts = dict(counts)
        runtime = _formula_commands(nodes, order, names, root)
        for key in order:
            count = counts.get(key, 0)
            if count * sizes[key] <= 3 * count + sizes[key] + 4:
                continue
            extra = 3 * (runtime_counts[key] + 1)
            if budget is not None and runtime + extra > budget:
                continue
            letter = next(free, None)
            if letter is None:
                break
            names[key] = letter
            runtime += extra
            sizes, counts = lengths(), uses()
        output: list[str] = []

        def emit(key: _ExpressionKey) -> None:
            for part in nodes[key]:
                if isinstance(part, str):
                    output.append(part)
                elif part in names:
                    output.append(names[part] + ";!")
                else:
                    emit(part)

        for key in names:
            output.append("[")
            emit(key)
            output.append("]" + names[key] + ":")
        emit(root)
        return "".join(output)


#: Most inputs whose chunks are pushed side by side, so a run pushes at most
#: sixteen a level and the steps stay O(n).
_PICKED = 4


def _lookup(sub: str, n: int, ess: list[int]) -> str:
    """Select a signed 32-bit chunk and multiply its selected bit into the sign.

    The chunks of up to :data:`_PICKED` inputs sit side by side, one separator
    each, and ``O`` picks by those bits; inputs above them push further groups
    on top, so nothing is dropped.  Stored inputs restrict this route to the
    same alphabet as the formula.  The five-factor product wraps only at its
    exact 2**31 endpoint.
    """
    letters = {pos: ascii_lowercase[pos] for pos in ess}
    low = min(len(ess), 5)
    size = 1 << low

    def literal(bits: str) -> str:
        value = int(bits.ljust(32, "0"), 2)
        return str((~value) & 0xFFFFFFFF) + "~" if value >> 31 else str(value)

    chunks = [literal(sub[i : i + size]) for i in range(0, len(sub), size)]
    ids = subtree_ids(sub)
    high = [letters[pos] for pos in ess[: len(ess) - low]]
    selections = [
        _selection(chunks, ids, high, picked)
        for picked in range(min(_PICKED, len(high)) + 1)
    ]
    # As in the formula prologue: ``O`` picks from the top, so leftover
    # ignored reads below the chunks are never reached.
    parts = ["^1&" + letters[i] + ":" if i in letters else "^" for i in range(n)]
    parts.append(min(selections, key=len))
    for j, pos in enumerate(ess[-low:]):
        weight = 1 << (low - 1 - j)
        parts.append(letters[pos] + ";" + str((1 << weight) - 1) + "*1+*")
    return "".join(parts) + "0\\>1&."


def _selection(
    chunks: list[str],
    ids: Sequence[Sequence[int]],
    high: list[str],
    picked: int,
) -> str:
    """Return the code leaving the chunk ``high`` names, ``picked`` bits by ``O``."""
    depth = len(high) - picked
    selected: list[str] = []

    def select(level: int, index: int) -> None:
        if level == depth:
            # The last pushed is on top, so a group's first chunk goes last.
            group = chunks[index << picked : index + 1 << picked][::-1]
            for chunk, below in zip(group, ["~", *group], strict=False):
                selected.append(chunk if below[-1] == "~" else " " + chunk)
            return
        zero, one = ids[level + 1][2 * index : 2 * index + 2]
        select(level + 1, 2 * index)
        if zero == one:
            return
        selected.append(high[level] + ";[")
        select(level + 1, 2 * index + 1)
        selected.append("]?")

    select(0, 0)
    for rank, letter in enumerate(high[depth:]):
        selected.append("2*" + letter + ";+" if rank else letter + ";")
    return "".join(selected) + "O" * bool(picked)


def _balance(default: str) -> str:
    """Compare the default with its balanced token fit."""
    tokens = re.findall(_FALSE_COMMAND, default)
    width = balanced_token_width(tokens, minimum=2)
    return min(default, _join_tokens(tokens, width, ""), key=balance_score)


def false_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return false(request.table, request.width)


def false_balance_request(request: BalanceRequest) -> Program:
    """Lay out source through the declared balance request interface."""
    return _balance(request.text_source())
