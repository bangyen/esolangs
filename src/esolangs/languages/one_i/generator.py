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
A sum of weighted inputs races the tree (:func:`_sums`): the weights are the
least of either sign whose sum decides the table, so ``a < b`` on five bits
each is 92 chars against 1,442, and the sum steps to the answer by its
changes.  Every table also races :func:`_shared`, a straight line that keeps
the index of the current distinct subtable on the stack and steps it once a
level.
From seven essential inputs it also races
:func:`~esolangs.languages.one_i.words.word_lookup`, a tree over words of at
most 16n rows, each one Gaussian integer read by a shared loop.
Where the leading inputs leave two tables, a program for which one leaves its
answer on the stack as the first input of the rest's (:func:`_split`).
A rest that splits again takes another.
A state machine (:func:`_walk`) also races them all: one step's text, called
once an input, O(k) commands a call for k states.  At n=12 two adjacent ones
take 86 chars against 453, contains 01011 233 against 1,478 and longest run
parity 1,135 against 4,623.  Another walk takes two numbers' bits in step
(:func:`_paired`): sharing a 1 takes 71 chars against 2,074.

Size:
    O(T); at most 4n + 4 steps as a tree, L on a straight line, O(n) with
    words; n=10 and: 36 chars, n=10 random 1847: 2,424 chars.
    Root constants: n + 5/3 chars and commands for zero/one.  The shared
    route pays per distinct subtable: two adjacent ones take 453 chars at
    n=12 (2,711 as a tree) and 625 at n=16 (18,753).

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
from collections import Counter
from collections.abc import Iterator, Sequence
from itertools import chain, pairwise, product

