r"""Bruijndejx Boolean program generator: a tree of ``?`` reads or a list of leaves.

``Q = [[1 0 1?:.]]`` is the two-way read: ``one zero Q:`` reads a bit and
continues with ``zero`` or ``one``, and with ``zero`` at EOF, so a missing
input reads as 0.  ``I = [0 0 0?:.]`` reads a bit (or EOF) and continues
with its one argument, so an input the table ignores costs ``I.``.  Leaves
``*/.`` and ``*\.`` write their bit and halt.

A tree of those is the whole program through a few inputs (:func:`_tree`).
Larger tables apply a selector to a list of leaves, with names for the runs of
four to six (:func:`_list`).  Interchangeable inputs drop answers from such a
list by their weights (:func:`_counted`): majority at n=12 162 -> 84 chars
(2026-12-26).
A state machine declares each state once (:func:`_walk`): two adjacent ones at
n=12 1,213 -> 94 chars (2026-12-26).
From three inputs a block route races them (:func:`_blocks`): each four answers
of the last two inputs are one argument of the selector, with no dots at all.
Random n=10 tables 0.873 (2026-12-27).
From two inputs a half route races last (:func:`_halves`): each two answers
of the last input are one argument, read last, the varying ones a binder
and a name, and STEP and K leave their leftmost 0s to the page.  Random n=8
tables 0.699 (2026-12-28).

Size:
    O(T): the list takes about 2T/5 characters and its names.
    n=4 parity: 44 chars, n=8 random 1847: 226 chars, n=10 random 1847: 682
    chars.  Constant tables: 2n + 13.
"""

