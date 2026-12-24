"""Painfuck Boolean program generator: streamed, walked or looked up.

The streaming tree reads at each split. A set bit takes the arm that prints
and halts before its closing bracket. A zero skips to the other arm
([ablations.streaming_tree]).
``i`` reads and ``o`` prints a *number*, so the ASCII offset brainfuck pays
twice per program (49% of its characters at ``n == 4``, 70% at ``n == 2``)
vanishes.  A table with inputs it cannot
tell apart, a weight a class, sums them and
steps a preset answer through nested loops by count (:func:`_counted`),
shorter on 503 of 510 symmetric tables at n=8.  A negative weight is taken off
a sum that starts at all of them.  From five inputs
:mod:`.lookup` packs four answers a cell ([ablations.word_lookup]).  Where the
leading inputs leave only two tables, one lookup finds which and a second
reads that bit first (:func:`_split`).
A rest that splits again takes another.
Where few states read the inputs one at a time, a loop walks them
(:mod:`.walk`): n=12 two adjacent ones 631 -> 74 chars, or over inputs held
first, two numbers' halves in step (:mod:`.held`): a shared bit 1,069 -> 114.

Size:
    Worst 7T/2 - 4 chars at n = 2..4, then at most T + 5n + 30.
    n=10 parity: 61 chars, n=10 random 1847: 922 chars.
    Constants: sum(d[k]*(k+1)) + 2 + 2b chars, d the base-seven digits of n.
    First half's count above the second's, twelve inputs: 2,111 -> 138 chars.
"""

from collections.abc import Sequence
from itertools import pairwise

