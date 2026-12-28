"""Forbin Boolean program generator: a tree of loops that run once or never.

One assignment calls a function for the low bit of every input byte.
``for _:1..b`` runs once where ``b`` is 1 and ``for _:b..0`` where it is 0, so
the pair is an if and an else (:func:`_tree`).

From two inputs the last bits can first compute each distinct suffix mask once,
so one item of a list supplies several rows; a loop over the list counts the other
inputs down to the row's item (:func:`_mask_program`), at each suffix width from
2 to 6 (:func:`_suffix_widths`).  A table that few states answer
(:mod:`esolangs.generation.machine`) reads an input and steps the state in a
loop (:func:`_walk`), or steps it inline, one multiple assignment an input value
in binary, thermometer or one-hot cells (:func:`_inline_walk`).  The shortest
program wins.

Size:
    O(T) characters;
    n=8 constant zero: 80 chars; n=10 random 1847: 846 chars,
    n=12 random 1847: 2,420 chars.

Decisions:
    The balanced spelling keeps a space only between two word tokens
    ([ablations.balance_word_spaces]).
"""

import re
from collections import Counter
from collections.abc import Iterator, Sequence
from itertools import count, islice
from string import ascii_letters

from esolangs.generation.grid import grid_width
from esolangs.generation.helpers import (
    _validate_truth_table,
    constant_span_test,
    short_name,
    subtree_ids,
)
from esolangs.generation.machine import Machine, machine
from esolangs.generation.projection import input_weights, readings
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.token_balance import balanced_token_width
from esolangs.generation.wrap import _join_tokens, wrap_space_delimited
from esolangs.runtime._program import Program

_FORBIN_ALPHABET = ascii_letters
_FORBIN_RESERVED = {"for", "in", "main", "out", "return"}


def _forbin_names() -> Iterator[str]:
    """Yield shortest non-keyword identifiers without restarting enumeration."""
    for candidate in count():
        name = short_name(candidate, _FORBIN_ALPHABET)
        if name not in _FORBIN_RESERVED:
            yield name


def forbin(truth_table: str, width: int | None = None) -> str:
    """Build a Forbin program computing the given truth table.

    A width breaks lines at grammar tokens, with a four-column floor for
    ``main``: only the tree with its reads inline does without the longer ``return``.

    ``truth_table`` is a binary string of length ``2**n`` indexed by the
    inputs (most significant first); the table length implies ``n``.
    """
    n = _validate_truth_table(truth_table)
    programs = []
    widths = _suffix_widths(n)
    for used in readings(truth_table, n):
        weights, table = input_weights(truth_table, n, essential=used)
        programs.append(_tree(weights, table))
        if width is not None:
            programs.append(_tree(weights, table, inline=True))
        programs.extend(
            _mask_program(weights, table, suffix)
            for suffix in widths
            if len(table) >= 1 << suffix
        )
    if (found := machine(truth_table)) is not None:
        programs.append(_walk(found, n))
        if (inline := _inline_walk(found, n)) is not None:
            programs.append(inline)
    if constant_span_test(truth_table)(0, len(truth_table)):
        programs.append(_constant(truth_table[0], n))
    if width is not None:
        programs = [
            p if grid_width(p) <= width else _wrapped(p, width) for p in programs
        ]
        programs = [p for p in programs if grid_width(p) <= max(width, 4)]
    return min(programs, key=len)


def _constant(bit: str, n: int) -> str:
    """Return the program that reads every input and prints ``bit``.

    The targets of ``a,a=(r 0)`` each call ``r``, which reads a byte.
    """
    byte = _bytes("a", "a")
    many = f"r{{{byte}}}{','.join('a' * n)}=(r 0)"
    reads = min(_bytes("a" * n, "a"), many, key=len)
    return f"main{{{reads};return(out 0,0,1,1,0,0,0,{bit})}}"


def _registers(weights: Sequence[int], junk: str, bits: Sequence[str]) -> list[str]:
    """Return each input's register, ``junk`` for an ignored one."""
    left = iter(bits)
    return [next(left) if weight else junk for weight in weights]


