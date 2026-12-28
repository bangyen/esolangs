"""Quassaunt Boolean generator: a string of answers, or named chunks of one.

Dropped answers: the table stands on the stack as one string, each set input
drops its weight in characters and ``%%Head`` answers (:func:`_dropped`).  The
weights are the row's, or a sum's a few of which decide the table: inputs the
table cannot tell apart share one, so a symmetric table is n + 1 answers.

Named chunks: a helper stores the queued name and string pairs.  The high inputs
spell the name of the global that holds their rows as hex, and the low ones drop
characters of it, and then of the digit's four bits, by the same steps
(:func:`_chunked`).  Where every input counts, the low ones may instead build
the drop code itself, doubling it and adding a tail on a 1 (:func:`_horner`), so
no tails are written out; the shorter program ships.

An ignored input is read into a dead local, left on the stack where nothing pops
below it, or drops nothing in a step.  Constants read and print directly.

Size:
    O(T) size and construction: base-16 chunks from seven inputs and base-256 ones
    from twelve, each a global named by its high input bits.
    n=10 random 1847: 1,687 chars, n=10 parity: 448 chars. n=12 random 1847:
    2,622 chars, n=14: 4,168 chars (the drop code built by doubling).
    Constants use 12n + 20 chars and n + 2 commands; n=8 zero: 116 chars.

Decisions:
    The store loop trades more executed words and workspace for source size
    ([ablations.word_economy]).
"""

from collections.abc import Sequence
from math import isqrt

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import de_bruijn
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


def _value(name: str) -> str:
    """Code pushing the string a global holds, joined from its set over two fillers."""
    return f"@@?@@?@@[{name}]?%%Obtain?@@?%%Concatenateall"


def _call(name: str) -> str:
    """Run the code a global holds."""
    return f"{_value(name)}?%%Evaluate".replace("?", " ")


#: Stores a name and a string, then runs itself on the pair below unless the
#: string was empty.
_STORE_LOOP = (
    "@@d?%%Swap?%%Empty?%%Makecontain?%%Store?@@d?%%Obtain?%%Store?"
    "@@?@@?@@@@[s]?@@d?%%Obtain?@@@@##Errormessage?@@?%%Empty?%%Makecontain?"
    "%%Ifdisjoint?%%Obtain?@@?%%Concatenateall?%%Evaluatereplace"
)


def _hex_chunk(bits: str) -> str:
    """Encode a 4k-bit string as k lowercase hex characters."""
    return f"{int(bits, 2):0{len(bits) // 4}x}"


#: Drops two characters, then runs itself again unless the head is in ``[c]``.
_FIND = "?".join(
    (
        "%%Tail?%%Tail?@@[x]?%%Swap?%%Empty?%%Makecontain?%%Store",
        _value("x"),
        _value("f"),
        _value("x"),
        "%%Head?%%Empty?%%Makecontain?@@?@@[c]?%%Obtain?%%Ifdisjoint",
    )
)


def _octet_chunk(bits: str) -> str:
    """Encode an 8k-bit string as k symbols, by where a byte is in the string."""
    places = de_bruijn(8)
    return "".join(
        chr(0x100 + places.index(bits[at : at + 8])) for at in range(0, len(bits), 8)
    )


_INLINE = 3


def _tails(k: int) -> str:
    """Code dropping ``2^k`` characters.

    Inline through 2^3 tails (55 chars against a 52-char call and its
    definition, 2026-12-26), a stored ``t{k}`` above.
    """
    if k <= _INLINE:
        return "?".join(["%%Tail"] * (1 << k))
    return _call(f"t{k}").replace(" ", "?")


#: Inputs that pick a row within one character of a chunk.
_WITHIN = (2, 3)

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


def _items(names: list[str], bodies: list[str]) -> str:
    """Put each named step's body on the stack, the first on top, on the next's name."""
    below = [_LAST, *names[:0:-1]]
    return " ".join(
        f"@@{name} @@{body}" for name, body in zip(below, bodies[::-1], strict=True)
    )


