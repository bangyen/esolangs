"""1 + i Boolean program generator: a decision tree of function literals.

A node pushes its 0- and 1-child as function literals, reads its bit with
``B`` and lets ``?`` invoke one.  ``?`` leaves both literals on the stack, and
nothing ever returns to them, so they are left there.  A node whose halves
agree (``subtree_ids``) reads its bit and drops it: ``B$`` then the child.  A
nested constant subtable reads its bits with bare ``B``, then prints ``iic+`` (0) or
``ici*`` (1); a last-level node prints ``b`` or ``1 - b`` (``b > 0``), and a
node of two constants reads both bits, drops the last and prints that.
Two-input tails use products, zero-on-true comparisons, or (-1) to the
input sum. Projected parity uses that sum directly; integer powers stay exact.
A symmetric table races the sum against its profile's changes
(:func:`_counted`), shorter on 508 of 510 symmetric tables at n=8; so does
one symmetric on its essential inputs, dropping the others' reads.  Inputs
the table cannot tell apart otherwise share a weight, and their weighted sum
steps to the answer by a count a class: the even inputs' count above the odd
ones' at n=10 is 337 chars against 1,011, a table no named witness reaches.
Every
table also races :func:`_shared`, a straight line that keeps the index of
the current distinct subtable on the stack and steps it once a level.
From seven essential inputs it also races
:func:`~esolangs.languages.one_i.words.word_lookup`, a tree over words of at
most 16n rows, each one Gaussian integer read by a shared loop.

Size:
    O(T); at most 4n + 4 steps as a tree, L on a straight line, O(n) with
    words; n=10 and: 36 chars, n=10 random 1847: 2,424 chars.
    Root constants: n + 5/3 chars and commands for zero/one.  The shared
    route pays per distinct subtable: on a narrow mod-3 counter 790 chars
    at n=12 (15,694 as a tree) and 1,089 at n=16 (251,214); at n=8 its
    two classes of inputs sum to 413.

Decisions:
    The tree shares no other repeat: a deeper function needs a whole-stack
    roll.  The shared route has no functions at all.
    A constant drains with bare ``B`` before ``p``: nothing reads the stack
    after it, so bare ``B`` replaces ``B$`` (2n+5 -> n+5 a table).  Output
    follows the last read; printing first was 1 char shorter on a constant
    pair.  Leaving the literals makes the stack grow two a level (workspace,
    not size).
"""

import re
from itertools import pairwise

