"""ZTOALC L Boolean program generator: one Collatz walk writes and reads a table.

Every line the pointer visits can hold a command, so the program is a walk
that never returns to a line (:mod:`.walk`), a command on each line it steps
from and ``jump if 1`` where it moves up one instead.  The commands write
``t``, one cell per value of a weighted sum of the first k inputs, and
``print t[v[49]][input]...`` reads the rest: a cell names the subfunction of
the last n - k inputs, an array of the two arrays under it at 48 and 49.
Equal subfunctions share an array.  ``v[input] += w`` adds a weight to
``v[49]`` where the input is 1.

The weights are the row number's, or the signed ones whose sum decides the
table (:func:`signed_sum`), as in a comparison or a count.  The page leaves a
new array's cells unstated, so every cell read is written first.

Size:
    O(T): T / log T cells of O(log T) characters. n=4 parity: 219 chars,
    n=12 random 1847: 23,752 chars, n=16 random 1847: 221,500 chars (3.4 an
    entry).
"""

from collections.abc import Iterator
from itertools import count, product
from string import ascii_letters

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.projection import essential_inputs, read_at, signed_sum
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
    rest = "[input]" * (n - len(weights))
    if not weights:
        return [*arrays, f"print {values[0]}{rest}"]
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
        f"print t[v[49]]{rest}",
    ]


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
        key=lambda found: sum(map(len, found)) + _PER_COMMAND * len(found),
    )
    walk = shortest_walk(len(commands))
    held = iter(commands)
    lines = {line: next(held) if steps else "jump if 1" for line, steps in walk}
    body = (lines.get(line, "") for line in range(2, max(lines) + 1))
    return "\n".join([str(walk[0][0]), *body]) + "\n"


def ztoalc_l_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return ztoalc_l(request.table)
