"""Pilas Boolean program generator: a decision tree on line one.

Line two idles in ``0{0}``, a loop that never exits, so only line one's
pointer can end the run.  Each node reads a byte, subtracts 48 to get the
bit ``b`` and runs ``:{Z+2+1}1-:{O+1+1}1-``: the first ``{`` enters only
on ``b = 0`` and leaves a 2 behind, the second only on the one arm. Before
shortening, each nested subtree pushes one 0; ``+`` folds it into the flag and
each node, like each leaf, leaves one 0 for its parent.  A span whose
halves are opposite constants reads the rest, then prints its first input's
byte, or 97 minus it. Adjacent zero-push/add identities are omitted.
A symmetric table races a sum of its bits, then a zero test per count, the
sum 1 less at each, that prints that count's output (:func:`_counted`); it is
shorter than the tree for every symmetric table from n=4.  Inputs the table
cannot tell apart otherwise share a weight in the sum, one test a count a
class.  A negative weight is subtracted.
The shared route (shared.py) holds the subtable id on line one's stack and merges points
with equal children.  The lookup (lookup.py) stores the table as digits on
line one's stack and counts on line two; it ships random tables from n=5.
A table few states answer folds the bytes waiting on the stack into a state in
a loop (walk.py; n=12 two adjacent ones: 411 -> 104 chars).
All five race, the first of equal lengths kept.  Where the leading inputs
leave only two tables, a shared route finds which and a lookup reads that bit
first.

Size:
    At worst 20 and 53 chars at n=1, 2, then the lookup's length, 3T/8 +
    O(sqrt T), the same for every table that reads all its inputs;
    n=4 parity: 74 chars, n=12 random 1847: 2,547 chars.
    A shared merge is ``:c-{w+1}`` or ``g-:{w+1}`` plus two literals, ``2m - m'`` a
    level of ``m`` subtables with ``m'`` children: poly n on narrow
    tables (mod3_narrow n=16: 547 chars against the tree's 1,157,788)
    and 0.35 of the tree on random tables at n=6, 0.17 by n=14.
    Root constants retain every read: n+13+2b chars, 2n+15+4b steps;
    6n+14+bl(3n+10)+bl(n) written bits at most.
    A random table by count over two interleaved classes of six:
    1,953 -> 1,112 chars.

Decisions:
    The tree writes a repeated subtree once per place it is reached; the
    shared route reaches it once by value instead of by position.
    Residues fold with ``+``, not ``~``: a moved value would land on line
    two's stack, where its ``{`` would pop it instead of its own 0.
"""

from collections.abc import Sequence

