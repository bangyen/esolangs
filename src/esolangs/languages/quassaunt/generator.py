"""Quassaunt Boolean generator: a string of answers, or named chunks of one.

Dropped answers: the table stands on the stack as one string, each set input
drops its weight in characters and ``%%Head`` answers (:func:`_dropped`).  The
weights are the row's, or a sum's a few of which decide the table: inputs the
table cannot tell apart share one, so a symmetric table is n + 1 answers.

Named chunks: a helper stores the queued name and string pairs.  The high inputs
spell the name of the global that holds their rows as hex, and the low ones drop
characters of it, and then of the digit's four bits, by the same steps
(:func:`_chunked`).

An ignored input is read into a dead local, left on the stack where nothing pops
below it, or drops nothing in a step.  Constants read and print directly.

Size:
    O(T) size and construction: base-16 chunks from seven inputs, each a global
    named by its high input bits. n=10 random 1847: 1,687 chars, n=10 parity:
    448 chars. n=12 random 1847: 2,811 chars, n=14: 6,233 chars.
    Constants use 12n + 20 chars and n + 2 commands; n=8 zero: 116 chars.

Decisions:
    The store loop trades more executed words and workspace for source size
    ([ablations.word_economy]).
"""

from collections.abc import Sequence
from math import isqrt

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.projection import (
    essential_inputs,
    input_weights,
    read_at,
    signed_sums,
)
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.token_balance import CELL_ASPECT, balanced_token_width
from esolangs.generation.wrap import wrap_space_delimited
from esolangs.runtime._program import Program


def _call(name: str) -> str:
    """Run the code a global holds, joined from its set over two fillers."""
    return f"@@ @@ @@[{name}] %%Obtain @@ %%Concatenateall %%Evaluate"


#: Stores a name and a string, then runs itself on the pair below unless the
#: string was empty.
_STORE_LOOP = (
    "@@d?%%Swap?%%Empty?%%Makecontain?%%Store?@@d?%%Obtain?%%Store?"
    "@@?@@?@@@@[s]?@@d?%%Obtain?@@@@##Errormessage?@@?%%Empty?%%Makecontain?"
    "%%Ifdisjoint?%%Obtain?@@?%%Concatenateall?%%Evaluatereplace"
)


def _hex_chunk(bits: str) -> str:
    """Encode a 4k-bit string as k lowercase hex characters."""
    return "".join(
        "0123456789abcdef"[int(bits[i : i + 4], 2)] for i in range(0, len(bits), 4)
    )


_INLINE = 3


def _tails(k: int) -> str:
    """Code dropping ``2^k`` characters.

    Inline through 2^3 tails (55 chars against a 53-char call and its
    definition), a stored ``t{k}`` above.
    """
    if k <= _INLINE:
        return "?".join(["%%Tail"] * (1 << k))
    return _call(f"t{k}").replace(" ", "?")


#: The last step's next name: the error message starts as the empty set, which
#: joins to empty code, so control falls back to the top level.
_LAST = "##Errormessage"


def _step(bit: str) -> str:
    """Code reading an input, running the tail under the answers if it is ``bit``.

    It then runs the code of the global named under them, in this frame's place.
    """
    return (
        "%%Swap?@@?%%Swap?%%Inputchar?%%Empty?%%Makecontain?%%Swap?"
        f"@@{bit}?%%Empty?%%Makecontain?%%Ifdisjoint?"
        "%%Swap?@@?%%Swap?@@?%%Swap?%%Obtain?@@?%%Concatenateall?%%Evaluatereplace"
    )


def _items(bodies: list[str]) -> str:
    """Put a step a body on the stack, the first on top, each on the next's name."""
    names = [_LAST] + ["[]"] * (len(bodies) - 1)
    return " ".join(
        f"@@{name} @@{body}" for name, body in zip(names, bodies[::-1], strict=True)
    )


