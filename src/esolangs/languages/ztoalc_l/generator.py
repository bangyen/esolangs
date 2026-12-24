"""ZTOALC L Boolean program generator: one Collatz walk writes and reads a table.

Every line the pointer visits can hold a command, so the program is a walk
that never returns to a line (:mod:`.walk`), a command on each line it steps
from and ``jump if 1`` where it moves up one instead.  The commands write
``t``, one cell per value of a weighted sum of the first k inputs, and
``print t[v[49]][input]...`` reads the rest: a cell names the subfunction of
the last n - k inputs, an array of the two arrays under it at 48 and 49.
Equal subfunctions share an array.  ``v[input] += w`` adds a weight to
``v[49]`` where the input is 1.  Where the leading inputs leave only two
tables, ``v[49]`` takes the first lookup's answer and the second sum runs on
from it (:func:`_split`).  A table that at most 127 states answer races one
array a state, naming the next (:func:`_walked`; two adjacent ones at n=12:
1,841 -> 289 chars), two numbers' bits in step where the first one's wait in
names: a < b on six bits each, 2,650 -> 497 chars.

The weights are the row number's, or the signed ones whose sum decides the
table (:func:`signed_sum`), as in a comparison or a count.  The page leaves a
new array's cells unstated, so every cell read is written first.

Size:
    O(T): T / log T cells of O(log T) characters. n=4 parity: 155 chars,
    n=12 random 1847: 23,752 chars, n=16 random 1847: 221,500 chars (3.4 an
    entry).
"""