from esolangs.generation.helpers import (
    _validate_truth_table,
    copy_chain,
    subtree_ids,
)
from esolangs.generation.lookup import constant_output
from esolangs.generation.projection import (
    counted_lookup,
    essential_inputs,
    input_weights,
    signed_lookups,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.pilas.lookup import lookup_pilas, split_pilas
from esolangs.languages.pilas.shared import shared_pilas
from esolangs.languages.pilas.walk import walk_pilas
from esolangs.runtime._program import Program

#: Pushes 48, the byte ``'0'``.
_ZERO_BYTE = "6:+:+:+"
#: Reads one input byte as its bit.
_READ = "," + _ZERO_BYTE + "-"
#: Reads one input byte and leaves a 0 for it, skipping the 48.
_DROP = ",:-"
#: Pushes 97 = 48 + 49, so ``97 - byte`` is the other bit's byte.
_NINETY_SEVEN = _ZERO_BYTE + ":+1+"


def pilas(truth_table: str) -> str:
    """Build a Pilas program printing ``truth_table[row]`` for the inputs."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        # Every read stays on the stack, six bits each: nothing pops it.
        bump = "1+" if bit == "1" else ""
        return "," * n + _ZERO_BYTE + bump + ".\n0{0}"
    candidates = [_tree(truth_table, n)]
    used = essential_inputs(truth_table, n)
    projected = input_weights(truth_table, n)
    # A lone essential input is its own count.
    counted = projected if len(used) == 1 else counted_lookup(projected)
    if counted is not None:
        candidates.append(_counted(counted.table, counted.weights))
    # The way round whose first weight is positive starts the sum.
    candidates += [
        _counted(signed.table, signed.weights)
        for signed in signed_lookups(projected)
        if next(filter(None, signed.weights)) > 0
    ]
    shared = shared_pilas(truth_table)
    assert shared is not None  # None only for a constant table
    candidates.append(shared)
    if (lookup := lookup_pilas(truth_table)) is not None:
        candidates.append(lookup)
    candidates += split_pilas(truth_table)
    if (walk := walk_pilas(truth_table, n)) is not None:
        candidates.append(walk)
    # min keeps the first of equal lengths, so the walk only where shorter.
    return _keep_leading_reads(min(candidates, key=len))


def _keep_leading_reads(program: str) -> str:
    """Leave the ignored reads that open line one as raw bytes.

    They sit below everything the rest of the program pushes, so ``:-``
    need not zero them; the ``+`` folding each in runs after the print.
    """
    count = 0
    while program.startswith(_DROP, count * len(_DROP)):
        count += 1
    return "," * count + program[count * len(_DROP) :]


def _number(k: int) -> str:
    """Push ``k >= 1`` from digits: nines, then the rest, added."""
    nines, rest = divmod(k, 9)
    digits = ["9"] * nines + ([str(rest)] if rest else [])
    return digits[0] + "".join(digit + "+" for digit in digits[1:])


def _counted(outputs: str, weights: Sequence[int]) -> str:
    """Sum the weighted bits, then let each count's test print its output.

    ``:{`` enters only when the sum is 0 and ``1-`` follows each test, so the
    k-th enters when it began at k; the body prints that output's byte and
    pushes 1, which the reentered ``{`` pops to leave.  Exactly one test prints.
    A negative weight is subtracted, the most they take away added after the
    last read.
    """
    # ``,:-`` leaves a zero: past the first counted read it is added in.
    first = next(i for i, weight in enumerate(weights) if weight)
    code = [
        (_READ + copy_chain(abs(weight), "+") if weight else _DROP)
        + (("-" if weight < 0 else "+") if i > first else "")
        for i, weight in enumerate(weights)
    ]
    if low := -sum(weight for weight in weights if weight < 0):
        code.append(_number(low) + "+")
    tests = ":{" + _ZERO_BYTE + ".1}", ":{" + _ZERO_BYTE + "1+.1}"
    code.append("1-".join(tests[bit == "1"] for bit in outputs))
    return "".join(code) + "\n0{0}"


def _tree(truth_table: str, n: int) -> str:
    """The decision tree on line one, line two idling."""
    ids = subtree_ids(truth_table)
    parts: list[str] = []

    def emit(depth: int, slot: int) -> None:
        node = ids[depth][slot]
        if node < 2:
            left = n - depth
            bump = "1+" if node else ""
            parts.append(_DROP * left + _ZERO_BYTE + bump + ".0" + "+" * left)
            return
        zero, one = ids[depth + 1][2 * slot : 2 * slot + 2]
        if zero < 2 and one < 2:
            # The first input is the answer: read the rest away (each folds
            # into it as 0), then print its byte, or 97 minus it.
            rest = n - depth - 1
            head = "," if not zero else _NINETY_SEVEN + ",-"
            parts.append(head + _DROP * rest + "+" * rest + ".0")
            return
        if zero == one:
            # An ignored input is still read, then zeroed and folded away.
            parts.append(_DROP)
            emit(depth + 1, 2 * slot)
            parts.append("+")
            return
        parts.append(_READ + ":{")
        emit(depth + 1, 2 * slot)
        parts.append("+2+1}1-:{")
        emit(depth + 1, 2 * slot + 1)
        parts.append("+1+1}1-")

    emit(0, 0)
    # A child's zero residue followed by + is an identity. Cancel in one
    # pass; repeated replacement is quadratic on nested 00++ spellings.
    line: list[str] = []
    for part in parts:
        for char in part:
            if char == "+" and line and line[-1] == "0":
                line.pop()
            else:
                line.append(char)
    return "".join(line) + "\n0{0}"


def pilas_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return pilas(request.table)
