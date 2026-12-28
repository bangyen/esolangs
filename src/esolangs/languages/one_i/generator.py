"""1 + i Boolean program generator: a decision tree of function literals.

A node pushes its 0- and 1-child as function literals, reads its bit with ``B``
and lets ``?`` invoke one.  ``?`` leaves both literals on the stack, and nothing
returns to them.  A leaf reads the last input and leaves it, its complement
or a constant (:data:`_PAIRS`).
Most tables are a stack instead: a number for every four rows, spelled by one of
sixteen named words (:func:`_words`), under a loop that drops as many as the other
inputs say (:func:`_stacked`).  Raced after it, a number may also be built from a
copy of the one before (:func:`_built_on`).
A table that a signed sum of the inputs decides is a straight line
(:func:`_summed`), and one that few states answer runs one step's text once an
input (:func:`_walked`).

Size:
    O(T); O(T) steps as a stack, O(n) as a tree or a walk;
    n=10 and: 36 chars, n=10 random 1847: 730 chars.

Decisions:
    The tree shares no other repeat: a deeper function needs a whole-stack
    roll.  Retired for the bar of 10%, priced on what stays: two tables in turn
    0.9%, parity as a power 6.7% and two numbers' bits in step 0.3%, each on one
    table; the walk's other numberings and reads 4.0%, shared factors in a sum
    2.5%, the distinct subtables' index stepped a level nothing.
"""

import cmath
import math
from functools import cache
from itertools import pairwise, product

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import machine
from esolangs.generation.projection import essential_inputs, read_at, signed_sum
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.one_i.interpreter import _arith, _complex
from esolangs.runtime._program import Program

_CONSTANT = {"0": "iic+", "1": "ici*"}
#: 1 where the value on top, never negative, is 0, and 0 elsewhere.
_NOT = "::+<"
#: Read one input and leave its answer of two.
_PAIRS = {"00": "B$iic+", "01": "B", "10": "B" + _NOT, "11": "B$ici*"}
#: Race a stack whose numbers may build on the one before (:func:`_built_on`).
_RELATIVE = True
#: The shortest self-contained word of each four answers, up to five commands, found
#: once by ``words_from((), 5)`` in
#: /Users/bangyen/Documents/repos/esolangs/notes/size-round-17/one_i/bound.py.
_SELF = {
    "0000": "ill",
    "0001": "il/",
    "0010": "ii+",
    "0011": "ie:+",
    "0100": "iie^",
    "0101": "ic",
    "0110": "iee",
    "0111": "ice",
    "1000": "ie",
    "1001": "icee",
    "1010": "i",
    "1011": "ill/",
    "1100": "illl",
    "1101": "il",
    "1110": "icl/",
    "1111": "ii+/",
}
#: A copy of the number before, then up to three commands: 820 words, shortest first.
_FOLLOWERS = tuple(
    ":" + "".join(tail)
    for length in range(4)
    for tail in product("icle/+*^:", repeat=length)
)
_TAKES = {"i": 0, "c": 1, "l": 1, "e": 1, "/": 1, "+": 2, "*": 2, "^": 2}
#: No value nearer a sign change of ``w^w`` than this is used.
_MARGIN = 0.04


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
        _stacked(table, used, n),
        _summed(table, used, n),
        _walked(table, used, n),
    ]
    if _RELATIVE:
        programs.append(_stacked(table, used, n, relative=True))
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
        half = len(rows) // 2
        zero, one = rows[:half], rows[half:]
        if _agree(zero, one):
            return skip + "B$" + node(depth + 1, zero)
        return f"{skip}[{node(depth + 1, zero)}][{node(depth + 1, one)}]B?"

    return node(0, table) + skips[-1]


def _agree(zero: str, one: str) -> bool:
    return zero == one