import re
from collections import Counter
from collections.abc import Sequence

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.machine import machine
from esolangs.generation.named_runs import named_runs
from esolangs.generation.projection import (
    SignedSum,
    input_weights,
    read_at,
    readings,
    signed_sums,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

__all__ = ["bruijndejx"]

_LEAF = ("*/.", "*\\.")
_BRANCH = "Q=[[1 0 1?:.]];"
_IGNORE = "I=[0 0 0?:.];"
#: Never ``Q`` or ``I``; more states than these outgrow the list.
_NAMES = "abcdefghijklmnopqrstuvwxyzABCDEFGHJKLMNOPRSTUVWXYZ_"
#: ``STEP k d s = k (W d) (? s (d s) s)`` with ``W d f = d (d f)``: reads a bit
#: and on 1 drops as many entries as ``d`` does; ``IGNORED k d s = k d (I s)``.
_STEP = "[[[0 0 1.0?:.[0 2.2.]2:]]]"
_IGNORED = "[[[0I.1 2:]]]"


#: Answers a name may stand for.
_RUNS = (4, 5, 6)
#: Uses that pay for a name: 9 characters declare it and each saves 2.
_USES = 5


def _tree(table: str, reads: Sequence[bool]) -> str:
    """Return the term that reads every input, then writes its answer.

    ``reads`` says of each input whether ``table`` is indexed by it.
    """
    if not reads:
        return _LEAF[int(table)]
    if not reads[0]:
        return _tree(table, reads[1:]) + "I."
    half = len(table) // 2
    zero, one = table[:half], table[half:]
    return _tree(one, reads[1:]) + _tree(zero, reads[1:]) + "Q:"


def _list(table: str, reads: Sequence[bool], run: int) -> str:
    """Apply a selector to every answer, row 0 first, by names for runs of them.

    An answer's name applies its argument to the leaf, and a run's is its two
    halves' composed, so a run need not fit the inputs.  The selector is STEP
    once an input, applied inside out to ``K``, which drops one leaf, and the
    identity; the leaf it picks halts, so those after it never run.
    """
    step, ignored, zero, one = list(_NAMES[:4])
    head = f"{step}={_STEP};"
    if not all(reads):
        head += f"{_IGNORE}{ignored}={_IGNORED};"
    head += f"{zero}=[{_LEAF[0]}0];{one}=[{_LEAF[1]}0];"
    named = {"0": zero, "1": one}
    defined, applied = named_runs(table, run, _NAMES[4:], _USES)

    def terms(body: str) -> str:
        return "".join(named.get(name, name) + "." for name in body)

    head += "".join(f"{name}=[0{terms(body)}];" for name, body in defined.items())
    levels = "".join((step if counts else ignored) + "." for counts in reads)
    return f"{head}[0][[1]][[0]]{levels}:{terms(applied)}"


def _counted(counted: SignedSum) -> str:
    """Drop its weight in answers from a list for each set input.

    The entries are :func:`signed_sums`' answers as leaves, sum 0
    nearest the selector.  ``STEP k s = k (? s (D s) s)`` reads a bit and on
    1 drops its input's weight in entries (``D s`` is ``s`` under that many
    lambdas), on 0 if it is negative; an ignored input's step is
    ``k (? s s s)``.  The steps are applied inside out to the identity, first
    input innermost, so its read is the head.  A step used once stands inline.
    """
    uses = Counter(counted.weights)
    head, steps = "", {}
    for weight in sorted(uses):
        size = abs(weight)
        drop = f"{'[' * size}{size}{']' * size}" if weight else " 0 "
        text = f"[[0{drop}0?:.1.]]" if weight >= 0 else f"[[0 0{drop}?:.1.]]"
        if uses[weight] > 1:
            steps[weight] = _NAMES[head.count(";")]
            head += f"{steps[weight]}={text};"
        else:
            steps[weight] = text
    entries = "".join(_LEAF[int(bit)] for bit in reversed(counted.outputs))
    levels = "".join(steps[weight] + "." for weight in counted.weights)
    return f"{head}{entries}[0][0]{levels}."


def _walk(table: str) -> str | None:
    """Declare each state once and apply the start to one token an input.

    ``A = [zero one zero ? leaf 0]`` takes a token: ``d`` picks the read, with
    ``zero`` again at EOF, and the last token, ``e``, the state's leaf.  The
    declarations recur, and each read passes the tokens left to the next
    state.  Contains 01011 at n=12: 323 -> 145 chars
    (2026-12-26).
    """
    if (found := machine(table, len(_NAMES) - 2)) is None:
        return None
    states = range(len(found.answers))
    # The two names past the states' are the tokens.
    names = _NAMES[: len(states) + 2]
    go, stop = names[-2], names[-1]
    declared = ""
    for state in states:
        zero, one = (
            names[state if (to := half[state]) is None else to] for half in found.moves
        )
        leaf = _LEAF[bool(found.answers[state])]
        declared += f"{names[state]}=[{zero} {one} {zero}?:.{leaf}0];"
    arity = len(table).bit_length() - 1
    tokens = " ".join([stop, *[go] * arity, names[found.start]])
    return f"{go}=[[0]];{stop}=[[1]];{declared}{tokens}"


#: A block's answers: its rows of the last two inputs, the first-read one high.
_BLOCK = 4
#: The constant blocks are bare primitives, applied to the reader of two inputs.
_CONSTANT_BLOCKS = {"0000": "/", "1111": "\\"}
#: The one-input function each two answers of the last input are.
_HALVES = {"00": "Z", "11": "O", "01": "X", "10": "N"}
_HALF_TERMS = {"Z": "Z=*/.I;", "O": "O=*\\.I;", "X": "X=*\\.*/.Q;", "N": "N=*/.*\\.Q;"}
#: Bound blocks take digits, the most used first; the rest are named.
_DIGITS = 10
_BLOCK_NAMES = "abcdefghjklm"


def _blocks(table: str) -> str | None:
    r"""Pass each block of four answers as one argument of the selector.

    The blocks stand before the selector, the last one first, with no ``.``:
    the page applies the trailing dots, so the selector takes them all.  It
    is STEP over the first n-2 inputs, from ``[*I.I.0]``, which reads the last
    two inputs and goes on to the block picked, so a constant block is a bare
    ``/`` or ``\``.  A block is ``[lo hi Q]``, its halves' functions of the
    last input, read by ``Q``; the ten most used are digits, the arguments of
    binders round the stream (ties by the blocks' text), and the rest names.
    A name needs a space before a name or digit, a digit before a digit.
    """
    n = len(table).bit_length() - 1
    if n < 3:
        return None
    blocks = [table[row : row + _BLOCK] for row in range(0, len(table), _BLOCK)]
    uses = Counter(block for block in blocks if block not in _CONSTANT_BLOCKS)
    ranked = sorted(uses, key=lambda block: (-uses[block], block))
    bound, named = ranked[:_DIGITS], ranked[_DIGITS:]
    tokens = dict(_CONSTANT_BLOCKS)
    tokens.update((block, str(digit)) for digit, block in enumerate(bound))
    tokens.update(zip(named, _BLOCK_NAMES, strict=False))

    def term(block: str) -> str:
        return f"[{_HALVES[block[2:]]} {_HALVES[block[:2]]} Q]"

    halves = {_HALVES[block[2:]] for block in ranked}
    halves |= {_HALVES[block[:2]] for block in ranked}
    head = _BRANCH + _IGNORE + f"s={_implicit_dots(_STEP)};"
    head += "".join(_HALF_TERMS[half] for half in "ZOXN" if half in halves)
    head += "".join(f"{tokens[block]}={term(block)};" for block in named)
    stream = ""
    for token in (tokens[block] for block in reversed(blocks)):
        if stream and (
            (stream[-1].isalpha() and token.isalnum())
            or (stream[-1].isdigit() and token.isdigit())
        ):
            stream += " "
        stream += token
    stream += "[*I.I.0][[1]][[0]]" + ".".join("s" * (n - 2))
    k = len(bound)
    return head + "".join(map(term, bound)) + "[" * k + stream + "]" * k


#: Each two answers of the last input: constants are bare primitives, ``01``
#: the selector's one binder and ``10`` a name.
_HALF_TOKENS = {"00": "/", "11": "\\", "01": "0", "10": "x"}
#: The varying halves pick ``/`` or ``\`` by the boolean they are passed.
_HALF_PICKS = {"01": "[*\\.*/.0]", "10": "[*/.*\\.0]"}
#: STEP, K I and the selector's K I with their leftmost 0s left out: the
#: page adds "0 on the left as much as is required".
_HALF_STEP = "s=[[[1.0?:.[2.2]2]]];"
#: Reads the last input, then applies the half to K (0) or K I (1) and two
#: halts: a constant half writes and K or K I halts, a varying one picks.
_HALF_BASE = "[***[[]]0.[[1]]0.?][[1]][[]]"
#: ``IGNORED k d s = k d (I s)``, for an ignored input before the last.
_HALF_IGNORED = f"{_IGNORE}i={_IGNORED};"


def _half_stream(table: str, reads: Sequence[bool]) -> str:
    """Return the half route over ``table``.

    ``reads`` says of each input before the last whether ``table`` is indexed
    by it; the others are read and ignored.
    """
    halves = [table[row : row + 2] for row in range(0, len(table), 2)]
    head, bound = _HALF_STEP, ""
    if not all(reads):
        head += _implicit_dots(_HALF_IGNORED)
    if "10" in halves:
        head += f"x={_HALF_PICKS['10']};"
    if "01" in halves:
        bound = _HALF_PICKS["01"]
    stream = ""
    for token in (_HALF_TOKENS[half] for half in reversed(halves)):
        if stream and (
            (stream[-1].isalpha() and token.isalnum())
            or (stream[-1].isdigit() and token.isdigit())
        ):
            stream += " "
        stream += token
    stream += _HALF_BASE + ".".join("s" if read else "i" for read in reads)
    return head + (f"{bound}[{stream}]" if bound else stream)


def _halves(table: str) -> str | None:
    r"""Pass each two answers of the last input as one argument of the selector.

    :func:`_blocks` one level down: the halves stand before the selector, the
    last one first, with no ``.``.  It is STEP over the inputs before the
    last, from a base that reads the last input and applies the half picked
    to K or K I and two halts: a constant half is a bare ``/`` or ``\``, so
    it writes once the last input is read; ``01`` is the binder's argument
    and ``10`` the name ``x``, each ``[one zero 0]``.  An ignored input before
    the last is read by ``IGNORED``.  Random n=8 tables 0.699 (2026-12-28).
    """
    n = len(table).bit_length() - 1
    if n < 2:
        return None
    texts = []
    for kept in readings(table, n):
        keep = sorted({*kept, n - 1})
        reads = [at in keep for at in range(n - 1)]
        texts.append(_half_stream(read_at(table, keep, n), reads))
    return min(texts, key=len)


def bruijndejx(truth_table: str) -> str:
    """Return the shortest program that prints ``truth_table[row]``."""
    n = _validate_truth_table(truth_table)
    texts = []
    for kept in readings(truth_table, n):
        weights, table = weighed = input_weights(truth_table, n, essential=kept)
        reads = [weight > 0 for weight in weights]
        head = _BRANCH * any(reads) + _IGNORE * (not all(reads))
        texts.append(head + _tree(table, reads))
        if kept:
            texts += [_list(table, reads, run) for run in _RUNS]
            texts += map(_counted, signed_sums(weighed))
    if n:
        texts += filter(None, [_walk(truth_table)])
    shipped = min(map(_implicit_dots, texts), key=len)
    for route in (_blocks, _halves):
        found = route(truth_table)
        if found is not None and len(found) < len(shipped):
            shipped = found
    return shipped


#: The page adds "sufficient trailing ``.``" to an expression short of them,
#: so the applications closing a body, a declaration or the root are implicit.
_TRAILING_DOTS = re.compile(r"[.:]+(?=[\];]|$)")


def _implicit_dots(program: str) -> str:
    """Drop the applications that end an expression."""
    return _TRAILING_DOTS.sub("", program)


def bruijndejx_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return bruijndejx(request.table)
