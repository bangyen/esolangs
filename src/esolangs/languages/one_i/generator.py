"""1 + i Boolean program generator: a decision tree of function literals.

A node pushes its 0- and 1-child as function literals, reads its bit with ``B``
and lets ``?`` invoke one.  ``?`` leaves both literals on the stack, and nothing
returns to them.  A leaf reads the last input and leaves it, its complement or a
constant (:data:`_PAIRS`), takes the last two by arithmetic (:data:`_FOURS`), or
is a word: many rows as one Gaussian integer, under one loop that finds the row's
digit (:func:`_worded`).
A table that a signed sum of the inputs decides is a straight line
(:func:`_summed`), and one that few states answer runs one step's text once an
input (:func:`_walked`).

Size:
    O(T); at most 4n + 4 steps as a tree and a word's loop, O(n) as a walk;
    n=10 and: 36 chars, n=10 random 1847: 2,546 chars.

Decisions:
    The tree shares no other repeat: a deeper function needs a whole-stack
    roll.  Retired for the bar of 10%, priced on what stays: two tables in turn
    0.9%, parity as a power 6.7% and two numbers' bits in step 0.3%, each on one
    table; the walk's other numberings and reads 4.0%, shared factors in a sum 2.5%,
    a word's digits chosen by their cost 3.7% on random tables, the distinct
    subtables' index stepped a level nothing.
"""

from itertools import pairwise

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import machine
from esolangs.generation.projection import essential_inputs, read_at, signed_sum
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

_CONSTANT = {"0": "iic+", "1": "ici*"}
#: 1 where the value on top, never negative, is 0, and 0 elsewhere.
_NOT = "::+<"
#: Read one input and leave its answer of two.
_PAIRS = {"00": "B$iic+", "01": "B", "10": "B" + _NOT, "11": "B$ici*"}
#: Turn two inputs into their answer of four; ``<`` and ``>`` leave 0 where they
#: hold.  Tables with equal halves are left out.
_FOURS = {
    "0001": "*",
    "1110": "*" + _NOT,
    "1000": "+" + _NOT,
    "0111": _NOT + "<",
    "1011": "<",
    "0100": "<" + _NOT,
    "1101": ">",
    "0010": ">" + _NOT,
    "0011": "$",
    "1100": "$" + _NOT,
    "0110": "ii**+:*",
    "1001": "ii*++:*",
}
#: Inputs a word is read by: a step more or less is within 3% at 12 inputs.
_WORD = 7


