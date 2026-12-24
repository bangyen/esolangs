"""Forbin Boolean program generator with literal or suffix-mask arguments.

A single multi-assignment reads the low bit of every input byte. A prefix
branch selects a block and each middle bit halves the register window.
Any input may fill any register, so the levels take the best of up to four
input orders (:func:`folding_orders`; n=12 parity of a & b: 3,327 -> 1,089
chars).
From six inputs the last bits can first compute each distinct suffix mask
once, so one argument supplies several rows.  A table symmetric in its
essential inputs passes its answers by count to a register that slides
one place per set input (:func:`_counted`); inputs that interchange only
within classes slide by a shared weight.  Where the leading inputs leave only
two tables, a function returns which and a second tree reads that bit first
(:func:`_split`).  A table that few states answer (:mod:`esolangs.generation.machine`)
reads an input and steps the state in a loop (:func:`_walk`; n=12 two adjacent
ones: 950 -> 191 chars), and one of two halves holds the first in a queue or a
stack (:func:`_paired_walks`; n=12 palindromes: 3,103 -> 430).  A table
symmetric in every input counts in a loop too (:func:`_looped_count`; n=12
majority: 575 -> 181).

Size:
    O(T) characters;
    n=8 constant zero: 80 chars; n=10 random 1847: 1,330 chars,
    n=12 random 1847: 3,405 chars.

Decisions:
    Constants drain bytes through one function once its cost amortizes;
    the return value is discarded ([ablations.constant_reader_20261102]).

    Sharing a repeated block or subtree: tables tiled from two random
    128-entry blocks shrink, random tables are unchanged
    ([ablations.subtree_sharing]).  Names go out in order of first use
    ([ablations.name_ordering]); the balanced spelling is the only candidate
    ([ablations.balance_race]).  The block width is raced per table
    ([ablations.block_width_race]); the balanced spelling takes the same race.
    The balanced spelling keeps a space only between two word tokens
    ([ablations.balance_word_spaces]).
"""

import re
from collections import Counter
from collections.abc import Callable, Iterator, Sequence
from itertools import count, islice, pairwise, tee
from string import ascii_letters
from typing import NamedTuple

from esolangs.generation.decision import folding_orders
from esolangs.generation.grid import grid_width
from esolangs.generation.helpers import (
    _ASCII_ZERO,
    _validate_truth_table,
    constant_span_test,
    short_name,
    subtree_ids,
)
from esolangs.generation.lookup import symmetric_outputs
from esolangs.generation.machine import Machine, machine
from esolangs.generation.projection import (
    WeightedLookup,
    input_weights,
    read_at,
    signed_sums,
    split_tables,
)
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.token_balance import balanced_token_width
from esolangs.generation.wrap import _join_tokens, wrap_space_delimited
from esolangs.runtime._program import Program

_FORBIN_ALPHABET = ascii_letters
_FORBIN_RESERVED = {"for", "in", "main", "out", "return"}


#: Inputs the shift register answers, raced by length per table.  A block
#: costs two characters an entry against a tree leaf's twenty-odd, but the
#: register's prologue doubles per bit and a narrow block lets distinct
#: subtrees repeat: random tables prefer 5 at n<=9 and 7 from n=12, structured
#: ones 3-5 at every n.  Seven stays the widest -- at eight the block outgrows
#: the whole table at ``n = 7``, a rung ``tests/proofs/deep/linearity.py``
#: fits a line through ([ablations.block_width_race]).
_BLOCK_WIDTHS = (3, 4, 5, 6, 7)


def _forbin_names() -> Iterator[str]:
    """Yield shortest non-keyword identifiers without restarting enumeration."""
    for candidate in count():
        name = short_name(candidate, _FORBIN_ALPHABET)
        if name not in _FORBIN_RESERVED:
            yield name


