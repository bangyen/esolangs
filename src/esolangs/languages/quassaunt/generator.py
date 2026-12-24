"""Quassaunt Boolean generator: a string of answers, or named chunks of one.

Dropped answers: the table stands on the stack as one string, each set input
drops its weight in characters and ``%%Head`` answers (:func:`_dropped`).  The
weights are the row's, or a sum's a few of which decide the table: inputs the
table cannot tell apart share one, so a symmetric table is n + 1 answers.

Named chunks: a helper stores the queued name/body/key triples, then an empty
dummy key selects the root.  The high inputs spell the name of the global that
holds their rows as hex, and the low ones index it (:func:`_chunked`).

An ignored input is read into a dead local, or left on the stack where nothing
pops below it.  Constants read and print directly.

Size:
    O(T) size and construction: base-16 chunks from four inputs, each a global
    named by its high input bits. n=10 random 1847: 1,926 chars, n=10 parity:
    448 chars. n=12 random 1847: 3,182 chars, n=14: 6,738 chars.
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


def _code(name: str, *, fillers: bool = False) -> str:
    """Obtain singleton code, using two explicit fillers only at startup."""
    return ("@@?@@?" if fillers else "") + f"@@[{name}]?%%Obtain?@@?%%Concatenateall"


def _store_loop(root: str) -> str:
    """Store a triple; its empty dummy key selects the root after the last triple."""
    return (
        "@@d?%%Swap?%%Empty?%%Makecontain?%%Store?%%Empty?%%Makecontain?%%Store?"
        "@@?@@?@@@@[_s]?@@d?%%Obtain?@@@@[" + root + "]?@@?%%Empty?%%Makecontain?"
        "%%Ifdisjoint?%%Obtain?@@?%%Concatenateall?%%Evaluatereplace"
    )


def _call_words(name: str) -> str:
    return _code(name, fillers=True).replace("?", " ") + " %%Evaluate"


def _stored(root: str, definitions: list[tuple[str, str]], *, fillers: int = 0) -> str:
    """Store all definitions and evaluate the root body.

    A triple is name, body, marker; the loop only tests the marker against
    the empty dummy, so one character serves every definition.
    """
    return " ".join(
        (
            "@@[_s] @@" + _store_loop(root) + " %%Empty %%Makecontain %%Store",
            "@@ " * fillers + "@@[_x] @@ @@",
            *(f"@@{key} @@{body} @@!" for key, body in definitions),
            _call_words("_s"),
        )
    )


def _hex_chunk(bits: str) -> str:
    """Encode a 4k-bit string as k lowercase hex characters."""
    return "".join(
        "0123456789abcdef"[int(bits[i : i + 4], 2)] for i in range(0, len(bits), 4)
    )


_INLINE = 3


def _tails(k: int) -> str:
    """Code dropping ``2^k`` characters.

    Inline through 2^3 tails (55 chars against a 50-char call), a stored
    ``_t{k}`` above.
    """
    if k <= _INLINE:
        return "?".join(["%%Tail"] * (1 << k))
    return _code(f"_t{k}", fillers=True) + "?%%Evaluate"


#: Reads an ignored input and stores it as a dead local: the stack is kept.
_DISCARD = "%%Inputchar %%Empty %%Store"


def _keep_leading_reads(program: str) -> str:
    """Leave the ignored reads that open the program on the stack.

    Nothing pops below the first value the rest of the program pushes, so
    a dead local there only spends ``%%Empty %%Store``; one after a kept
    read would sit on top of it.
    """
    count = 0
    while program.startswith(_DISCARD + " ", count * (len(_DISCARD) + 1)):
        count += 1
    rest = program[count * (len(_DISCARD) + 1) :]
    return "%%Inputchar " * count + rest


def _chunked(truth_table: str, n: int, essential: list[int]) -> str | None:
    """Name 2^b-row hex chunks by their high inputs and index one by %%Tail steps.

    Each input besides the ``essential`` ones is read and stored as a dead local,
    leaving the stack as it was.  None below four, which leave a chunk no digit
    to pick.
    """
    used = len(essential)
    if used < 4:
        return None
    # Each high bit read into the name saves a ~110-char tail read and
    # doubles the 2^h globals; h is the size optimum at n=4..20 on
    # random tables, every table agreeing (hex is T/4 at any split).
    high = min(4, (used - 1) // 3 + 1)
    b = used - high
    rows = read_at(truth_table, essential, n)
    definitions = [
        (f"[{i:0{high}b}]", _hex_chunk(rows[i << b : (i + 1) << b]))
        for i in range(1 << high)
    ]
    # Hex nibble lookup: [_0]..[_f] -> 4-bit string.
    definitions.extend((f"[_{val:x}]", f"{val:04b}") for val in range(16))
    definitions.extend(
        (f"[_t{k}]", f"{_tails(k - 1)}?{_tails(k - 1)}")
        for k in range(_INLINE + 1, b - 2)
    )
    definitions.extend((("[]", "1"), ("[_root]", "@@[")))

    def cond_tail(k: int) -> str:
        return (
            f"@@ %%Inputchar %%Empty %%Makecontain @@{_tails(k)} @@[] %%Obtain"
            " %%Ifdisjoint"
        )

    reads = ["%%Inputchar %%Concatenate"] * high
    reads[-1] += " @@] %%Concatenate %%Obtain @@? %%Concatenateall"
    reads += [cond_tail(k) for k in range(b - 3, -1, -1)]
    reads[-1] += (
        " %%Head @@[_ %%Swap %%Concatenate @@] %%Concatenate %%Obtain @@?"
        " %%Concatenateall"
    )
    reads += [cond_tail(k) for k in (1, 0)]
    at = dict(zip(essential, reads, strict=True))
    # Fillers for two %%Concatenateall; the loop leaves its two strings as one.
    return " ".join(
        (
            "@@ @@? @@ @@?",
            _stored("_root", definitions),
            *(at.get(position, _DISCARD) for position in range(n)),
            "%%Head %%Printtoconsole",
        )
    )


#: Reads an ignored input and stores it as a dead local: the stack is kept.
_DISCARD = "%%Inputchar %%Empty %%Store"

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
            _call_words(names[0][1:-1]),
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
    best = _keep_leading_reads(_chunked(truth_table, n, essential) or "")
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