def _stacked(
    table: str, used: list[int], n: int, *, relative: bool = False
) -> str | None:
    """Leave the answer from a stack of the table's fours, or None under three inputs.

    The loop's function drops the first number and steps the index at the bottom;
    the one below it, at index 0, takes the number x next to it.  The last two
    inputs count t, and the answer is 1 where ``w^w`` lies above the real line,
    for ``w = (log x + 2 e^-t)^2``: :data:`_NOT` of ``s = -2 Im w^w``, as
    ``s < 2s`` holds just where s > 0 (doubling a float is exact, and s stays
    finite: :func:`_answers` holds ``|w^w|`` under 1e300).  ``relative``
    spells the numbers by :func:`_built_on` instead of the named words.
    """
    skips = ["B$" * (b - a - 1) for a, b in pairwise([-1, *used, n])]
    if len(used) < 3:
        return None
    words = _words()
    fours = [table[at : at + 4] for at in range(0, len(table), 4)]
    numbers = [words[fours[0]]]
    for old, new in pairwise(fours):
        numbers.append(":" if new == old else words[new])
    if relative:
        numbers = _built_on(fours)

    def doubled(reads: list[str]) -> str:
        return ":+".join(skip + "B" + "+" * (i > 0) for i, skip in enumerate(reads))

    return (
        doubled(skips[:-3])
        + "".join(numbers)
        + f"[(({doubled(skips[-3:-1])}e/e:**l:*:^i*:c+{_NOT}{skips[-1]}]"
        + "[(($ii*+:)?](:)?"
    )


@cache
def _words() -> dict[str, str]:
    """Return the word of each four answers: one of i's images, or its conjugate.

    The images are ``i`` under up to two ``e`` or ``l``, and the reciprocals of
    those that a conjugate is not: ``i`` and ``ie`` have modulus 1.  A
    conjugate turns ``w^w`` over the real line, so ``c`` flips all four.  The
    sine of its angle is over 0.04 at each, clear of any rounding.
    """
    words = {}
    for word in ("i", "ie", "il", "iee", "ill", "il/", "iee/", "ill/"):
        x = 1j
        for command in word[1:]:
            x = (
                1 / x
                if command == "/"
                else {"e": cmath.exp, "l": cmath.log}[command](x)
            )
        roots = [(cmath.log(x) + 2 * cmath.exp(-t)) ** 2 for t in range(4)]
        above = [(w**w).imag > 0 for w in roots]
        words["".join("01"[a] for a in above)] = word
        words["".join("10"[a] for a in above)] = word + "c"
    return words


def _built_on(fours: list[str]) -> list[str]:
    """Spell each four answers by :data:`_SELF` or a shorter follower.

    A follower of :data:`_FOLLOWERS` runs on a copy of the number before; the
    first, shortest, that reads the four answers wins.
    """
    numbers: list[str] = []
    before = None
    for four in fours:
        word = _SELF[four]
        value = _run((), word)
        if before is not None:
            for follower in _FOLLOWERS:
                if len(follower) >= len(word):
                    break
                after = _run((before,), follower)
                if after is not None and _answers(after) == four:
                    word, value = follower, after
                    break
        numbers.append(word)
        before = value
    return numbers


def _run(below: tuple[object, ...], word: str) -> object | None:
    """The one number ``word`` leaves on ``below`` without touching it, or None.

    Each value must stay finite and at most 1e12 in modulus; any error, a copy
    of nothing included, is None.
    """
    stack = list(below)
    for command in word:
        try:
            if command == ":":
                stack.append(stack[-1])
            else:
                takes = _TAKES[command]
                if len(stack) < takes:
                    return None
                operands = stack[len(stack) - takes :] if takes else []
                del stack[len(stack) - takes :]
                stack.append(_arith(command, operands))  # type: ignore[arg-type]
        except Exception:  # the interpreter halts there
            return None
        z = _complex(stack[-1])  # type: ignore[arg-type]
        if not (math.isfinite(z.real) and math.isfinite(z.imag)) or abs(z) > 1e12:
            return None
    if len(stack) != len(below) + 1 or tuple(stack[: len(below)]) != below:
        return None
    return stack[-1]


def _answers(value: object) -> str | None:
    """The four answers the stack's decoder reads from ``value``, or None.

    None where any sign of ``w^w`` lies within :data:`_MARGIN` of a change, where
    ``|w^w|`` passes 1e300 or is not a number (0 fails as a division), and on
    log's branch cut, where a signed zero would pick the side.
    """
    z = _complex(value)  # type: ignore[arg-type]
    if z == 0 or not (math.isfinite(z.real) and math.isfinite(z.imag)) or abs(z) > 1e12:
        return None
    if z.real < 0 and abs(z.imag) <= 1e-6 * abs(z):
        return None
    bits = []
    try:
        for t in range(4):
            w = (cmath.log(z) + 2 * cmath.exp(-t)) ** 2
            p = w**w
            if not abs(p) <= 1e300:  # the decoder doubles -2 Im p: kept finite
                return None
            sine = p.imag / abs(p)
            if abs(sine) < _MARGIN:
                return None
            bits.append("1" if sine > 0 else "0")
    except (OverflowError, ValueError, ZeroDivisionError):
        return None
    return "".join(bits)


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