class _Names:
    """The identifiers one program uses, shortest first in order of use."""

    def __init__(
        self,
        n: int,
        block: int,
        names: Iterator[str] | None = None,
        bits: Sequence[str] | None = None,
    ) -> None:
        """Take from ``names``; ``bits`` already named need no scratch name."""
        self._names = _forbin_names() if names is None else names

        def take(size: int) -> list[str]:
            return list(islice(self._names, size))

        # Names go out in the order the program first uses them
        # ([ablations.name_ordering]).
        self.junk = next(self._names) if bits is None else ""
        self.bits = take(n) if bits is None else list(bits)
        (self.table,) = take(1)
        self.cells = take(block)
        self.zero, self.one = take(2)

    def fresh(self) -> str:
        """Return a name no other part of the program uses."""
        return next(self._names)


def _byte(bit: int) -> str:
    """Return an ``out`` argument list printing the digit ``bit``."""
    return ",".join(format(_ASCII_ZERO + bit, "08b"))


def forbin(truth_table: str, width: int | None = None) -> str:
    """Build a Forbin program computing the given truth table.

    A supplied width keeps early returns when they fit; otherwise it uses
    disjoint guards and grammar-token wrapping, with a four-column floor
    for ``main``.
    The shortest fitting mask lookup or literal block layout is kept
    ([ablations.block_width_race]).

    ``truth_table`` is a binary string of length ``2**n`` indexed by the
    inputs (most significant first); the table length implies ``n``.
    """
    n = _validate_truth_table(truth_table)
    if truth_table.count(truth_table[0]) == len(truth_table):
        # [ablations.constant_table_audit_20261101]: no printer closure.
        # The fixed helper amortizes from two bytes; its result is discarded.
        if n >= 2:
            reads = "r{a,a,a,a,a,a,a,a=(in 0)}" + ",".join(["a"] * n) + "=(r 0);"
        else:
            reads = ",".join(["a"] * (8 * n)) + "=(in 0);"
        program = "main{" + reads + f"return(out {_byte(int(truth_table[0]))})" + "}"
        if width is None or grid_width(program) <= width:
            return program
        # The default needs return to keep its two-step bound; narrow out falls off.
        narrow = program.replace("return(out ", "out ").removesuffix(")}") + ";}"
        return _wrapped(narrow, width)
    weights, table = input_weights(truth_table, n)
    retained = len(table).bit_length() - 1
    widths = dict.fromkeys(min(retained, bits) for bits in _BLOCK_WIDTHS)
    splits = [
        (_reweighted(weights, order), read_at(table, order, retained))
        for order in folding_orders(table)
    ]
    literal = min(
        (_build_projected(*split, width, bits) for split in splits for bits in widths),
        key=len,
    )
    counts = symmetric_outputs(table, retained)
    if counts is not None:
        unit = [int(weight > 0) for weight in weights]
        literal = min(literal, _counted(unit, counts, width), key=len)
    else:
        for summed in signed_sums(WeightedLookup(tuple(weights), table)):
            counted = _counted(summed.weights, summed.outputs, width)
            literal = min(literal, counted, key=len)
    for m, bit, rest in split_tables(truth_table, n):
        split = _split(bit, m, rest, n)
        if len(split) < len(literal) and (width is None or grid_width(split) <= width):
            literal = split
    looped = [*_paired_walks(truth_table, n)]
    if (found := machine(truth_table)) is not None:
        looped.append(_walk(found, n))
    if (ones := symmetric_outputs(truth_table, n)) is not None:
        looped.append(_looped_count(ones, n))
    if width is not None:
        # ``return`` does not fit the four columns that ``main`` does.
        wrapped = [p if grid_width(p) <= width else _wrapped(p, width) for p in looped]
        looped = [p for p in wrapped if grid_width(p) <= max(width, 4)]
    literal = min([literal, *looped], key=len)
    suffix = mask_inputs(n)
    # Each mask argument needs a token and a delimiter even when every name fits
    # in one letter. Sparse, shared trees can already beat that minimum.
    if n >= 6 and retained >= suffix and 2 * (len(table) >> suffix) < len(literal):
        packed = [_mask_program(*split, suffix) for split in splits]
        fitting = [p for p in packed if width is None or grid_width(p) <= width]
        return min([literal, *fitting], key=len)
    return literal