def _chunked(truth_table: str, n: int, essential: list[int], within: int) -> str | None:
    """Name 2^b-row chunks by their high inputs and index one by %%Tail steps.

    A character holds ``2^within`` rows: a hex digit names its four bits, and one
    of the byte symbols stands ahead of each bit of a string holding every byte, whose
    eight bits are then two characters apart from it on.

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
    octets = within == 3
    encoded = _octet_chunk if octets else _hex_chunk
    definitions = [
        (f"[{i:0{high}b}]", encoded(rows[i << b : (i + 1) << b]))
        for i in range(1 << high)
    ]
    if octets:
        definitions.append(("[f]", _FIND))
    else:
        # Hex nibble lookup: [0]..[f] -> 4-bit string.
        definitions += [(f"[{val:x}]", f"{val:04b}") for val in range(16)]
    definitions += [
        (f"[t{k}]", f"{_tails(k - 1)}?{_tails(k - 1)}")
        for k in range(_INLINE + 1, b - within)
    ]
    definitions.append(("[]", _step("1")))
    apart = [3, 2, 1] if octets else [1, 0]
    drops = dict(
        zip(essential[high:], [*range(b - within - 1, -1, -1), *apart], strict=True)
    )
    bodies = [
        _tails(drops[at]) if at in drops else ""
        for at in range(essential[high - 1] + 1, n)
    ]
    digit = essential[-within] - essential[high - 1] - 1
    named = [
        "%%Inputchar %%Concatenate" if at in essential else _DISCARD
        for at in range(essential[high - 1] + 1)
    ]
    chosen = "@@] %%Concatenate %%Obtain @@ %%Concatenateall"
    # Two fillers under the string the digit's %%Obtain joins.
    fillers, decoded = ["@@ @@"], f"@@[ %%Swap %%Concatenate {chosen}"
    if octets:
        bits = de_bruijn(8)
        pairs = "".join(chr(0x100 + at) + bit for at, bit in enumerate(bits))
        kept = "%%Empty %%Makecontain @@[c] %%Swap %%Store"
        fillers, decoded = [], f"{kept} @@00{pairs} {_call('f')} %%Tail"
    return " ".join(
        (
            f"@@[s] @@{_STORE_LOOP} %%Empty %%Makecontain %%Store @@x @@",
            *(f"@@{name} @@{body}" for name, body in definitions),
            _call("s"),
            _items(["[]"] * (len(bodies) - digit), bodies[digit:]),
            *fillers,
            _items(["[]"] * digit, bodies[:digit]),
            "@@ @@ @@[",
            *named,
            chosen,
            _call(""),
            "%%Head",
            decoded,
            _call(""),
            "%%Head %%Printtoconsole",
        )
    )


#: Reads an input and joins the set ``[c]`` with the code under the answers as the
#: separator, leaving the new code there, then runs the step named under it.
_DOUBLE = (
    "@@?@@[?%%Inputchar?%%Concatenate?@@]?%%Concatenate?%%Obtain?@@?%%Concatenateall?"
    "%%Swap?@@?%%Swap?@@?%%Swap?%%Obtain?@@?%%Concatenateall?%%Evaluatereplace"
)

#: Words of spaces, and one tail: joined with D between, ``[0]`` is D D and ``[1]``
#: is D D and one tail, whatever order the set joins in.
_DIGITS = " ".join(
    f"@@[{bit}] @@? @@?? @@{last} %%Empty" + " %%Makecontain" * 3 + " %%Store"
    for bit, last in (("0", "???"), ("1", "?%%Tail?"))
)


def _horner(truth_table: str, n: int, essential: list[int]) -> str | None:
    """Octet chunks indexed by drop code built Horner's way: no tails are written.

    The code D stands under the step names, empty at first; each low input
    doubles it and adds a tail on a 1 (:data:`_DOUBLE`), so after them it drops
    the row's characters.  The within inputs build it again from empty and one
    more join on ``[0]`` doubles it, as their bits are two characters apart.
    None unless every input is essential and there are seven, and without the
    byte symbols it indexes.
    """
    used, within = len(essential), 3
    if used < 7 or used < n or within not in _WITHIN:
        return None
    high = min(4, used // 2 - 1)
    b = used - high
    rows = read_at(truth_table, essential, n)
    definitions = [
        (f"[{i:0{high}b}]", _octet_chunk(rows[i << b : (i + 1) << b]))
        for i in range(1 << high)
    ]
    definitions += [("[f]", _FIND), ("[]", _DOUBLE)]
    pairs = "".join(chr(0x100 + at) + bit for at, bit in enumerate(de_bruijn(8)))

    def chain(k: int) -> str:
        return " ".join((f"@@{_LAST}", *["@@[]"] * (k - 1), "@@", _call("")))

    return " ".join(
        (
            f"@@[s] @@{_STORE_LOOP} %%Empty %%Makecontain %%Store @@x @@",
            *(f"@@{name} @@{body}" for name, body in definitions),
            _call("s"),
            _DIGITS,
            "@@ @@ @@[",
            *["%%Inputchar %%Concatenate"] * high,
            "@@] %%Concatenate %%Obtain @@ %%Concatenateall",
            chain(b - within),
            "%%Evaluate %%Head %%Empty %%Makecontain @@[c] %%Swap %%Store",
            f"@@00{pairs} {_call('f')} %%Tail",
            chain(within),
            "@@ @@[0] %%Obtain @@ %%Concatenateall %%Evaluate %%Head %%Printtoconsole",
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
    tails = ["?".join(["%%Tail"] * abs(weight)) for weight in middle]
    return " ".join(
        (
            *["%%Inputchar"] * live[0],
            *(
                f"@@{name} @@{body} %%Empty %%Makecontain %%Store"
                for name, body in steps.items()
                if name in names
            ),
            _items(names, tails),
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
    chunked = [_chunked(truth_table, n, essential, within) for within in _WITHIN]
    chunked.append(_horner(truth_table, n, essential))
    best = min(filter(None, chunked), key=len, default="")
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
