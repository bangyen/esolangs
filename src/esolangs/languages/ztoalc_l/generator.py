"""ZTOALC L Boolean program generator: one Collatz walk writes and reads a table.

Every line the pointer visits can hold a command, so the program is a walk
that never returns to a line (:mod:`.walk`), a command on each line it steps
from and ``jump if 1`` where it moves up one instead.  Three programs race:

- Lookup: ``t`` has a cell for each value of the first k inputs, which
  ``v[input] += w`` adds up in ``v[49]``, an ignored one weighing 0.
  ``print t[v[49]][input]...`` reads the rest: a cell names an array of the two
  under it at 48 and 49, and equal subfunctions share an array.
- Walk: an array a state names the next state's, so ``[input]`` steps it.  It
  reads the inputs in order, an ignored one into ``x`` with the state held in
  ``s``, or two numbers' bits in step, the first number's waiting in names.
- Packed, from seven inputs: a cell of ``t`` is one long subscripted word, a digit
  a subscript and four rows a digit, stepping an array a state (:func:`_packed`).

The page leaves a new array's cells unstated, so every cell read is written
first.

Size:
    O(T): three characters four rows, and a cell of ``t`` 256 rows. n=4 parity:
    182 chars, n=12 random 1847: 4,737 chars, n=16 random 1847: 57,311 chars.
"""

from collections.abc import Iterator
from itertools import count, islice, product
from string import ascii_letters

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.machine import Machine, machine
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.ztoalc_l.walk import Walk, looped_walk, shortest_walk
from esolangs.runtime._program import Program

#: What a walk adds to a command, for choosing k before any walk is drawn.
_PER_COMMAND = 11
#: The digits of a packed word, by the four rows each holds, the first in the low bit.
_DIGITS = "0defghijklmnopq1"
#: The most digits a word has.  Twice as many save 2 to 4% more at n=12 and 14, and
#: a run takes twice the lines to build the states.
_STATES = 64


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


def _packed(truth_table: str, used: list[int], n: int) -> str | None:
    """Return the program that keeps its table in subscripts, if worth trying.

    A cell of ``t`` is a word of up to :data:`_STATES` digits, ``[digit]`` each, and
    every state is an array both of whose cells hold the next one, so ``r``, the
    state as far from the end as the digit wanted, steps past the others before it.
    The state it then meets answers 0 with ``a`` and 1 with ``b``, which hold
    themselves, so the rest of the word changes nothing.  A digit packs four rows
    and is the 0 or 1 it holds at the two inputs read first.
    """
    # Under seven inputs its 65 fixed commands are longer than the lookup.
    if len(used) < 7:
        return None
    table = read_at(truth_table, used, n)
    states = min(_STATES, len(table) // 4)
    cells = len(table) // 4 // states
    split = 2 + states.bit_length() - 1
    weights = [0] * n
    for group in (used[:2], used[2:split], used[split:]):
        for place, i in enumerate(reversed(group)):
            weights[i] = 1 << place
    reads = [f"v[input] += {weight}" for weight in weights]
    before = [
        *("a = [3]", "a[0] = a", "a[1] = a", "a[2] = 48"),
        *("b = [3]", "b[0] = b", "b[1] = b", "b[2] = 49"),
        *("z = [2]", "z[0] = a", "z[1] = b"),
        *(f"s = [{states}]", f"c = {states}"),
    ]
    body = ["c -= 1", "s[c] = z", "z = [2]", "z[0] = s[c]", "z[1] = s[c]"]
    after = [
        *("v = [50]", "v[48] = 0", "v[49] = 0", *reads[: used[1] + 1]),
        *("o = [4]", "o[0] = 0", "o[1] = 0", "o[2] = 0", "o[3] = 0", "o[v[49]] = 1"),
    ]
    for digit in range(1, 15):
        name, low = _DIGITS[digit], digit & -digit
        if digit == low:
            after.append(f"{name} = o[{digit.bit_length() - 1}]")
        else:
            after += [f"{name} = {_DIGITS[digit - low]}", f"{name} += {_DIGITS[low]}"]
    after += [
        *("v[49] = 0", *reads[used[1] + 1 : used[split - 1] + 1]),
        *("r = s[v[49]]", "v[49] = 0", *reads[used[split - 1] + 1 :], f"t = [{cells}]"),
    ]
    quarter = len(table) // 4
    for cell in range(cells):
        word = "".join(
            f"[{_DIGITS[int(table[at::quarter][::-1], 2)]}]"
            for at in range(quarter - cells + cell, -1, -cells)
        )
        after.append(f"t[{cell}] = r{word}")
    after.append("print t[v[49]][2]")
    if (found := looped_walk(len(before), len(body), len(after))) is None:
        return None
    walk, spare = found
    return _drawn(walk, [*before, *body, *[""] * spare, "jump if c", *after])


def _program(commands: list[str]) -> str:
    """Lay ``commands`` out on their walk."""
    return _drawn(shortest_walk(len(commands)), commands)


def _drawn(walk: Walk, commands: list[str]) -> str:
    """Write a command on each line ``walk`` steps from, blank past the last."""
    held = iter(commands)
    lines = {line: next(held, "") if steps else "jump if 1" for line, steps in walk}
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
    others = [_constant(truth_table, n), _packed(truth_table, used, n)]
    programs = [*map(_program, routes), *filter(None, others)]
    return min(programs, key=len)


def ztoalc_l_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return ztoalc_l(request.table)