def _reweighted(weights: Sequence[int], order: Sequence[int]) -> list[int]:
    """Return the weights that make level k of the tree test input ``order[k]``."""
    used = [i for i, weight in enumerate(weights) if weight]
    ordered = [0] * len(weights)
    for level, rank in enumerate(order):
        ordered[used[rank]] = 1 << (len(order) - 1 - level)
    return ordered


def _ranked(weights: Sequence[int], junk: str, bits: Sequence[str]) -> list[str]:
    """Return each input's register: the heaviest takes the first of ``bits``."""
    heaviest = sorted(filter(None, weights), reverse=True)
    register = dict(zip(heaviest, bits, strict=True))
    return [register.get(weight, junk) for weight in weights]


def _times(passes: int) -> str:
    """Return the head of a loop of ``passes`` passes; a ``*`` is 0, then 1."""
    return f"for _:({','.join('*' * (passes // 2) + '0' * (passes % 2))})"


def _looped_count(counts: str, n: int) -> str:
    """Return the program sliding the answers a place a set input, in a loop.

    ``counts`` is the answer by ones in all ``n`` inputs.  Alternating ones
    are a single bit flipped.
    """
    names = _forbin_names()
    junk, bit, *cells = islice(names, 2 + len(counts))
    if all(left != right for left, right in pairwise(counts)):
        cells, counts = cells[:1], counts[:1]
        step = f"{cells[0]}=!{cells[0]}"
    else:
        step = f"{','.join(cells[:-1])}={','.join(cells[1:])}"
    return (
        f"main{{{','.join(cells)}={','.join(counts)};"
        f"{_times(n)}{{{_reads([bit], junk)}for _:1..{bit}{{{step}}}}}"
        f"out 0,0,1,1,0,0,0,{cells[0]};}}"
    )


class _States(NamedTuple):
    """A machine's state in ``cells``, its first bit the answer."""

    cells: list[str]
    start: str
    #: The statements stepping the state by the input named to :func:`_states`.
    step: str


def _states(found: Machine, x: str, names: Iterator[str]) -> _States:
    """Return a machine's state and its step, which branches on ``x`` and the state.

    A leaf returns, so the step is a function's body.
    """
    ranked: Counter[bool] = Counter()
    ranks = []
    for answer in map(bool, found.answers):
        ranks.append((answer, ranked[answer]))
        ranked[answer] += 1
    cells = list(islice(names, 1 + (max(ranked.values()) - 1).bit_length()))
    code = [
        (str(int(answer)), *format(rank, f"0{len(cells)}b")[1:])
        for answer, rank in ranks
    ]
    tested = [x, *cells]
    rows: dict[tuple[str, ...], tuple[str, ...]] = {
        (str(bit), *code[state]): code[to]
        for bit, row in enumerate(found.moves)
        for state, to in enumerate(row)
        if to is not None
    }

    def branch(prefix: tuple[str, ...]) -> str:
        under = {k: v for k, v in rows.items() if k[: len(prefix)] == prefix}
        if all(v == k[1:] for k, v in under.items()):
            return "return 0;"
        if len(targets := set(under.values())) == 1:
            return f"{','.join(cells)}={','.join(targets.pop())};return 0;"
        one, zero = (
            branch((*prefix, bit))
            if any(k[: len(prefix) + 1] == (*prefix, bit) for k in under)
            else None
            for bit in "10"
        )
        if one is None or zero is None or one == zero:
            return one or zero or ""
        return f"for _:1..{tested[len(prefix)]}{{{one}}}{zero}"

    step = branch(()).removesuffix("return 0;")
    return _States(cells, ",".join(code[found.start]), step)


def _walk(found: Machine, n: int) -> str:
    """Return the program reading an input and stepping a state, in a loop."""
    names = _forbin_names()
    junk, x, function = islice(names, 3)
    cells, start, step = _states(found, x, names)
    return (
        f"main{{{','.join(cells)}={start};"
        f"{function}{{{_reads([x], junk)}{step}}}{_times(n)}{{{function};}}"
        f"out 0,0,1,1,0,0,0,{cells[0]};}}"
    )