from collections.abc import Iterator
from itertools import count, groupby, islice, product
from string import ascii_letters

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.machine import Machine, machine
from esolangs.generation.projection import (
    essential_inputs,
    named_orders,
    read_at,
    signed_sum,
    split_tables,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.tape_walk import walks
from esolangs.languages.ztoalc_l.walk import shortest_walk
from esolangs.runtime._program import Program

#: What a walk adds to a command, for choosing k before any walk is drawn.
_PER_COMMAND = 11


def _names() -> Iterator[str]:
    """Return array names, shortest first, but for ``t`` and ``v``."""
    for size in count(1):
        for letters in product(ascii_letters, repeat=size):
            if letters not in {("t",), ("v",)}:
                yield "".join(letters)


def _constant(n: int, bit: str) -> str:
    """Read every input, two a line down the powers of two, and print ``bit``.

    ``v[input] = input`` reads an index then a value; cells 48 and 49 exist.
    """
    reads = (n + 1) // 2
    top = 1 << (reads + 2)
    lines = {top: "v = [50]", 2: f"print {48 + int(bit)}"}
    for j in range(reads):
        lines[top >> (j + 1)] = "x = input" if 2 * j + 1 == n else "v[input] = input"
    return "\n".join([str(top)] + [lines.get(u, "") for u in range(2, top + 1)]) + "\n"


def _subfunctions(
    truth_table: str,
    n: int,
    names: Iterator[str] | None = None,
    leaves: tuple[str, str] = ("48", "49"),
) -> Iterator[tuple[list[str], list[str]]]:
    """Yield, for k from n down, each k-input prefix's value and their arrays.

    A value is a character code or the name of an array, and the arrays are
    the commands that build every one the values lead to.
    """
    names, arrays = names or _names(), list[str]()
    values = [leaves[int(bit)] for bit in truth_table]
    yield values, arrays
    for _ in range(n):
        named: dict[tuple[str, str], str] = {}
        built: list[str] = []
        halves = list(zip(values[::2], values[1::2], strict=True))
        for zero, one in halves:
            if (zero, one) not in named:
                name = named[zero, one] = next(names)
                built += [
                    f"{name} = [50]",
                    f"{name}[48] = {zero}",
                    f"{name}[49] = {one}",
                ]
        arrays = arrays + built
        values = [named[pair] for pair in halves]
        yield values, arrays


def _commands(
    values: list[str], arrays: list[str], weights: list[int], n: int
) -> list[str]:
    """Return the program's commands, the inputs in ``weights`` read by a sum."""
    if not weights:
        return [*arrays, f"print {values[0]}{'[input]' * n}"]
    stored, found = _indexed(values, arrays, weights, n)
    return [*stored, f"print {found}"]


def _indexed(
    values: list[str], arrays: list[str], weights: list[int], n: int
) -> tuple[list[str], str]:
    """Return the commands storing ``t`` and summing, and the answer's word."""
    low = -sum(weight for weight in weights if weight < 0)
    sums = [low]
    for weight in weights:
        sums = [at + step for at in sums for step in (0, weight)]
    cells = dict(zip(sums, values, strict=True))
    return [
        *arrays,
        f"t = [{max(cells) + 1}]",
        *(f"t[{at}] = {value}" for at, value in cells.items()),
        "v = [50]",
        "v[48] = 0",
        f"v[49] = {low}",
        *(f"v[input] {'-' if w < 0 else '+'}= {abs(w)}" for w in weights),
    ], f"t[v[49]]{'[input]' * (n - len(weights))}"


def _weightings(truth_table: str, n: int) -> Iterator[list[int]]:
    """Yield each input's weight in the row number, then in the signed sum."""
    used = essential_inputs(truth_table, n)
    weights = [0] * n
    for place, i in enumerate(reversed(used)):
        weights[i] = 1 << place
    yield weights
    signed = signed_sum(read_at(truth_table, used, n), len(used))
    if signed is not None:
        weights = [0] * n
        for i, weight in zip(used, signed.weights, strict=True):
            weights[i] = weight
        yield weights


def _cost(commands: list[str]) -> int:
    """Price commands before any walk is drawn."""
    return sum(map(len, commands)) + _PER_COMMAND * len(commands)


def _split(truth_table: str, n: int) -> Iterator[list[str]]:
    """Yield the commands looking up a bit, then starting a second sum at it.

    The first table's answers are the bit's place value in the second index,
    so ``v[49]`` takes one and the inputs after ``m`` add to it.
    """
    for m, bits, rest in split_tables(truth_table, n):
        names = _names()
        later = n - m + 1
        seconds = [
            (values, arrays, later - depth)
            for depth, (values, arrays) in enumerate(_subfunctions(rest, later, names))
            if depth < later
        ]
        found = []
        for values, arrays, summed in seconds:
            place = 1 << (summed - 1)
            stored = [
                *arrays,
                f"t = [{2 * place}]",
                *(f"t[{at}] = {value}" for at, value in enumerate(values)),
            ]
            adds = [f"v[input] += {place >> i}" for i in range(1, summed)]
            read = "[input]" * (later - summed)
            # The first stage, then the second's sum from the bit.
            first = min(
                (
                    _indexed(cells, built, weights[: m - depth], m)
                    for depth, (cells, built) in enumerate(
                        _subfunctions(bits, m, names, ("0", str(place)))
                    )
                    if depth < m
                    for weights in _weightings(bits, m)
                ),
                key=lambda pair: _cost([*pair[0], pair[1]]),
            )
            found.append(
                [
                    *first[0],
                    f"v[49] = {first[1]}",
                    *stored,
                    *adds,
                    f"print t[v[49]]{read}",
                ]
            )
        yield min(found, key=_cost)


def _walked(
    found: Machine, used: set[int], n: int, *, halves: bool = False
) -> list[str]:
    """Return the commands running a state machine as arrays that name arrays.

    A state's cells 48 and 49 hold the arrays of its two moves, by reference,
    so ``[input]`` steps it; cell 0 holds its answer.  A run of ignored
    inputs is read into ``x`` between two chains, the state held in ``s``.  With
    ``halves`` the first half is read into names, each written before one of the
    second's for a machine that takes the halves in step.
    """
    names = list(islice(_names(), len(found.answers)))
    commands = [f"{name} = [50]" for name in names]
    for name, zero, one, answer in zip(names, *found.moves, found.answers, strict=True):
        commands.append(f"{name}[0] = {48 + int(bool(answer))}")
        commands += [
            f"{name}[{cell}] = {names[to]}"
            for cell, to in ((48, zero), (49, one))
            if to is not None
        ]
    held = names[found.start]
    if halves:
        first = list(islice(_names(), len(names), len(names) + n // 2))
        commands += [f"{name} = input" for name in first]
        return [*commands, f"print {held}{''.join(f'[{x}][input]' for x in first)}[0]"]
    for moved, run in groupby(range(n), used.__contains__):
        length = len(list(run))
        if moved:
            held += "[input]" * length
            continue
        if "[" in held:
            commands.append(f"s = {held}")
            held = "s"
        commands += ["x = input"] * length
    return [*commands, f"print {held}[0]"]


def _program(commands: list[str]) -> str:
    """Lay ``commands`` out on their walk."""
    walk = shortest_walk(len(commands))
    held = iter(commands)
    lines = {line: next(held) if steps else "jump if 1" for line, steps in walk}
    body = (lines.get(line, "") for line in range(2, max(lines) + 1))
    return "\n".join([str(walk[0][0]), *body]) + "\n"


def ztoalc_l(truth_table: str) -> str:
    """Build a ZTOALC L program printing ``truth_table[row]`` for the inputs."""
    n = _validate_truth_table(truth_table)
    if len(set(truth_table)) == 1:
        return _constant(n, truth_table[0])
    weightings = list(_weightings(truth_table, n))
    commands = min(
        (
            _commands(values, arrays, weights[: n - depth], n)
            for depth, (values, arrays) in enumerate(_subfunctions(truth_table, n))
            for weights in weightings
        ),
        key=_cost,
    )
    split = min(_split(truth_table, n), key=_cost, default=None)
    programs = [_program(commands)]
    programs += [] if split is None else [_program(split)]
    programs += [_program(_walked(*walk, n)) for walk in walks(truth_table, n)]
    if n % 2 == 0:
        _, step, *_ = named_orders(range(n))
        if (found := machine(read_at(truth_table, step, n))) is not None:
            programs.append(_program(_walked(found, set(step), n, halves=True)))
    return min(programs, key=len)


def ztoalc_l_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return ztoalc_l(request.table)