from esolangs.generation.algebraic import parity_bias
from esolangs.generation.helpers import (
    _validate_truth_table,
    subtable_levels,
    subtree_ids,
)
from esolangs.generation.lookup import counted_outputs
from esolangs.generation.projection import (
    counted_lookup,
    essential_inputs,
    input_weights,
    read_at,
    weighted_sum,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.one_i.words import suffix_bits, word_lookup
from esolangs.runtime._program import Program

_CONSTANT = ("iic+", "ici*")


def one_i(truth_table: str) -> str:
    """Build a 1 + i program printing ``truth_table[row]`` for the inputs."""
    n = _validate_truth_table(truth_table)
    best = min([_unshared(truth_table, n), *_words(truth_table, n)], key=len)
    return _keep_leading_reads(_shared(truth_table, len(best)) or best)


def _keep_leading_reads(program: str) -> str:
    """Leave ignored reads that open the program or a ``[ ]`` body undropped.

    Their values sit below everything the rest of that body pushes and
    pops, so ``B$`` -> ``B`` there; one after a live read would land on top
    (``BB$p`` -> ``BBp`` prints it).  ``%``, ``(`` and ``)`` reach the
    bottom, so a program using them keeps every ``$``.
    """
    if {"%", "(", ")"} & set(program):
        return program
    return re.sub(r"(?:^|(?<=\[))(?:B\$)+", lambda m: "B" * (len(m[0]) // 2), program)


def _words(truth_table: str, n: int) -> list[str]:
    """Return the word lookup from seven essential inputs, where it first wins."""
    used = essential_inputs(truth_table, n)
    if len(used) < 7:
        return []
    gaps = [b - a - 1 for a, b in pairwise([-1, *used, n])]
    table = read_at(truth_table, used, n)
    return [word_lookup(table, gaps, suffix_bits(len(used)))]


def _unshared(truth_table: str, n: int) -> str:
    """Return the tree, or the count when shorter."""
    tree = _tree(truth_table, n)
    used = essential_inputs(truth_table, n)
    outputs = counted_outputs(read_at(truth_table, used, n), len(used))
    if outputs is None:
        # The tree may yet lose leading drops the stepped sum must keep.
        classed = _classed(truth_table, n) or tree
        return min(tree, classed, key=lambda code: len(_keep_leading_reads(code)))
    # Symmetric on the inputs it reads: an ignored one is read and dropped.
    reads = "".join("B" if i in used else "B$" for i in range(n))
    return min(tree, _counted(outputs, reads), key=len)


def _classed(truth_table: str, n: int) -> str | None:
    """Sum each bit times its class's weight and step the sum to its answer.

    Inputs the table cannot tell apart share a weight, so the sum indexes
    the answers by a count a class and :func:`_step` maps it; None when no
    two inputs interchange.  Neighbours of one weight share a multiplication
    (:func:`~esolangs.generation.projection.weighted_sum`).
    """
    lookup = counted_lookup(input_weights(truth_table, n))
    if lookup is None:
        return None
    code = weighted_sum(
        lookup.weights, lambda factor: _number(factor) + "*", read="B", skip="B$"
    )
    return code + _step([int(answer) for answer in lookup.table]) + "p"


def _signed(k: int) -> str:
    """Push an integer: ``ii*`` is -1."""
    return _number(k) if k >= 0 else _number(-k) + "ii**"


def _step(child: list[int]) -> str:
    """Take a stack ``[v]`` to ``[child[v]]``: a sum of steps at each change.

    A rise of d at k adds ``d [v >= k]`` (``<`` against k); a fall adds
    ``|d| [v <= k-1]`` (``>``) and moves -|d| into the constant.  Each step
    but the last works on a copy of v and rolls its term to the bottom.
    """
    constant, terms = child[0], []
    for k in range(1, len(child)):
        rise = child[k] - child[k - 1]
        if rise > 0:
            terms.append(_number(k) + "<" + ("" if rise == 1 else _number(rise) + "*"))
        elif rise < 0:
            terms.append(
                _number(k - 1) + ">" + ("" if rise == -1 else _number(-rise) + "*")
            )
            constant += rise
    if not terms:
        return "$" + _signed(constant)
    code = "".join(":" + term + ")" for term in terms[:-1]) + terms[-1]
    code += "+" * (len(terms) - 1)
    return code + (_signed(constant) + "+" if constant else "")


def _shared(truth_table: str, limit: int) -> str | None:
    """Step a distinct-subtable index a level, if shorter than ``limit``.

    The stack holds only the index s of the current subtable.  A level reads
    b into ``v = 2s + b`` (``:+B+``) and :func:`_step` maps v to the child's
    index; the last level maps it to the answer, which ``p`` prints.  Where
    a level has one subtable, s is dropped and read afresh (``$B``); where
    the next has one, v is left as it is.  No function is pushed, so every
    command runs once.  Building stops once the text reaches ``limit``.
    """
    levels, leaves = subtable_levels(truth_table)
    n = len(levels)
    code, length = [], 0
    for depth, pairs in enumerate(levels):
        part = ("$B" if depth else "B") if len(pairs) == 1 else ":+B+"
        child = [j for pair in pairs for j in pair]
        if depth == n - 1:
            part += _step([leaves[j] for j in child]) + "p"
        elif len(levels[depth + 1]) > 1:
            part += _step(child)
        code.append(part)
        length += len(part)
        if length >= limit:
            return None
    return "".join(code)


_ONE = "ici*"


def _number(k: int) -> str:
    """Push ``k >= 0``: zero, or one doubled and incremented by binary digit."""
    if k == 0:
        return _CONSTANT[0]
    code = _ONE
    for bit in bin(k)[3:]:
        code += ":+" + (_ONE + "+" if bit == "1" else "")
    return code


def _counted(outputs: str, reads: str) -> str:
    """Sum the bits and answer by which profile changes the sum has passed.

    One change at k is ``[S >= k]`` (``<`` against k) or its complement
    (``>`` against k - 1).  Otherwise each change leaves ``[S >= k]`` at the
    bottom, and the parity of their sum flips ``outputs[0]`` as
    :func:`_parity_reader` does.  ``reads`` reads every input, dropping the
    ignored ones.
    """
    n = len(outputs) - 1
    changes = [k for k in range(1, n + 1) if outputs[k] != outputs[k - 1]]
    code = reads + "+" * (n - 1)
    if len(changes) == 1:
        if outputs[0] == "0":
            return code + _number(changes[0]) + "<p"
        return code + _number(changes[0] - 1) + ">p"
    code += "".join(":" + _number(k) + "<)" for k in changes)
    sign = "<" if outputs[0] == "0" else ">"
    return code + "$" + "+" * (len(changes) - 1) + "ii*%^::+" + sign + "p"


def _tree(truth_table: str, n: int) -> str:
    """The table's decision tree of function literals, or its parity sum."""
    if truth_table == "1" * len(truth_table):
        # A duplicated real value makes `>` false, whose specified value is one.
        return "B" * n + ":>p"
    # [ablations.parity_reader_20261102]: named exact arithmetic, no library.
    # [ablations.canonical_projection_20261102]: physical reads stay ordered.
    used = essential_inputs(truth_table, n)
    if not used:
        return "B" * n + _CONSTANT[0] + "p"
    reduced = read_at(truth_table, used, n)
    m = len(used)
    parity = _parity_reader(reduced, used, n)
    if parity is not None:
        return parity
    ids = subtree_ids(reduced)

    out: list[str] = []

    def node(depth: int, k: int) -> None:
        sub = ids[depth][k]
        previous = used[depth - 1] + 1 if depth else 0
        if sub < 2:
            out.append("B" * (n - previous) + _CONSTANT[sub] + "p")
            return
        out.append("B$" * (used[depth] - previous))
        zero, one = ids[depth + 1][2 * k], ids[depth + 1][2 * k + 1]
        if depth == m - 1:
            reads = "B" + "B$" * (n - used[-1] - 1)
            out.append(reads + ("p" if zero == 0 else "iic+>p"))
            return
        if depth == m - 2:
            reads = (
                "B" + "B$" * (used[-1] - used[-2] - 1) + "B" + "B$" * (n - used[-1] - 1)
            )
            if zero < 2 and one < 2:
                out.append(reads + "$" + ("p" if zero == 0 else "iic+>p"))
                return
        if zero == one:
            out.append("B$")
            node(depth + 1, 2 * k)
            return
        # [ablations.direct_two_input_20261102]: derive the terminal Boolean.
        if depth == m - 2:
            code = _two_input(reduced[4 * k : 4 * k + 4])
            out.append(code.replace("BB", reads, 1))
            return
        # Emit once: recursively concatenating whole children costs O(T*n).
        out.append("[")
        node(depth + 1, 2 * k)
        out.append("][")
        node(depth + 1, 2 * k + 1)
        out.append("]B?")

    node(0, 0)
    return "".join(out)


_NEGATE = "::+<"


def _two_input(block: str) -> str:
    """Derive a two-bit minterm, its complement, or parity, without a table."""
    ones = block.count("1")
    if ones == 2:
        assert block in ("0110", "1001")
        return "ii*BB+^::+" + ("<" if block[0] == "0" else ">") + "p"
    point = block.index("1" if ones == 1 else "0")
    if point == 3:
        code = "BB*"
    elif point in (1, 2):
        code = "BB" + ("<" if point == 1 else ">")
    else:
        code = "BB+" + _NEGATE
    if (ones == 3) != (point in (1, 2)):
        code += _NEGATE
    return code + "p"


def _parity_reader(t: str, used: list[int], n: int) -> str | None:
    """Evaluate projected parity as (-1) to the input sum, draining ignored bits."""
    if not used:
        return None
    reads = "".join("B" if i in used else "B$" for i in range(n))
    if len(used) == 1:
        return reads + ("p" if t[0] == "0" else "iic+>p")
    bias = parity_bias(t)
    if bias is None:
        return None
    return (
        "ii*"
        + reads
        + "+" * (len(used) - 1)
        + "^::+"
        + ("<" if bias == 0 else ">")
        + "p"
    )


def one_i_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return one_i(request.table)