def _paired_walks(truth_table: str, n: int) -> Iterator[str]:
    """Yield the walks taking a bit of either half a pass.

    The first half waits in a queue, or in a stack for a table that pairs the
    first input with the last.
    """
    half = n // 2
    if n % 2 or half < 2:
        return
    for stack in (False, True):
        first = range(half)[::-1] if stack else range(half)
        order = [i for pair in zip(first, range(half, n), strict=True) for i in pair]
        if (found := machine(read_at(truth_table, order, n))) is None:
            continue
        names = _forbin_names()
        junk, *held = islice(names, 1 + half)
        x, function, late = islice(names, 3)
        cells, start, step = _states(found, x, names)
        yield (
            f"main{{{_reads(held[::-1] if stack else held, junk)}"
            f"{','.join(cells)}={start};{function} {x}{{{step}}}"
            f"{_times(half)}{{{_reads([late], junk)}{function} {held[0]};"
            f"{function} {late};{','.join(held[:-1])}={','.join(held[1:])}}}"
            f"out 0,0,1,1,0,0,0,{cells[0]};}}"
        )


def _split(bit: str, m: int, rest: str, n: int) -> str:
    """Return the program whose second tree takes the first's answer.

    The first is a function, so its early returns leave only it.  The second
    table reads the bit, then the inputs after ``m``.
    """
    outer, inner = input_weights(bit, m), input_weights(rest, n - m + 1)
    weights = [*outer.weights, *inner.weights[1:]]
    names = _forbin_names()
    junk = next(names)
    inputs = [next(names) if weight else junk for weight in weights]
    reads = _reads(inputs, junk)
    function, answer = next(names), next(names)
    first = [
        name for name, weight in zip(inputs, outer.weights, strict=False) if weight
    ]
    later = [
        name for name, weight in zip(inputs[m:], weights[m:], strict=True) if weight
    ]
    lead = _stage(outer.table, first, names, returns=True)
    last = _stage(inner.table, [answer, *later], names, returns=False)
    lines = ["main{", reads, f"{function}{{", *lead.body, "}"]
    lines += [f"{answer}=({function} 0);", *last.body, "}", *last.printers]
    return "\n".join(lines)


class _Stage(NamedTuple):
    """One tree's lines in ``main`` and the printers it calls outside it."""

    body: list[str]
    printers: list[str]


def _stage(
    table: str, bits: Sequence[str], names: Iterator[str], *, returns: bool
) -> _Stage:
    """Return the shortest tree over ``bits``, returning its bit or printing it.

    Block widths race on copies of the name stream; the winner's names are
    then taken from ``names``.
    """
    n = len(bits)

    def build(width: int, source: Iterator[str]) -> _Stage:
        low = min(n, width)
        taken = _Names(n, 1 << low, source, bits)
        used: set[str] = set()
        defs, tree = _tree(table, n, n - low, taken, used, returns=returns)
        register = _register(
            taken.table, taken.cells, taken.bits[n - low :], returns=returns
        )
        printers = [
            f"{name}{{out {_byte(digit)};}}"
            for digit, name in ((0, taken.zero), (1, taken.one))
            if name in used
        ]
        return _Stage([register, *defs, *tree], printers)

    def size(width: int) -> int:
        nonlocal names
        names, trial = tee(names)
        found = build(width, trial)
        return len("".join([*found.body, *found.printers]))

    widths = dict.fromkeys(min(n, width) for width in _BLOCK_WIDTHS)
    return build(min(widths, key=size), names)