def _tree(weights: Sequence[int], table: str, *, inline: bool = False) -> str:
    """Return the program branching on each input that ``weights`` keeps.

    A subtree that repeats is one function, nested in ``main``, whose bits it
    reads.
    """
    names = _forbin_names()
    reader, junk = islice(names, 2)
    bits = list(islice(names, len(table).bit_length() - 1))
    answer = next(names)
    constant = constant_span_test(table)
    # A constant table is one entry, which has no levels to name.
    ids = subtree_ids(table) if bits else ()
    uses = Counter(key for level in ids for key in level)
    shared: dict[object, str] = {}
    functions = []

    def branch(level: int, row: int) -> str:
        span = len(table) >> level
        if constant(row, row + span):
            return f"{answer}={table[row]}"
        key = ids[level][row // span]
        if key not in shared:
            bit = bits[level]
            zero, one = branch(level + 1, row), branch(level + 1, row + span // 2)
            tree = f"for _:{bit}..0{{{zero}}}for _:1..{bit}{{{one}}}"
            if uses[key] == 1:
                return tree
            shared[key] = next(names)
            functions.append(f"{shared[key]}{{{tree}}}")
        return f"{shared[key]} 0"

    body = branch(0, 0)
    end = "" if body.endswith("}") else ";"
    return (
        f"{_reads(_registers(weights, junk, bits), junk, '' if inline else reader)}"
        f"{answer}=0;"
        f"{''.join(functions)}{body}{end}out 0,0,1,1,0,0,0,{answer};}}"
    )


def _times(passes: int) -> str:
    """Return the head of a loop of ``passes`` passes; a ``*`` is 0, then 1."""
    return f"for _:({','.join('*' * (passes // 2) + '0' * (passes % 2))})"


def _binary_codes(found: Machine) -> list[str]:
    """Return each state's cells: its answer, then its rank among the same answer."""
    ranked: Counter[bool] = Counter()
    ranks = []
    for answer in map(bool, found.answers):
        ranks.append((answer, ranked[answer]))
        ranked[answer] += 1
    width = 1 + (max(ranked.values()) - 1).bit_length()
    return [f"{answer:d}" + f"{rank:0{width}b}"[1:] for answer, rank in ranks]


def _states(found: Machine, x: str, names: Iterator[str]) -> tuple[list[str], str, str]:
    """Return the cells holding a machine's state, its start and its step.

    The first cell is the answer.  The step branches on ``x`` and the cells and
    returns from each leaf, so it is a function's body.
    """
    code = _binary_codes(found)
    cells = list(islice(names, len(code[0])))
    tested = [x, *cells]
    moves = {
        f"{bit}{code[state]}": code[to]
        for bit, row in enumerate(found.moves)
        for state, to in enumerate(row)
        if to is not None
    }

    def branch(prefix: str) -> str:
        if not any(move.startswith(prefix) for move in moves):
            return ""
        if prefix in moves:
            return f"{','.join(cells)}={','.join(moves[prefix])};return 0;"
        one, zero = branch(prefix + "1"), branch(prefix + "0")
        if not one or not zero:
            return one or zero
        return f"for _:1..{tested[len(prefix)]}{{{one}}}{zero}"

    step = branch("").removesuffix("return 0;")
    return cells, ",".join(code[found.start]), step


def _walk(found: Machine, n: int) -> str:
    """Return the program reading an input and stepping a state, in a loop."""
    names = _forbin_names()
    junk, x, function = islice(names, 3)
    cells, start, step = _states(found, x, names)
    return (
        f"main{{{','.join(cells)}={start};"
        f"{function}{{{_bytes([x], junk)};{step}}}{_times(n)}{{{function} 0;}}"
        f"out 0,0,1,1,0,0,0,{cells[0]};}}"
    )


#: A copy map spells a cell's next value as a literal or another cell, maybe negated.
_Copy = str | tuple[int, int]


def _encodings(found: Machine) -> list[list[tuple[int, ...]]]:
    """Return the fixed list of state encodings an inline walk tries.

    Binary is :func:`_states`' code; in the thermometer cell ``j`` is whether
    the state is ``j`` or more, and in one-hot whether it is ``j``.
    """
    states = range(len(found.answers))
    binary = [tuple(map(int, code)) for code in _binary_codes(found)]
    thermometer = [tuple(int(s >= j) for j in states[1:]) for s in states]
    one_hot = [tuple(int(s == j) for j in states) for s in states]
    return [binary, thermometer, one_hot]


def _copy_map(
    codes: list[tuple[int, ...]], moves: Sequence[int | None]
) -> list[_Copy] | None:
    """Return each cell's next value under ``moves``, or ``None`` if one is no copy.

    A cell that every defined move sets alike is that literal; otherwise it is
    the first cell, itself first, whose value or complement it takes on every move.
    """
    pairs = [(state, to) for state, to in enumerate(moves) if to is not None]
    cells = range(len(codes[0]))
    spelt: list[_Copy] = []
    for cell in cells:
        want = [codes[to][cell] for _, to in pairs]
        if all(value == 0 for value in want):
            spelt.append("0")
            continue
        if all(value == 1 for value in want):
            spelt.append("1")
            continue
        found = next(
            (
                (other, negated)
                for other in sorted(cells, key=lambda other: other != cell)
                for negated in (0, 1)
                if all(
                    codes[state][other] ^ negated == value
                    for (state, _), value in zip(pairs, want, strict=True)
                )
            ),
            None,
        )
        if found is None:
            return None
        spelt.append(found)
    return spelt


def _inline_walk(found: Machine, n: int) -> str | None:
    """Return the walk with its step inline in the read loop, or ``None``.

    The page's range loop ``1..0`` "doesn't run at all, which can be used for if
    statements", so ``for _:1..x`` and ``for _:x..0`` are an if and an else; under
    each, one multiple assignment steps every cell at once, since the page assigns
    "in the same way Python does it": each right-hand side reads the cells before
    the step.  The loop over the inputs is :func:`_times`' list of ``*``, which
    "are like wildcards, looping through all possible values".  The shortest of
    the encodings whose steps are copy maps wins.
    """
    programs = [_inline_program(found, codes, n) for codes in _encodings(found)]
    return min((p for p in programs if p is not None), key=len, default=None)


def _inline_program(found: Machine, codes: list[tuple[int, ...]], n: int) -> str | None:
    """Return the inline walk in one encoding, or ``None`` if a step is no copy map.

    The answer is a cell, stored complemented where it reads the answer negated;
    cells the answer does not depend on are dropped.
    """
    steps = [_copy_map(codes, row) for row in found.moves]
    known = [state for state, answer in enumerate(found.answers) if answer is not None]
    answer = next(
        (
            (cell, negated)
            for cell in range(len(codes[0]))
            for negated in (0, 1)
            if all(codes[s][cell] ^ negated == found.answers[s] for s in known)
        ),
        None,
    )
    if None in steps or answer is None:
        return None
    maps = [step for step in steps if step is not None]
    flip = [0] * len(codes[0])
    flip[answer[0]] = answer[1]
    keep = {answer[0]}
    while (
        more := {
            copy[0]
            for step in maps
            for cell in keep
            if isinstance(copy := step[cell], tuple)
        }
        - keep
    ):
        keep |= more
    cells = sorted(keep)
    names = _forbin_names()
    junk, x = islice(names, 2)
    name = {cell: next(names) for cell in cells}

    def spell(cell: int, copy: _Copy) -> str:
        if isinstance(copy, str):
            return str(int(copy) ^ flip[cell])
        other, negated = copy
        return "!" * (negated ^ flip[cell] ^ flip[other]) + name[other]

    zero, one = (
        ",".join(name[c] for c in moved)
        + "="
        + ",".join(spell(c, step[c]) for c in moved)
        if (moved := [c for c in cells if step[c] != (c, 0)])
        else ""
        for step in maps
    )
    start = [str(codes[found.start][cell] ^ flip[cell]) for cell in cells]
    initial = start[0] if len(set(start)) == 1 else ",".join(start)
    branches = (f"for _:1..{x}{{{one}}}" if one else "") + (
        f"for _:{x}..0{{{zero}}}" if zero else ""
    )
    return (
        f"main{{{','.join(name[c] for c in cells)}={initial};"
        f"{_times(n)}{{{_bytes([x], junk)};{branches}}}"
        f"out 0,0,1,1,0,0,0,{name[answer[0]]};}}"
    )


def _wrapped(program: str, width: int) -> str:
    """Wrap grammar tokens, keeping names and ``..`` whole."""
    tokens = re.findall(r"[A-Za-z_][A-Za-z_0-9]*|\.\.|[^\s]", program)
    return wrap_space_delimited(" ".join(tokens), width)


def _bytes(registers: Sequence[str], junk: str) -> str:
    """Return the one assignment that reads the low bit of a byte per register.

    ``in`` reads one bit, most significant first, so each input byte is 8
    reads and only the last (the LSB, which tells ``'0'`` from ``'1'``) is
    kept.  A single right-hand side is re-evaluated once per target, so
    ``a,a,a,a,a,a,a,b=(in 0)`` drops seven bits into a scratch name.
    """
    targets = [name for register in registers for name in [junk] * 7 + [register]]
    return f"{','.join(targets)}=(in 0)"


def _reads(registers: Sequence[str], junk: str, reader: str) -> str:
    """Return ``main``'s head, which reads every input, an ignored one to ``junk``.

    From three inputs a function ``reader`` is shorter, called once per target;
    an empty name keeps the reads inline.
    """
    inline = f"main{{{_bytes(registers, junk)};"
    called = (
        f"{reader}{{{_bytes([junk], junk)};return {junk}}}"
        f"main{{{','.join(registers)}=({reader} 0);"
    )
    return min(inline, called, key=len) if reader else inline


def _suffix_widths(n: int) -> range:
    """Return the suffix widths raced: 2 to min(6, n-1), and :func:`mask_inputs`'s."""
    return range(2, max(mask_inputs(n), min(6, n - 1)) + 1)


def mask_inputs(n: int) -> int:
    """Largest k <= 6 with 2^k + 2k <= n, at least 2: at most 64 suffix rows.

    The best k on random tables at n=5..16 but 14, where 2 is shorter.
    """
    k = 2
    while k < 6 and (1 << (k + 1)) + 2 * (k + 1) <= n:
        k += 1
    return k


#: Uses under which ``!name`` beats a definition: about 8 characters against 1 a use.
_NOT_USES = 8


def _mask_plan(values: list[int], suffix: int) -> list[dict[int, tuple[str, int, int]]]:
    """Return how each depth spells its masks, from the whole suffix down.

    A mask whose halves are equal is its half; at two inputs it may be a
    literal or the second-last register, plain or negated.  Of two defined
    masks that complement each other, the less used is the other negated.
    """
    plan = []
    uses = Counter(values)
    for depth in range(suffix, 1, -1):
        radix = 1 << (1 << (depth - 1))
        full = (1 << (1 << depth)) - 1
        step: dict[int, tuple[str, int, int]] = {}
        for value in uses:
            zero, one = divmod(value, radix)
            if depth == 2 and (zero, one) == (0, 3):
                step[value] = ("second", 0, 0)
            elif depth == 2 and (zero, one) == (3, 0) and uses[value] < _NOT_USES:
                step[value] = ("second", 1, 0)
            else:
                step[value] = ("same" if zero == one else "define", zero, one)
        for value in sorted(uses, key=lambda v: (-uses[v], v)):
            other = full ^ value
            if (
                step[value][0] == step.get(other, ("",))[0] == "define"
                and uses[other] <= uses[value]
                and uses[other] < _NOT_USES
            ):
                step[other] = ("not", value, value)
        plan.append(step)
        below: Counter[int] = Counter()
        for value, (kind, zero, one) in step.items():
            if kind == "define":
                below.update((zero, one))
            elif kind == "same":
                below[zero] += uses[value]
        uses = below
    return plan


def _mask_program(weights: Sequence[int], table: str, suffix: int) -> str:
    """Loop over the table's suffix masks, counting the other inputs down.

    A mask's register holds its bit at the last ``suffix`` inputs; the page
    lets a list item be any value, a use of the NOT operator too.
    """
    width = 1 << suffix
    values = [int(table[row : row + width], 2) for row in range(0, len(table), width)]
    names = _forbin_names()
    reader, junk = islice(names, 2)
    tail = list(islice(names, suffix))
    opposite = next(names)
    setup = [f"{opposite}=!{tail[-1]};"]
    references = {0: "0", 1: tail[-1], 2: opposite, 3: "1"}
    for depth, step in enumerate(reversed(_mask_plan(values, suffix)), 2):
        spelt: dict[int, str] = {}
        rows = []
        for value, (kind, zero, one) in sorted(step.items()):
            if kind == "second":
                spelt[value] = "!" * zero + tail[-2]
            elif kind == "same":
                spelt[value] = references[zero]
            elif kind == "define":
                spelt[value] = next(names)
                rows.append((spelt[value], references[zero], references[one]))
        for value, (kind, of, _) in step.items():
            if kind == "not":
                spelt[value] = f"!{spelt[of]}"
        if rows:
            targets, zeros, ones = (",".join(c) for c in zip(*rows, strict=True))
            setup.append(f"{targets}={zeros};")
            setup.append(f"for _:1..{tail[-depth]}{{{targets}={ones}}}")
        references = spelt

    prefix = list(islice(names, len(values).bit_length() - 1))
    entry = next(names)
    # ``opposite`` keeps its name when no mask reads it, so the names after it hold.
    if not any(
        re.search(rf"(?<![A-Za-z_]){opposite}(?![A-Za-z_0-9])", part)
        for part in [*setup[1:], *references.values()]
    ):
        setup = setup[1:]
    # Each pass takes one off the prefix, last bit first: a bit that turns 1
    # borrows from the next, and the pass that borrows from all is the row's.
    borrows = "".join(f"{bit}=!{bit};for _:1..{bit}{{" for bit in reversed(prefix))
    return (
        f"{_reads(_registers(weights, junk, [*prefix, *tail]), junk, reader)}"
        f"{''.join(setup)}for {entry}:({','.join(references[v] for v in values)})"
        f"{{{borrows}out 0,0,1,1,0,0,0,{entry}{'}' * len(prefix)}}}}}"
    )


def _is_word(char: str) -> bool:
    """Whether ``char`` can continue an identifier, keyword or number."""
    return char.isalnum() or char == "_"


def _balance(default: str) -> str:
    """Return the token-balanced spelling of the default.

    A space stays only between two adjacent word tokens; any other token pair
    is already separated, and a row break separates the rest.
    """
    tokens = _wrapped(default, 1).split()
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
    return _balance(request.text_source())
