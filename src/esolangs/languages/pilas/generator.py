"""Pilas Boolean program generator: a decision tree on line one.

Line two idles in ``0{0}``, a loop that never exits, so only line one's
pointer can end the run.  Each node reads a byte, subtracts 48 to get the
bit ``b`` and runs ``:{Z2+1}1-:{O1+1}1-``: the first ``{`` enters only on
``b = 0`` and leaves a 2 behind, the second only on the one arm.  A subtree
says how many 0s it leaves, and the ``+`` that fold them into the flag follow
it.  A node whose halves are constants reads the rest, then prints its input's
byte, 97 minus it, or the constant.

The lookup (lookup.py) stores the table as digits on line one's stack and
counts on line two; it ships random tables from n=4.  Its Horner form
(horner.py) counts every input but the last as one number that line two sends
down to 0, a digit dropped per value; it ships most random tables at n=8 and 10.
A table few states answer
folds the bytes waiting on the stack into a state in a loop (walk.py; n=12 two
adjacent ones: 106 chars, 2026-12-26).  The first of equal lengths is kept.

Size:
    The lookup's length at most, 3T/8 + O(sqrt T), the same for every table
    that reads all its inputs;
    n=4 parity: 74 chars, n=8 random 1847: 263 chars,
    n=12 random 1847: 2,041 chars.
    Root constants retain every read: n+13+2b chars, 2n+15+4b steps;
    6n+14+bl(3n+10)+bl(n) written bits at most.
"""

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.pilas.horner import horner_lookup
from esolangs.languages.pilas.lookup import stored_lookup
from esolangs.languages.pilas.walk import looped_walk
from esolangs.runtime._program import Program

#: Pushes 48, the byte ``'0'``.
_ZERO_BYTE = "6:+:+:+"
#: Reads one input byte as its bit.
_READ = "," + _ZERO_BYTE + "-"
#: Reads one input byte and leaves a 0 for it, skipping the 48.
_DROP = ",:-"


def pilas(truth_table: str) -> str:
    """Build a Pilas program printing ``truth_table[row]`` for the inputs."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        # Every read stays on the stack, six bits each: nothing pops it.
        return "," * n + _print(bit) + "\n0{0}"
    # So do the ignored reads that come first.
    first, table = 0, truth_table
    while _ignores(table):
        first, table = first + 1, table[: len(table) // 2]
    code, _ = _tree(table, n - first)
    candidates = ["," * first + code + "\n0{0}"]
    candidates += filter(
        None,
        (
            stored_lookup(truth_table, n),
            looped_walk(truth_table, n),
            horner_lookup(truth_table, n),
        ),
    )
    return min(candidates, key=len)


def _print(bit: str) -> str:
    return _ZERO_BYTE + "1+" * int(bit) + "."


def _ignores(table: str) -> bool:
    """Say whether the first input leaves the answer as it is."""
    half = len(table) // 2
    return table[:half] == table[half:]


def _tree(table: str, left: int) -> tuple[str, int]:
    """Return the code over ``left`` inputs, and how many 0s it leaves."""
    halves = table[: len(table) // 2], table[len(table) // 2 :]
    zero, one = halves if left == 1 else map(constant_output, halves)
    if zero is not None and zero == one:
        return _DROP * left + _print(zero), left
    if zero is not None and one is not None:
        # The first input is the answer; the rest are folded into its byte as 0s.
        head = "," if zero == "0" else _ZERO_BYTE + ":+1+,-"
        return head + _DROP * (left - 1) + "+" * (left - 1) + ".", 0
    if _ignores(table):
        code, zeros = _tree(halves[0], left - 1)
        return _DROP + code, zeros + 1
    code = _READ
    for half, flag in zip(halves, "21", strict=True):
        below, zeros = _tree(half, left - 1)
        code += ":{" + below + "+" * zeros + flag + "+1}1-"
    return code, 1


def pilas_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return pilas(request.table)