def _build_projected(
    weights: Sequence[int], table: str, width: int | None, bits: int
) -> str:
    """Build one register size, reusing the projection across the race."""
    if width is not None:
        natural = _build_projected(weights, table, None, bits)
        if grid_width(natural) <= width:
            return natural
    # Ignored inputs are read into scratch; only retained bits enter the tree.
    n = len(table).bit_length() - 1
    low = min(n, bits)
    high = n - low
    block = 1 << low
    names = _Names(n, block)

    used: set[str] = set()
    defs, tree = _tree(table, n, high, names, used, narrow=width is not None)
    lines = ["main{", _reads(_ranked(weights, names.junk, names.bits), names.junk)]
    # The projected suffix inputs are essential, so some leaf paints a block.
    # Its register reads main's bits and must be nested for lexical scope.
    lines.append(_register(names.table, names.cells, names.bits[high:n]))
    lines += [*defs, *tree, "}"]
    for bit, name in ((0, names.zero), (1, names.one)):
        if name in used:
            lines.append(f"{name}{{out {_byte(bit)};}}")
    program = "\n".join(lines)
    if width is None:
        return program
    return _wrapped(program, width)


def _counted(weights: Sequence[int], counts: str, width: int | None) -> str:
    """Return the program sliding the answers a weight a set input.

    A negative weight slides on a clear one, its range ``bit..0``.
    """
    kept = [weight for weight in weights if weight]
    names = _forbin_names()
    junk = next(names)
    bits = list(islice(names, len(kept)))
    kept_bits = iter(bits)
    table = next(names)
    cells = list(islice(names, len(counts)))
    body = []
    left = len(counts) - 1
    for bit, signed in zip(bits, kept, strict=True):
        weight, span = abs(signed), f"1..{bit}" if signed > 0 else f"{bit}..0"
        left -= weight
        targets = ",".join(cells[: left + 1])
        sources = ",".join(cells[weight : weight + left + 1])
        body.append(f"for _:{span}{{{targets}={sources}}}")
    body.append(f"out 0,0,1,1,0,0,0,{cells[0]};")
    head = [
        "main{",
        _reads([next(kept_bits) if weight else junk for weight in weights], junk),
        f"{table} {','.join(cells)}{{{''.join(body)}}}",
    ]
    arguments = _arguments(counts)
    natural = "\n".join([*head, f"return({table}", f"{arguments})", "}"])
    if width is None or grid_width(natural) <= width:
        return natural
    return _wrapped("\n".join([*head, f"{table} {arguments};", "}"]), width)


def _arguments(values: Sequence[str]) -> str:
    """Join call arguments, leaving off trailing zeros.

    "Unpassed parameters are set to 0"; a call still passes one argument.
    """
    values = list(values)
    while len(values) > 1 and values[-1] == "0":
        values.pop()
    return ",".join(values)


def _wrapped(program: str, width: int) -> str:
    """Wrap grammar tokens, preserving identifiers and range punctuation."""
    tokens = re.findall(r"[A-Za-z_][A-Za-z_0-9]*|\.\.|[^\s]", program)
    return wrap_space_delimited(" ".join(tokens), width)


def _reads(registers: Sequence[str], junk: str) -> str:
    """Return the one assignment that reads every input's low bit.

    An ignored input's register is the scratch name.
    ``in`` reads one bit, most significant first, so each input byte is 8
    reads and only the last (the LSB, which tells ``'0'`` from ``'1'``) is
    kept.  A single right-hand side is re-evaluated once per target, so
    ``a,a,a,a,a,a,a,b=(in 0)`` drops seven bits into a scratch name.
    """
    targets = [name for register in registers for name in [junk] * 7 + [register]]
    return f"{','.join(targets)}=(in 0);"


def _tree(
    truth_table: str,
    n: int,
    high: int,
    names: _Names,
    used: set[str],
    *,
    narrow: bool = False,
    returns: bool = False,
) -> tuple[list[str], list[str]]:
    """Return the shared functions and the block-selecting branch tree.

    A subtree repeated at its level becomes one function, called from each
    place; the functions nest in ``main``, which holds the input bits.  The
    high inputs pick the block with a range-loop if (``for _:1..b`` runs
    once when ``b`` is 1, not at all when 0; every leaf returns), and a
    constant span collapses to a call to one of the two printers.
    """
    builder = _TreeBuilder(truth_table, n, high, names, used, narrow=narrow)
    builder.returns = returns
    return builder.build()