from esolangs.generation.helpers import (
    _validate_truth_table,
    subtree_ids,
)
from esolangs.generation.lookup import constant_output
from esolangs.generation.projection import (
    counted_lookup,
    essential_inputs,
    input_weights,
    signed_lookups,
    split_chains,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.painfuck.held import held_walks
from esolangs.languages.painfuck.interpreter import _CYCLES
from esolangs.languages.painfuck.lookup import word_lookup
from esolangs.languages.painfuck.walk import walk_programs
from esolangs.runtime._program import Program

__all__ = ["painfuck"]


def _encode(code: str) -> str:
    """Pre-shift ``code`` so the interpreter's trans table recovers it.

    Each command is rotated ``k`` steps *back* along its own cycle, ``k``
    the number of commands emitted so far, inverting :func:`_translate`.
    """
    out: list[str] = []
    k = 0
    for char in code:
        for cycle in _CYCLES:
            position = cycle.find(char)
            if position != -1:
                out.append(cycle[(position - k) % len(cycle)])
                k += 1
                break
        else:  # pragma: no cover - every emitted command is in a cycle
            raise ValueError(f"Painfuck command {char!r} is not in a cycle")
    return "".join(out)


def painfuck(truth_table: str) -> str:
    """Return a Painfuck program for an MSB-first ``2**n`` truth table."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        return _constant(n, int(bit))
    stream = _stream_tree(truth_table, subtree_ids(truth_table))
    if n <= 4:
        # All 65,536 four-input tables and all smaller tables kept the stream.
        return stream
    walked = [*walk_programs(truth_table, n), *held_walks(truth_table, n)]
    candidates = [stream, *map(_encode, walked)]
    candidates += map(_encode, _indexed(truth_table, n))
    candidates += map(_encode, map(_split, split_chains(truth_table, n)))
    return min(candidates, key=len)


def _indexed(truth_table: str, n: int) -> list[str]:
    """Return the programs that index stored answers, the packed words last."""
    used = essential_inputs(truth_table, n)
    projected = input_weights(truth_table, n)
    # A lone essential input is its own count.
    counted = projected if len(used) == 1 else counted_lookup(projected)
    lookups = [counted, *signed_lookups(projected)]
    forms = [_counted(found.table, found.weights) for found in lookups if found]
    if len(used) >= 2:
        forms.append(word_lookup(truth_table, n))
    return forms


def _split(tables: Sequence[str]) -> str:
    """Leave each table's answer in cell 0, which the next one reads first.

    What came before runs right of cell 0: ``r`` and its repeats step over its
    word after each ``d``, and a loop carries its answer home from an unknown
    cell (:func:`~esolangs.generation.projection.split_chains`).
    """
    found = min(_indexed(tables[0], _validate_truth_table(tables[0])), key=len)
    for before, table in pairwise(tables):
        over = "r"
        # ``t`` runs repeat to 3^k - 1 cells; four answers fill a word's cell.
        cells = len(before) // 4 + _MARGIN
        while 3 ** len(over) - 1 < cells:
            over += "t"
        *counts, words = _indexed(table, _validate_truth_table(table))
        # A count reads two right of its sum.
        forms = ["ll" + form for form in counts] + [words]
        second = min((form.replace("i", "", 1) for form in forms), key=len)
        first = found.removesuffix("o").replace("d", "d" + over)
        found = over + first + "adpsrlbd" + second
    return found


#: Cells :func:`_split` keeps clear of its first word, for its own frame.
_MARGIN = 6


def _last_pair(pair: str) -> str:
    """Read the last bit and print its image. On bits, ph sets one and sk negates."""
    zero, one = pair[0], pair[1]
    if zero == one:
        change = "ph" if zero == "1" else "z"
    else:
        change = "sk" if zero == "1" else ""
    return "i" + change + "o"


def _last_two(table: str) -> str:
    zero, one = table[:2], table[2:]
    if zero == one:
        return "i" + _last_pair(zero)
    if zero[0] == zero[1] and one[0] == one[1]:
        # Preserve the first bit at the origin while reading the second.
        return "irid" + ("sk" if zero[0] == "1" else "") + "o"
    branch = "ia" + _last_pair(one) + "eb" + _last_pair(zero)
    ones = table.count("1")
    if ones == 2:
        return branch
    # A singleton or its complement is a conjunction of two signed inputs.
    # When the first literal is false, v routes the next read into scratch.
    index = table.index("1" if ones == 1 else "0")
    product = "i" + "sk" * (index < 2) + "vri" + "sk" * (index % 2 == 0)
    product += "d" + "sk" * (ones == 3) + "o"
    return min(branch, product, key=len)


def _stream_tree(table: str, ids: tuple[tuple[int, ...], ...]) -> str:
    """Read at each split. The one arm halts before its loop can repeat."""
    n = len(ids) - 1
    parts: list[str] = []

    def emit(depth: int, index: int) -> None:
        if depth == n - 2:
            parts.append(_last_two(table[4 * index : 4 * index + 4]))
        elif depth == n - 1:
            parts.append(_last_pair(table[2 * index : 2 * index + 2]))
        else:
            left = 2 * index
            children = ids[depth + 1]
            parts.append("i")
            if children[left] != children[left + 1]:
                parts.append("a")
                emit(depth + 1, left + 1)
                parts.append("eb")
            emit(depth + 1, left)

    emit(0, 0)
    return _encode("".join(parts))


def _constant(n: int, bit: int) -> str:
    """Read n numbers into one cell via finite base-seven repetition, then print."""
    reads = []
    power = 0
    while n:
        n, digit = divmod(n, 7)
        reads.append(("c" * power + "i") * digit)
        power += 1
    return _encode("".join(reversed(reads)) + "z" + "ps" * bit + "o")


def _counted(outputs: str, weights: Sequence[int]) -> str:
    """Sum the weighted bits, then step the answer by the sum.

    Each read lands two right of the sum, and a counted one's loop drains it
    into the sum, its weight a step.

    The answer sits right of the sum, preset to ``outputs[0]``.  Level k of
    nested ``a s ... b`` runs only while the sum is at least k, takes one
    off and adds the profile's step at k; the deepest changing level zeroes
    the sum, so every loop exits after one pass.
    """
    n = len(outputs) - 1
    steps = [int(outputs[k]) - int(outputs[k - 1]) for k in range(1, n + 1)]
    depth = max(k for k in range(1, n + 1) if steps[k - 1])

    # ``p`` adds two and ``s`` takes one off.
    def add(amount: int) -> str:
        return "p" * -(-amount // 2) + "s" * (amount % 2 if amount > 0 else -amount)

    # A negative weight is taken off a sum that starts at all of them.
    code = [add(-sum(weight for weight in weights if weight < 0)), "r"]
    code += ("i" + (f"asll{add(weight)}rb" if weight else "") for weight in weights)
    code.append("ll")
    if outputs[0] == "1":
        code.append("rlpsl")
    code += ("as" + _STEP[step] for step in steps[:depth])
    code += ["z", "b" * depth + "rlo"]
    return "".join(code)


#: Add a profile step to the answer cell right of the sum, and return.
_STEP = {1: "rlpsl", -1: "rlsl", 0: ""}


def painfuck_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return painfuck(request.table)