def one_i(truth_table: str) -> str:
    """Build a 1 + i program printing ``truth_table[row]`` for the inputs."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        # A value is not greater than its copy, and ``>`` leaves 1 where it fails.
        return "B" * n + (":>" if bit == "1" else _CONSTANT[bit]) + "p"
    used = essential_inputs(truth_table, n)
    table = read_at(truth_table, used, n)
    programs = [
        _tree(table, used, n),
        _worded(table, used, n),
        _summed(table, used, n),
        _walked(table, used, n),
    ]
    return min((program for program in programs if program is not None), key=len) + "p"


def _tree(table: str, used: list[int], n: int) -> str:
    """Leave the answer to the inputs ``used``, having read every one of ``n``."""
    skips = ["B$" * (b - a - 1) for a, b in pairwise([-1, *used, n])]

    def node(depth: int, rows: str) -> str:
        if (bit := constant_output(rows)) is not None:
            # Nothing reads what lies below, so these reads are not dropped.
            return (
                "B" * (used[-1] - (used[depth - 1] if depth else -1)) + _CONSTANT[bit]
            )
        skip = skips[depth]
        if len(rows) == 2:
            return skip + _PAIRS[rows]
        if (code := _arithmetic(rows)) is not None:
            return f"{skip}B{skips[depth + 1]}B{code}"
        half = len(rows) // 2
        zero, one = rows[:half], rows[half:]
        if _agree(zero, one):
            return skip + "B$" + node(depth + 1, zero)
        return f"{skip}[{node(depth + 1, zero)}][{node(depth + 1, one)}]B?"

    return node(0, table) + skips[-1]


def _agree(zero: str, one: str) -> bool:
    return zero == one


def _arithmetic(rows: str) -> str | None:
    """Return the code for four rows, or None for more or for equal halves."""
    return _FOURS.get(rows)


def _worded(table: str, used: list[int], n: int) -> str | None:
    """Leave the answer by a tree over words, or None for a small table."""
    k = min(_WORD, len(used) - 1)
    if k < 2:
        return None
    skips = ["B$" * (b - a - 1) for a, b in pairwise([-1, *used, n])]
    high = len(used) - k

    def node(depth: int, rows: str) -> str:
        if depth == high:
            return _word(rows)
        half = len(rows) // 2
        zero, one = rows[:half], rows[half:]
        if _agree(zero, one):
            return skips[depth] + "B$" + node(depth + 1, zero)
        return f"{skips[depth]}[{node(depth + 1, zero)}][{node(depth + 1, one)}]B?"

    *index, last, end = skips[high:]
    one = _CONSTANT["1"]
    return (
        node(0, table)
        # The digit's index goes on top of the word.
        + ")"
        + ":+".join(skip + "B" + "+" * (i > 0) for i, skip in enumerate(index))
        # Twice the real part of the word or of -i times it, below 2 once over 2^H.
        + f"{last}(icB^*:c+{end}{one}:+/{':*' * (k - 1)}*))"
        # Drop the top digit and double, until the one wanted leads.
        + f"[(({one}<][((:{one}<ii**+:+)ii*+:)?](:)?"
    )


def _word(rows: str) -> str:
    """Push ``2H`` rows as one number: digit ``2^(H-1-k)`` holds two of them.

    Row ``2k`` is its real part and row ``2k + 1`` its imaginary one.  ``i+`` is
    the one cheap addition, so the number so far is turned (``i*``) or reflected
    (``c``) until that adds the digit due.
    """
    code = ""
    # What ``i+`` adds now, and what it would after ``i*``.
    now: complex = 0
    then: complex = 0

    def turn(want: complex) -> str:
        nonlocal now, then
        moves = ""
        if want not in (now, -now):
            moves, now, then = "i*", then, -now
        if want != now:
            moves, now = moves + "c", want
        return moves

    for real, imaginary in zip(_signed(rows[::2]), _signed(rows[1::2]), strict=True):
        if code:
            code += ":+"
        due = [digit for digit in (real, imaginary * 1j) if digit]
        for digit in sorted(due, key=lambda digit: digit not in (now, -now)):
            if code:
                code += turn(digit) + "i+"
            else:
                code, now, then = "i", digit, 1j if digit.real else 1
    if not code:
        return _CONSTANT["0"]
    return code + turn(1j) + ("" if then == 1 else "ci*i*")


def _signed(bits: str) -> list[int]:
    """Return the non-adjacent form, digits 0, 1 and -1, one more than ``bits``."""
    value = int(bits, 2)
    plus, minus = (3 * value & ~value) >> 1, (value & ~(3 * value)) >> 1
    return [(plus >> k & 1) - (minus >> k & 1) for k in reversed(range(len(bits) + 1))]


def _summed(table: str, used: list[int], n: int) -> str | None:
    """Weigh the inputs and step the sum to the answer, or None without a sum."""
    if (found := signed_sum(table, len(used))) is None:
        return None
    weights = dict(zip(used, found.weights, strict=True))
    reads = []
    for i in range(n):
        if i not in weights:
            reads.append("B$")
            continue
        scale = "" if weights[i] == 1 else _number(weights[i]) + "*"
        reads.append("B" + scale + "+" * (i > used[0]))
    return "".join(reads) + _step([int(bit) for bit in found.outputs], found.low)


def _walked(table: str, used: list[int], n: int) -> str | None:
    """Walk a state machine, or return None where it has too many states.

    The step is a function below the state: ``)`` rolls it under, the read
    takes s to ``2s + b`` and :func:`_step` that to the next state, and ``(``
    brings the function back, so ``i?`` runs it once more.
    """
    if (found := machine(table)) is None:
        return None
    child = [to or 0 for moves in zip(*found.moves, strict=True) for to in moves]
    answers = [int(bool(answer)) for answer in found.answers]
    calls = "".join("i?" if i in used else "B$" for i in range(n))
    # Below v lies the function, so each term is rolled back before it is added.
    body = ":+B+" + _step(child, add="(+")
    return f"{_number(0)}[){body}(]{calls}${_step(answers)}"


def _step(child: list[int], low: int = 0, add: str = "+") -> str:
    """Take a stack ``[v]`` to ``[child[v - low]]``: a sum of steps at each change.

    A change of d at k adds ``d [v >= k]``.  Each step but the last works on a
    copy of v and rolls its term to the bottom.
    """
    terms = []
    for k, (before, after) in enumerate(pairwise(child), low + 1):
        if change := after - before:
            scale = "" if change == 1 else _number(change) + "*"
            terms.append(f"{_number(k)}<{scale}")
    if not terms:
        return "$" + _number(child[0])
    code = "".join(f":{term})" for term in terms[:-1]) + terms[-1]
    code += add * (len(terms) - 1)
    return code + (_number(child[0]) + "+" if child[0] else "")


def _number(k: int) -> str:
    """Push an integer: zero, or 1 or -1 doubled and stepped by binary digit."""
    if k == 0:
        return "iic+"
    one = "ici*" if k > 0 else "ii*"
    return one + "".join(
        ":+" + (one + "+" if bit == "1" else "") for bit in bin(abs(k))[3:]
    )


def one_i_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return one_i(request.table)
