"""ZTOALC L Boolean program generator: one Collatz walk writes and reads a table.

Every line the pointer visits can hold a command, so the program is a walk
that never returns to a line (:mod:`.walk`), a command on each line it steps
from and ``jump if 1`` where it moves up one instead.  Two programs race:

- Lookup: ``t`` has a cell for each value of the first k inputs, which
  ``v[input] += w`` adds up in ``v[49]``, an ignored one weighing 0.
  ``print t[v[49]][input]...`` reads the rest: a cell names an array of the two
  under it at 48 and 49, and equal subfunctions share an array.
- Walk: an array a state names the next state's, so ``[input]`` steps it.  It
  reads the inputs in order, an ignored one into ``x`` with the state held in
  ``s``, or two numbers' bits in step, the first number's waiting in names.

The page leaves a new array's cells unstated, so every cell read is written
first.

Size:
    O(T): T / log T cells of O(log T) characters. n=4 parity: 155 chars,
    n=12 random 1847: 22,914 chars, n=16 random 1847: 213,576 chars.
"""

from collections.abc import Iterator
from itertools import count, islice, product
from string import ascii_letters

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.machine import Machine, machine
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.requests import GenerationRequest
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


def _constant(truth_table: str, n: int) -> str | None:
    """Read every input, two a line down the powers of two, if constant.

    ``v[input] = input`` reads an index then a value; cells 48 and 49 exist.
    """
    if len(set(truth_table)) > 1:
        return None
    reads = (n + 1) // 2
    top = 1 << (reads + 2)
    lines = {top: "v = [50]", 2: f"print {48 + int(truth_table[0])}"}
    for j in range(reads):
        lines[top >> (j + 1)] = "x = input" if 2 * j + 1 == n else "v[input] = input"
    body = (lines.get(line, "") for line in range(2, top + 1))
    return "\n".join([str(top), *body]) + "\n"


def _subfunctions(truth_table: str, n: int) -> Iterator[tuple[list[str], list[str]]]:
    """Yield, for k from n down, each k-input prefix's value and their arrays.

    A value is a character code or the name of an array, and the arrays are
    the commands that build every one the values lead to.
    """
    names, arrays = _names(), list[str]()
    values = [str(48 + int(bit)) for bit in truth_table]
    yield values, arrays
    for _ in range(n):
        named: dict[tuple[str, str], str] = {}
        built: list[str] = []
        halves = list(zip(values[::2], values[1::2], strict=True))
        for zero, one in dict.fromkeys(halves):
            name = named[zero, one] = next(names)
            built += [
                f"{name} = [50]",
                f"{name}[48] = {zero}",
                f"{name}[49] = {one}",
            ]
        arrays = arrays + built
        values = [named[pair] for pair in halves]
        yield values, arrays


def _lookup(values: list[str], arrays: list[str], used: list[int], n: int) -> list[str]:
    """Return the commands that store ``values`` and look the inputs up."""
    k = len(values).bit_length() - 1
    summed = [i for i in used if i < k]
    weights = [0] * k
    for place, i in enumerate(reversed(summed)):
        weights[i] = 1 << place
    sums = [0]
    for weight in weights:
        sums = [at + step for at in sums for step in (0, weight)]
    cells = dict(zip(sums, values, strict=True))
    return [
        *arrays,
        f"t = [{len(cells)}]",
        *(f"t[{at}] = {value}" for at, value in cells.items()),
        "v = [50]",
        "v[48] = 0",
        "v[49] = 0",
        *(f"v[input] += {weight}" for weight in weights),
        f"print t[v[49]]{'[input]' * (n - k)}",
    ]


def _walk(found: Machine, inputs: list[str]) -> list[str]:
    """Return the commands stepping ``found`` over ``inputs``, an index each.

    An empty index is an ignored input.

    A state's cells 48 and 49 hold the arrays of its two moves, by reference,
    and cell 0 its answer.
    """
    names = list(islice(_names(), len(found.answers)))
    commands = [f"{name} = [50]" for name in names]
    for name, zero, one, answer in zip(names, *found.moves, found.answers, strict=True):
        moves = ((0, answer), (48, zero), (49, one))
        commands += [
            f"{name}[{cell}] = {names[to] if cell else 48 + to}"
            for cell, to in moves
            if to is not None
        ]
    held = names[found.start]
    for word in inputs:
        if word:
            held += f"[{word}]"
            continue
        # An ignored input waits for the steps before it.
        if "[" in held:
            commands.append(f"s = {held}")
            held = "s"
        commands.append("x = input")
    return [*commands, f"print {held}[0]"]


def _in_step(truth_table: str, n: int) -> list[str] | None:
    """Walk the halves of the inputs in step, the first half read into names."""
    half = n // 2
    order = [i for j in range(half) for i in (j, j + half)]
    if n % 2 or (found := machine(read_at(truth_table, order, n))) is None:
        return None
    held = list(islice(_names(), len(found.answers), len(found.answers) + half))
    reads = [f"{name} = input" for name in held]
    return reads + _walk(found, [word for name in held for word in (name, "input")])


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
    used = essential_inputs(truth_table, n)
    lookups = (
        _lookup(values, arrays, used, n)
        for values, arrays in _subfunctions(truth_table, n)
    )
    routes = [
        min(lookups, key=lambda held: sum(map(len, held)) + _PER_COMMAND * len(held))
    ]
    # Stepping on an ignored input can be shorter than reading it aside.
    for kept in dict.fromkeys((tuple(range(n)), tuple(used))):
        if found := machine(read_at(truth_table, kept, n)):
            inputs = ["input" if i in kept else "" for i in range(n)]
            routes.append(_walk(found, inputs))
    if stepped := _in_step(truth_table, n):
        routes.append(stepped)
    programs = [*map(_program, routes), *filter(None, [_constant(truth_table, n)])]
    return min(programs, key=len)


def ztoalc_l_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return ztoalc_l(request.table)
