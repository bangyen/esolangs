"""Painfuck Boolean program generator: a tree, a word, a sum or a walk.

``i`` reads and ``o`` prints a *number*, so no program pays the ASCII offset.
The tree reads at each split: a set bit takes the arm that prints and halts
before its closing bracket, a zero skips to the other arm.  Its last input
becomes the answer in place.

A word stores eight answers a cell, and the address bits move along it
(:mod:`.lookup`, [ablations.countdown_20261225]).  A table of a signed sum steps a
preset answer through nested loops by the sum (:func:`_counted`).  Where few
states read the inputs one at a time, a loop walks them (:mod:`.walk`): n=12
two adjacent ones 74 chars (2026-12-26).

Size:
    O(T): at most eleven characters a cell of eight rows, and O(n) a fork.
    n=10 parity: 61 chars, n=10 random 1847: 785 chars.
    Constants: sum(d[k]*(k+1)) + 2 + 2b chars, d the base-seven digits of n.
"""

from collections.abc import Sequence

from esolangs.generation.helpers import (
    _validate_truth_table,
    subtree_ids,
)
from esolangs.generation.lookup import constant_output
from esolangs.generation.projection import (
    input_weights,
    readings,
    signed_lookups,
)
from esolangs.generation.requests import GenerationRequest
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
    candidates = [*walk_programs(truth_table, n)]
    for kept in readings(truth_table, n):
        candidates.append(_tree(truth_table, n - 1 - kept[-1]))
        candidates += word_lookup(truth_table, n, kept)
        signed = signed_lookups(input_weights(truth_table, n, essential=kept))
        candidates += (_counted(found.table, found.weights) for found in signed)
    return _encode(min(candidates, key=len))


#: What makes a bit the answer its pair of entries gives it.
_IMAGE = {"00": "z", "01": "", "10": "sk", "11": "ph"}


def _tree(table: str, unread: int) -> str:
    """Read at each split. The one arm halts before its loop can repeat.

    The last ``unread`` inputs, which the table ignores, land beside the answer.
    """
    table = table[:: 1 << unread]
    ids = subtree_ids(table)
    end = ("r" + "i" * unread + "d") * (unread > 0) + "o"

    def emit(depth: int, index: int) -> str:
        left = 2 * index
        if depth == len(ids) - 2:
            return "i" + _IMAGE[table[left : left + 2]] + end
        below = ids[depth + 1]
        if below[left] == below[left + 1]:
            return "i" + emit(depth + 1, left)
        one = emit(depth + 1, left + 1)
        return f"ia{one}eb{emit(depth + 1, left)}"

    return emit(0, 0)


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