from esolangs.generation.algebraic import parity_bias
from esolangs.generation.helpers import (
    _validate_truth_table,
    subtable_levels,
    subtree_ids,
)
from esolangs.generation.machine import STATES, machine, numberings, paired
from esolangs.generation.projection import (
    SignedSum,
    counted_lookup,
    essential_inputs,
    input_weights,
    read_at,
    signed_sum,
    split_chains,
    weighted_sum,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.one_i.words import suffix_bits, word_lookup
from esolangs.runtime._program import Program

_CONSTANT = ("iic+", "ici*")


def one_i(truth_table: str) -> str:
    """Build a 1 + i program printing ``truth_table[row]`` for the inputs."""
    n = _validate_truth_table(truth_table)
    best = _branching(truth_table, n)
    if line := _straight(truth_table, n, len(best)):
        best = _keep_leading_reads(line)
    for tables in split_chains(truth_table, n):
        best = min(best, _split(tables), key=len)
    walks = [_walk(truth_table, n, len(best)), *_paired(truth_table, n)]
    return min([best, *filter(None, walks)], key=len)


def _branching(truth_table: str, n: int) -> str:
    """The shorter of the tree and the word lookup; both leave functions behind."""
    # The tree may yet lose leading drops the other routes must keep.
    found = [_tree(truth_table, n), *_words(truth_table, n)]
    return min(map(_keep_leading_reads, found), key=len)


def _straight(truth_table: str, n: int, limit: int) -> str | None:
    """The shortest program under ``limit`` that leaves no function behind.

    It still drops the ignored reads that open it.
    """

    def size(program: str) -> int:
        return len(_keep_leading_reads(program))

    best = min(_sums(truth_table, n, limit), key=size, default=None)
    if best is not None and size(best) >= limit:
        best = None
    return _shared(truth_table, limit if best is None else size(best)) or best


def _split(tables: Sequence[str]) -> str:
    """Run each table's program less its ``p``, then the next's on its answer.

    ``)`` keeps the answer at the bottom, below whatever a tree leaves, and
    ``(`` stands for the next one's first read, whose tree pushes its
    functions before that.  Straight lines pass it on as it is.
    """
    lead, line = "", None
    for table in tables:
        n = len(table).bit_length() - 1
        second = _branching(table, n)
        after = _straight(table, n, 2 * len(second))
        if not lead:
            lead, line = second, after
        else:
            at = depth = 0
            while second[at] != "B" or depth:
                depth += (second[at] == "[") - (second[at] == "]")
                at += 1
            lead = f"{lead.replace('p', '')}){second[:at]}({second[at + 1 :]}"
            line = line and after and line.replace("p", "") + after.replace("B", "", 1)
        if line:
            # Only the whole line's opening reads may go unused.
            whole = _keep_leading_reads(line) if table is tables[-1] else line
            lead = min(lead, whole, key=len)
    return lead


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


def _sums(truth_table: str, n: int, limit: int) -> Iterator[str]:
    """Yield programs that weigh each bit and read the answer off the sum.

    Both weighings run, each as it is and negated: the least weights of
    either sign (:func:`~esolangs.generation.projection.signed_sum`), and a
    digit a class of inputs the table cannot tell apart.  Neighbours of one
    weight share a multiplication
    (:func:`~esolangs.generation.projection.weighted_sum`).  A sum whose
    changes alone reach ``limit`` is skipped.
    """
    used = essential_inputs(truth_table, n)
    m = len(used)
    if m < 2:
        return
    table = read_at(truth_table, used, n)
    found = [signed_sum(table, m)]
    if classes := counted_lookup(input_weights(table, m)):
        found.append(SignedSum(classes.weights, 0, classes.table))
    for weights, low, outputs in filter(None, found):
        # A change is ``:k<)``, and k is at least three characters.
        if 6 * sum(a != b for a, b in pairwise(outputs)) >= limit:
            continue
        for sign in (1, -1):
            placed = {i: sign * w for i, w in zip(used, weights, strict=True)}
            reads = weighted_sum(
                [placed.get(i, 0) for i in range(n)],
                lambda factor: _number(factor) + "*",
                read="B",
                skip="B$",
            )
            first = low if sign > 0 else 1 - low - len(outputs)
            for answer in _answers(outputs[::sign], first):
                yield reads + answer + "p"


def _answers(outputs: str, low: int) -> Iterator[str]:
    """Yield codes taking ``[v]`` to ``[outputs[v - low]]``.

    :func:`_step`'s sum; or, past one change, each change leaves ``[v >= k]``
    at the bottom, and the parity of their sum flips ``outputs[0]`` as
    :func:`_parity_reader` does.
    """
    yield _step([int(answer) for answer in outputs], low)
    changes = [k for k, (a, b) in enumerate(pairwise(outputs), low + 1) if a != b]
    if len(changes) > 1:
        code = "".join(":" + _number(k) + "<)" for k in changes)
        sign = "<" if outputs[0] == "0" else ">"
        yield code + "$" + "+" * (len(changes) - 1) + "ii*%^::+" + sign


def _step(child: list[int], low: int = 0, add: str = "+") -> str:
    """Take a stack ``[v]`` to ``[child[v - low]]``: a sum of steps at each change.

    A rise of d at k adds ``d [v >= k]`` (``<`` against k); a fall adds
    ``|d| [v <= k-1]`` (``>``) and moves -|d| into the constant.  Each step
    but the last works on a copy of v and rolls its term to the bottom.  ``add``
    is ``(+`` where something lies below v, to roll each term back first.
    """
    constant, terms = child[0], []
    for k, (before, after) in enumerate(pairwise(child), low + 1):
        rise = after - before
        if rise > 0:
            terms.append(_number(k) + "<" + ("" if rise == 1 else _number(rise) + "*"))
        elif rise < 0:
            terms.append(
                _number(k - 1) + ">" + ("" if rise == -1 else _number(-rise) + "*")
            )
            constant += rise
    if not terms:
        return "$" + _number(constant)
    code = "".join(":" + term + ")" for term in terms[:-1]) + terms[-1]
    code += add * (len(terms) - 1)
    return code + (_number(constant) + "+" if constant else "")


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


def _walk(truth_table: str, n: int, limit: int) -> str | None:
    """Return the shortest walk of a state machine, one step's text for all inputs.

    The step is a function below the state: ``)`` rolls it under, the read
    and :func:`_step` take s to the next state, and ``(`` brings it back, so
    ``i?`` runs it once more, 2 chars an input.  ``B$`` drops an ignored
    one.  The next state is read off ``2s + b``, or ``s + kb`` where that has
    fewer changes (1,135 chars against 1,302, longest run parity, n=12).
    """
    used = essential_inputs(truth_table, n)
    if not used:
        return None
    # A state past the first is another target, so a change: ten chars or more.
    states = min(STATES, limit // 10 + 1)
    found = machine(read_at(truth_table, used, n), states)
    if found is None:
        return None
    calls = "".join("i?" if i in used else "B$" for i in range(n))
    best = None
    for numbered in numberings(found):
        k = len(numbered.answers)
        zero, one = numbered.moves
        # A move no row makes takes the other's state, adding no change.
        zeros = [b or 0 if a is None else a for a, b in zip(zero, one, strict=True)]
        ones = [a if b is None else b for a, b in zip(zeros, one, strict=True)]
        answers = [int(bool(answer)) for answer in numbered.answers]
        tail = "(]" + calls + "$" + _step(answers) + "p"
        for read, child in (
            (":+B+", [to for pair in zip(zeros, ones, strict=True) for to in pair]),
            ("B" + _number(k) + "*+", zeros + ones),
        ):
            body = read + _step(child, add="(+")
            program = _number(numbered.start) + "[)" + body + tail
            if best is None or len(program) < len(best):
                best = program
    return best


def _paired(truth_table: str, n: int) -> Iterator[str]:
    """Yield the walks that take two numbers' bits in step.

    ``B(:)`` stores a first bit at the bottom and brings the step back up, so
    ``(i?`` runs it on the state over the first number's next bit, a below, and
    reads the second's, b.  The next state is read off ``4s + 2a + b``, or
    ``3s + a + b`` where no state tells 01 from 10.
    """
    if (found := paired(truth_table, n)) is None:
        return
    moves = [*zip(*found.moves, strict=True)]
    answers = [*map(bool, found.answers)]
    half = n // 2
    alike = all(None in row[1:3] or row[1] == row[2] for row in moves)
    uses = Counter(to for row in moves for to in row)
    states = range(len(answers))
    ages: Counter[int | None] = Counter({state: state for state in states})
    for first, by, sign in product((False, True), (uses, ages), (1, -1)):
        old = sorted(states, key=lambda s: (answers[s] == first, sign * by[s]))
        code: dict[int | None, int] = {state: at for at, state in enumerate(old)}
        rows = [[code.get(to) for to in moves[state]] for state in old]
        reads = [("$:+(+:+B+", rows)]
        if alike:
            merged = [[a, c if b is None else b, d] for a, b, c, d in rows]
            reads.append(("$::++(+B+", merged))
        for read, taken in reads:
            child: list[int] = []
            for to in chain.from_iterable(taken):
                # A move no row makes takes the one before, adding no change.
                child.append(to if to is not None else child[-1] if child else 0)
            step = "[" + read + _step(child, add="(+") + "]"
            program = step + "B(:)" * half + "$" + _number(code[0]) + "(i?" * half
            yield program + _step([int(answers[state]) for state in old]) + "p"


def _number(k: int) -> str:
    """Push an integer: zero, or 1 or -1 doubled and stepped by binary digit."""
    if k == 0:
        return _CONSTANT[0]
    one = "ici*" if k > 0 else "ii*"
    return one + "".join(
        ":+" + (one + "+" if bit == "1" else "") for bit in bin(abs(k))[3:]
    )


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