class _TreeBuilder:
    """Build one branch tree, holding the state its steps share.

    The repeat tally, the shared-function map, the definitions emitted
    so far and the caller's ``used`` set are read and mutated by the
    tally, the emitter and the branch builder alike, so they live on
    ``self`` instead of in closures over the enclosing function.
    """

    def __init__(
        self,
        truth_table: str,
        n: int,
        high: int,
        names: _Names,
        used: set[str],
        *,
        narrow: bool = False,
    ) -> None:
        self.truth_table = truth_table
        self.n = n
        self.high = high
        self.names = names
        self.used = used
        self.narrow = narrow
        #: A constant leaf returns its bit rather than calling a printer.
        self.returns = False
        self.constant: Callable[[int, int], bool] = constant_span_test(truth_table)
        # A constant table is one entry, which has no levels to name.
        self.ids = subtree_ids(truth_table) if n else []
        self.count: Counter[int] = Counter()
        self.shared: dict[int, str] = {}
        self.defs: list[str] = []

    def _tally(self, level: int, row: int) -> None:
        span = 2 ** (self.n - level)
        if self.constant(row, row + span):
            return
        key = self.ids[level][row // span]
        self.count[key] += 1
        # A repeat's insides are one copy, wherever it ends up.
        if level < self.high and self.count[key] == 1:
            self._tally(level + 1, row)
            self._tally(level + 1, row + span // 2)

    def _call(self, name: str) -> str:
        # The 0 is the wiki's: "something has to be passed to call it".
        return f"{name} 0;" if self.narrow else f"return({name} 0)"

    def _emit(self, level: int, row: int) -> list[str]:
        span = 2 ** (self.n - level)
        if self.constant(row, row + span):
            if self.returns:
                return [f"return {self.truth_table[row]};"]
            name = self.names.one if self.truth_table[row] == "1" else self.names.zero
            self.used.add(name)
            return [self._call(name)]
        key = self.ids[level][row // span]
        if key in self.shared:
            return [self._call(self.shared[key])]
        lines = self._branch(level, row, span)
        if self.count[key] > 1:
            name = self.names.fresh()
            self.shared[key] = name
            self.defs.extend([f"{name}{{", *lines, "}"])
            return [self._call(name)]
        return lines

    def _branch(self, level: int, row: int, span: int) -> list[str]:
        names = self.names
        if level == self.high:
            # The literal block starts on its own line; commas let the
            # wrapper split its digits when the block exceeds the width.
            self.used.add(names.table)
            block = _arguments(self.truth_table[row : row + span])
            if self.narrow:
                return [f"{names.table} {block};"]
            return [f"return({names.table}", f"{block})"]
        lower = self._emit(level + 1, row)
        if self.narrow:
            # Both guards run at most once, so a leaf needs no early return.
            lower = [f"for _:1..!{names.bits[level]}{{", *lower, "}"]
        return [
            f"for _:1..{names.bits[level]}{{",
            *self._emit(level + 1, row + span // 2),
            "}",
            *lower,
        ]

    def build(self) -> tuple[list[str], list[str]]:
        """Tally the repeats, then emit the tree from its root."""
        self._tally(0, 0)
        return self.defs, self._emit(0, 0)


def _register(
    table: str, cells: Sequence[str], bits: Sequence[str], *, returns: bool = False
) -> str:
    """Return the ``table`` function: a shift register over one block.

    For each low input in turn, one multi-assignment slides the upper half
    of the live window over the lower half when the bit is 1, so the first
    parameter ends up holding the addressed entry, which is printed.
    """
    body: list[str] = []
    live = len(cells)
    for bit in bits:
        half = live // 2
        slide = f"{','.join(cells[:half])}={','.join(cells[half:live])}"
        body.append(f"for _:1..{bit}{{{slide}}}")
        live = half
    done = f"return {cells[0]};" if returns else f"out 0,0,1,1,0,0,0,{cells[0]};"
    body.append(done)
    return f"{table} {','.join(cells)}{{{''.join(body)}}}"


def mask_inputs(n: int) -> int:
    """Largest k <= 6 with 2^k + 2k <= n, at least 2: at most 64 suffix rows.

    Never above the worst-case price of the old k = bl(n)-2 at n=6..1024, and
    within 5.9% of its argmin (n=23); random tables at n=14..19 agree
    (n=15: 19,405 -> 16,481 chars).
    """
    k = 2
    while k < 6 and (1 << (k + 1)) + 2 * (k + 1) <= n:
        k += 1
    return k


def _mask_program(weights: Sequence[int], table: str, suffix: int) -> str:
    """Pass the value of a suffix mask in place of its individual table rows."""
    width = 1 << suffix
    values = [int(table[row : row + width], 2) for row in range(0, len(table), width)]
    needed = set(values)
    layers = []
    for depth in range(suffix, 1, -1):
        radix = 1 << (1 << (depth - 1))
        pairs = {value: divmod(value, radix) for value in needed}
        layers.append(pairs)
        needed = {child for pair in pairs.values() for child in pair}

    names = _forbin_names()
    junk, register = next(names), next(names)
    tail = list(islice(names, suffix))
    opposite = next(names)
    setup = [f"{opposite}=!{tail[-1]};"]
    references = {0: "0", 1: tail[-1], 2: opposite, 3: "1"}
    for depth, pairs in enumerate(reversed(layers), 2):
        active = []
        parents = {}
        for value, (zero, one) in sorted(pairs.items()):
            if zero == one:
                parents[value] = references[zero]
            else:
                name = next(names)
                parents[value] = name
                active.append((name, references[zero], references[one]))
        # Never empty: equal halves throughout would be an ignored input,
        # and the table is projected onto the essential ones.
        targets, zeros, ones = (
            ",".join(column) for column in zip(*active, strict=True)
        )
        setup.append(f"{targets}={zeros};")
        setup.append(f"for _:1..{tail[-depth]}{{{targets}={ones}}}")
        references = parents

    remaining = len(values).bit_length() - 1
    high = remaining // 2
    prefix = list(islice(names, remaining))
    size = 1 << (remaining - high)
    cells = list(islice(names, size))
    lines = [
        "main{",
        _reads(_ranked(weights, junk, [*prefix, *tail]), junk),
        *setup,
        _register(register, cells, prefix[high:]),
    ]

    def branch(depth: int, index: int) -> None:
        if depth == high:
            start = index * size
            arguments = _arguments(
                [references[v] for v in values[start : start + size]]
            )
            lines.append(f"return({register} {arguments})")
            return
        lines.append(f"for _:1..{prefix[depth]}{{")
        branch(depth + 1, 2 * index + 1)
        lines.append("}")
        branch(depth + 1, 2 * index)

    branch(0, 0)
    lines.append("}")
    return "\n".join(lines)


def _is_word(char: str) -> bool:
    """Whether ``char`` can continue an identifier, keyword or number."""
    return char.isalnum() or char == "_"


def _balance(table: str, default: str) -> str:
    """Return the token-balanced disjoint-guard spelling.

    A space stays only between two adjacent word tokens; any other token pair
    is already separated, and a row break separates the rest.
    """
    tokens = forbin(table, 1).split()
    # The space rides on the earlier token: a row's last one is trimmed.
    spaced = [
        token + " " if _is_word(token[-1]) and _is_word(following[0]) else token
        for token, following in zip(tokens, [*tokens[1:], "+"], strict=True)
    ]
    width = balanced_token_width(
        spaced, maximum=grid_width(default) - 1, rstrip_rows=True
    )
    rows = _join_tokens(spaced, width, "").split("\n")
    return "\n".join(row.rstrip() for row in rows)


def forbin_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    if request.width is not None:
        return forbin(request.table, request.width)
    return forbin(request.table)


def forbin_balance_request(request: BalanceRequest) -> Program:
    """Lay out source through the declared balance request interface."""
    return _balance(request.table, request.text_source())
