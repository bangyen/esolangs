"""Forbin Boolean program generator: a tree of loops that run once or never.

One assignment reads the low bit of every input byte.  ``for _:1..b`` runs once
where ``b`` is 1 and ``for _:b..0`` where it is 0, so the pair is an if and an
else (:func:`_tree`).

From two inputs the last bits can first compute each distinct suffix mask once,
so one argument supplies several rows (:func:`_mask_program`).  A table that few
states answer (:mod:`esolangs.generation.machine`) reads an input and steps the
state in a loop (:func:`_walk`).  The shortest program wins.

Size:
    O(T) characters;
    n=8 constant zero: 80 chars; n=10 random 1847: 1,364 chars,
    n=12 random 1847: 3,445 chars.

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
from esolangs.generation.projection import input_weights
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
    ``main``: only the tree does without the longer ``return``.

    ``truth_table`` is a binary string of length ``2**n`` indexed by the
    inputs (most significant first); the table length implies ``n``.
    """
    n = _validate_truth_table(truth_table)
    weights, table = input_weights(truth_table, n)
    programs = [_tree(weights, table)]
    suffix = mask_inputs(n)
    if len(table) >= 1 << suffix:
        programs.append(_mask_program(weights, table, suffix))
    if (found := machine(truth_table)) is not None:
        programs.append(_walk(found, n))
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
    byte = _reads("a", "a").removesuffix(";")
    many = f"r{{{byte}}}{','.join('a' * n)}=(r 0)"
    reads = min(_reads("a" * n, "a").removesuffix(";"), many, key=len)
    return f"main{{{reads};return(out 0,0,1,1,0,0,0,{bit})}}"


def _registers(weights: Sequence[int], junk: str, bits: Sequence[str]) -> list[str]:
    """Return each input's register, ``junk`` for an ignored one."""
    left = iter(bits)
    return [next(left) if weight else junk for weight in weights]


def _tree(weights: Sequence[int], table: str) -> str:
    """Return the program branching on each input that ``weights`` keeps.

    A subtree that repeats is one function, nested in ``main``, whose bits it
    reads.
    """
    names = _forbin_names()
    junk = next(names)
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
        f"main{{{_reads(_registers(weights, junk, bits), junk)}{answer}=0;"
        f"{''.join(functions)}{body}{end}out 0,0,1,1,0,0,0,{answer};}}"
    )


def _times(passes: int) -> str:
    """Return the head of a loop of ``passes`` passes; a ``*`` is 0, then 1."""
    return f"for _:({','.join('*' * (passes // 2) + '0' * (passes % 2))})"


def _states(found: Machine, x: str, names: Iterator[str]) -> tuple[list[str], str, str]:
    """Return the cells holding a machine's state, its start and its step.

    The first cell is the answer.  The step branches on ``x`` and the cells and
    returns from each leaf, so it is a function's body.
    """
    ranked: Counter[bool] = Counter()
    ranks = []
    for answer in map(bool, found.answers):
        ranks.append((answer, ranked[answer]))
        ranked[answer] += 1
    cells = list(islice(names, 1 + (max(ranked.values()) - 1).bit_length()))
    code = [f"{answer:d}" + f"{rank:0{len(cells)}b}"[1:] for answer, rank in ranks]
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
        f"{function}{{{_reads([x], junk)}{step}}}{_times(n)}{{{function};}}"
        f"out 0,0,1,1,0,0,0,{cells[0]};}}"
    )


def _wrapped(program: str, width: int) -> str:
    """Wrap grammar tokens, keeping names and ``..`` whole."""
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


def mask_inputs(n: int) -> int:
    """Largest k <= 6 with 2^k + 2k <= n, at least 2: at most 64 suffix rows.

    Within 5.9% of the worst-case price's argmin at n=6..1024.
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
        rows = [
            (next(names), references[zero], references[one])
            for _, (zero, one) in sorted(pairs.items())
        ]
        targets, zeros, ones = (",".join(column) for column in zip(*rows, strict=True))
        setup.append(f"{targets}={zeros};")
        setup.append(f"for _:1..{tail[-depth]}{{{targets}={ones}}}")
        references = dict(zip(sorted(pairs), targets.split(","), strict=True))

    remaining = len(values).bit_length() - 1
    high = remaining // 2
    prefix = list(islice(names, remaining))
    size = 1 << (remaining - high)
    cells = list(islice(names, size))
    lines = [
        "main{",
        _reads(_registers(weights, junk, [*prefix, *tail]), junk),
        *setup,
        _register(register, cells, prefix[high:]),
    ]

    def branch(depth: int, index: int) -> None:
        if depth == high:
            start = index * size
            arguments = ",".join(references[v] for v in values[start : start + size])
            lines.append(f"return({register} {arguments})")
            return
        lines.append(f"for _:1..{prefix[depth]}{{")
        branch(depth + 1, 2 * index + 1)
        lines.append("}")
        branch(depth + 1, 2 * index)

    branch(0, 0)
    lines.append("}")
    return "\n".join(lines)


def _register(table: str, cells: Sequence[str], bits: Sequence[str]) -> str:
    """Return the function printing the cell of a block that ``bits`` index.

    Each bit set slides the upper half of the live window over the lower, so
    the first parameter ends up holding the entry.
    """
    body = []
    live = len(cells)
    for bit in bits:
        half = live // 2
        slide = f"{','.join(cells[:half])}={','.join(cells[half:live])}"
        body.append(f"for _:1..{bit}{{{slide}}}")
        live = half
    body.append(f"out 0,0,1,1,0,0,0,{cells[0]};")
    return f"{table} {','.join(cells)}{{{''.join(body)}}}"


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
