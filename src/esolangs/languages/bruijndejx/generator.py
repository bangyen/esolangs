r"""Bruijndejx Boolean program generator: a list of small trees of ``?`` reads.

``Q = [[1 0 1?:.]]`` is the two-way read: ``one zero Q:`` reads a bit and
continues with ``zero`` or ``one``, and with ``zero`` at EOF, so a missing
input reads as 0.  ``I = [0 0 0?:.]`` reads a bit (or EOF) and continues
with its one argument, so an input the table ignores costs ``I.``.  Leaves
``*/.`` and ``*\.`` write their bit and halt.

A tree of those is the whole program through a few inputs (:func:`_tree`).
Larger tables name each distinct tree of the last inputs and list the names by
the inputs before (:func:`_list`).  Interchangeable inputs drop answers from a
list of leaves instead (:func:`_counted`): majority at n=12 162 -> 84 chars.
A state machine declares each state once (:func:`_walk`): two adjacent ones at
n=12 1,213 -> 94 chars.

Size:
    O(T): the list by two last inputs takes about T/2 + 2n characters.
    n=4 parity: 44 chars, n=10 random 1847: 899 chars.  Constant
    tables: 2n + 16.
"""

import re
from collections import Counter
from collections.abc import Sequence

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.machine import machine
from esolangs.generation.projection import (
    SignedSum,
    essential_inputs,
    input_weights,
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


#: Last inputs a listed tree may read; three pay only from about 17 inputs.
_LAST = (1, 2)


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


def _list(table: str, reads: Sequence[bool], last: int) -> str:
    """List the trees of the ``last`` inputs that count, by the ones before.

    Missing dots are added at the end, so ``e_m .. e_0 S`` applies the
    selector S to every entry, row 0 first.  S is STEP once an input,
    applied inside out to ``K``, which drops one entry, and the identity; the
    entry it picks reads the remaining inputs and halts, so the entries after
    it never run.
    """
    cut = [at for at, counts in enumerate(reads) if counts][-last]
    rows = [table[at : at + (1 << last)] for at in range(0, len(table), 1 << last)]
    names = _NAMES[: 2 + len(set(rows))]
    step, ignored = names[0], names[1]
    named = dict(zip(dict.fromkeys(rows), names[2:], strict=True))
    head = f"{step}={_STEP};"
    if not all(reads[:cut]):
        head += f"{ignored}={_IGNORED};"
    for row, name in named.items():
        head += f"{name}={_tree(row, reads[cut:])};"
    entries = " ".join(named[row] for row in reversed(rows))
    levels = "".join((step if counts else ignored) + "." for counts in reads[:cut])
    return f"{head}{entries}[0][[1]][[0]]{levels}:"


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
    state.  Contains 01011 at n=12: 323 -> 145 chars.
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


def bruijndejx(truth_table: str) -> str:
    """Return the shortest program that prints ``truth_table[row]``."""
    n = _validate_truth_table(truth_table)
    kept = essential_inputs(truth_table, n)
    weights, table = weighed = input_weights(truth_table, n, essential=kept)
    reads = [weight > 0 for weight in weights]
    texts = [_tree(table, reads)]
    texts += [_list(table, reads, last) for last in _LAST if last < len(kept)]
    head = _BRANCH * any(reads) + _IGNORE * (not all(reads))
    texts = [head + text for text in texts]
    if kept:
        texts += map(_counted, signed_sums(weighed))
        texts += filter(None, [_walk(truth_table)])
    return min(map(_implicit_dots, texts), key=len)


#: The page adds "sufficient trailing ``.``" to an expression short of them,
#: so the applications closing a body, a declaration or the root are implicit.
_TRAILING_DOTS = re.compile(r"[.:]+(?=[\];]|$)")


def _implicit_dots(program: str) -> str:
    """Drop the applications that end an expression."""
    return _TRAILING_DOTS.sub("", program)


def bruijndejx_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return bruijndejx(request.table)