def _chunked(truth_table: str, n: int, essential: list[int]) -> str | None:
    """Name 2^b-row hex chunks by their high inputs and index one by %%Tail steps.

    An input besides the ``essential`` ones is a dead local among the high ones
    and a step dropping nothing after them.  None below seven, where one string of
    answers is shorter.
    """
    used = len(essential)
    if used < 7:
        return None
    # A high bit saves a step and its tails and doubles the 2^h globals: within
    # 11 characters of the best h at n=7..14 on random tables.
    high = min(4, used // 2 - 1)
    b = used - high
    rows = read_at(truth_table, essential, n)
    definitions = [
        (f"[{i:0{high}b}]", _hex_chunk(rows[i << b : (i + 1) << b]))
        for i in range(1 << high)
    ]
    # Hex nibble lookup: [0]..[f] -> 4-bit string.
    definitions += [(f"[{val:x}]", f"{val:04b}") for val in range(16)]
    definitions += [
        (f"[t{k}]", f"{_tails(k - 1)}?{_tails(k - 1)}")
        for k in range(_INLINE + 1, b - 2)
    ]
    definitions.append(("[]", _step("1")))
    drops = dict(zip(essential[high:], [*range(b - 3, -1, -1), 1, 0], strict=True))
    bodies = [
        _tails(drops[at]) if at in drops else ""
        for at in range(essential[high - 1] + 1, n)
    ]
    digit = essential[-2] - essential[high - 1] - 1
    named = [
        "%%Inputchar %%Concatenate" if at in essential else _DISCARD
        for at in range(essential[high - 1] + 1)
    ]
    chosen = "@@] %%Concatenate %%Obtain @@ %%Concatenateall"
    return " ".join(
        (
            f"@@[s] @@{_STORE_LOOP} %%Empty %%Makecontain %%Store @@x @@",
            *(f"@@{name} @@{body}" for name, body in definitions),
            _call("s"),
            # Two fillers under each string an %%Obtain joins.
            _items(bodies[digit:]),
            "@@ @@",
            _items(bodies[:digit]),
            "@@ @@ @@[",
            *named,
            chosen,
            _call(""),
            "%%Head @@[ %%Swap %%Concatenate",
            chosen,
            _call(""),
            "%%Head %%Printtoconsole",
        )
    )


#: Reads an ignored input and stores it as a dead local: the stack is kept.
_DISCARD = "%%Inputchar %%Empty %%Store"


def _dropped(weights: Sequence[int], answers: str) -> str:
    """Return the program dropping each set input's weight from the answers.

    The answers by index stand on the stack; a stored step reads an input,
    drops its weight in characters on a 1, or on a 0 where that is negative, and
    runs the step the next name on the stack holds, so ``%%Head`` is the index's
    answer.  Ignored inputs before the first weighed one are bare reads, those
    after the last are swapped under the answers.
    """
    live = [i for i, weight in enumerate(weights) if weight]
    middle = weights[live[0] : live[-1] + 1]
    names = ["[]" if weight >= 0 else "[0]" for weight in middle]
    steps = {"[]": _step("1"), "[0]": _step("0")}
    # Each step's tail lies on the name of the step after it.
    items = [
        f"@@{name} @@" + "?".join(["%%Tail"] * abs(weight))
        for name, weight in zip(
            [_LAST, *reversed(names[1:])], reversed(middle), strict=True
        )
    ]
    return " ".join(
        (
            *["%%Inputchar"] * live[0],
            *(
                f"@@{name} @@{body} %%Empty %%Makecontain %%Store"
                for name, body in steps.items()
                if name in names
            ),
            *items,
            f"@@{answers}",
            _call(names[0][1:-1]),
            # Every input is read before the print: a late one goes under.
            *["%%Inputchar %%Swap"] * (len(weights) - 1 - live[-1]),
            "%%Head %%Printtoconsole",
        )
    )


def _constant(truth_table: str, n: int) -> str | None:
    if len(set(truth_table)) > 1:
        return None
    return "%%Inputchar " * n + f"@@{truth_table[0]} %%Printtoconsole"


def quassaunt(truth_table: str) -> str:
    """Build a Quassaunt program printing ``truth_table[row]`` for the inputs."""
    n = _validate_truth_table(truth_table)
    if constant := _constant(truth_table, n):
        return constant
    essential = essential_inputs(truth_table, n)
    best = _chunked(truth_table, n, essential) or ""
    lookup = input_weights(truth_table, n, essential=essential)
    summed = [(each.weights, each.outputs) for each in signed_sums(lookup)]
    for weights, answers in (lookup, *summed):
        # A weight is seven characters a unit at least.
        if not best or 7 * sum(map(abs, weights)) < len(best):
            program = _dropped(weights, answers)
            best = min(best or program, program, key=len)
    return best


def _cut(word: str, limit: int) -> list[str]:
    """Cut a ``@@`` word at ``?`` into ``%%Concatenate``-joined pieces."""
    if not word.startswith("@@") or len(word) <= limit:
        return [word]
    parts = word[2:].split("?")
    pieces: list[str] = []
    here = ""
    for i, part in enumerate(parts):
        text = part + "?" * (i < len(parts) - 1)
        # A packed chunk has no "?"; its pieces rejoin the same text.
        for piece in (text[j : j + limit] for j in range(0, len(text), limit)):
            if here and len(here) + len(piece) > limit:
                pieces.append(here)
                here = piece
            else:
                here += piece
    pieces.append(here)
    out = ["@@" + pieces[0]]
    for piece in pieces[1:]:
        out += ["@@" + piece, "%%Concatenate"]
    return out


#: Fixed limit for compact programs: an uncut body pins their width.
#: [ablations.balance_cut] records why the race was replaced; the new helper's
#: geometry is measured separately in [ablations.word_economy].
_CUT = 64


def _balance(default: str) -> str:
    """The squarest wrap, cutting words when the program is narrower than one."""
    words = default.split()
    if isqrt(CELL_ASPECT * len(default)) < max(map(len, words)):
        words = [t for w in words for t in _cut(w, _CUT)]
    return wrap_space_delimited(" ".join(words), balanced_token_width(words, " "))


def quassaunt_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return quassaunt(request.table)


def quassaunt_balance_request(request: BalanceRequest) -> Program:
    """Lay out source through the declared balance request interface."""
    return _balance(request.text_source())
