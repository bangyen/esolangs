"""Sonata Boolean program generator: rules a row, a unary index or a state walk.

The input is the initial string.  One rule a row answering 1 rewrites it, and a last
rule answers 0 (:func:`_rows`); a constant table is that last rule.  From three inputs
a rule with one s-var a bit may keep the essential bits and append their table
(:func:`_indexed`): each kept bit doubles a unary index between ``@`` and ``#`` in one
rewrite (``_U_U``, or ``_U_Uu`` for a 1), each ``u`` strips a table entry, and
``@#^x_T->=^x`` leaves the answer.  A symbol may hold four rows (:func:`_blocked`).

A table that few states answer (:mod:`esolangs.generation.machine`) is rules
that eat one bit each, a marker naming the state (:func:`_walk`; n=12 two
adjacent ones: 130 chars).

Size:
    At most (n + 5)T + 2n + 5 chars as rows, T + 4n + 80 stored and T/4 + 4n + 321
    at four rows a symbol. n=4 parity: 72 chars, n=10 random 1847: 617 chars.

Decisions:
    Halving the table pairwise by a walking cursor (T + 101 chars) was not
    shipped: it transfers a collected rewriting generator step for step.
"""

from string import ascii_letters

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import machine
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

# After setup, a remaining bit matches the index rules; otherwise a nonempty
# index matches strip, and an empty one matches final. Those precede setup.
_RULES = """\
0_R@_U#_T->_R@_U_U#_T
1_R@_U#_T->_R@_U_Uu#_T
@u_U#^x_T->@_U#_T
{unpack}@#^x_T->=^x
{bits}->{kept}@#{stored}
"""
#: A spent index hands the head symbol to its ``c_I->_I@#rows`` rule.
_UNPACK = "@#^x_T!_I->^x_I\n"


def _name(k: int) -> str:
    """Return a symbol no input bit or rule marker can be."""
    return ascii_letters[k] if k < len(ascii_letters) else chr(0x100 + k)


def _bits(n: int) -> str:
    """Match an input of exactly ``n`` characters, an s-var each."""
    return "".join("^" + _name(k) for k in range(n))


def sonata(truth_table: str) -> str:
    """Build a Sonata program whose final string ends in ``truth_table[row]``."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        return _rest(n, bit)
    programs = [_rows(truth_table, n)]
    if n >= 3:  # Two s-vars would match the two-character answer again.
        others = _indexed(truth_table, n), _walk(truth_table, n)
        programs += [program for program in others if program]
    return min(programs, key=len)


def _rows(table: str, n: int) -> str:
    """Return a rule for each row answering 1, then 0 for the rest.

    The first matching rule rewrites.  An ignored input is an s-var, but at n=2,
    where a rule with one would match the two-character answer.
    """
    used = essential_inputs(table, n) if n > 2 else list(range(n))
    rules = []
    for row, bit in enumerate(read_at(table, used, n)):
        if bit == "1":
            # A row of no inputs still has a digit.
            read = dict(zip(used, f"{row:0{len(used)}b}", strict=False))
            pattern = "".join(read.get(i, f"^{_name(i)}") for i in range(n))
            rules.append(f"{pattern}->=1\n")
    return "".join(rules) + _rest(n, "0")


def _rest(n: int, bit: str) -> str:
    """Answer ``bit``; at n=2 the guards keep the answer itself unmatched."""
    rest = ("0^a", "1^a") if n == 2 else (_bits(n),)
    return "".join(f"{bits}->={bit}\n" for bits in rest)


def _indexed(table: str, n: int) -> str | None:
    """Return the shorter program that strips a stored table by a unary index."""
    used = essential_inputs(table, n)
    entries = read_at(table, used, n)
    kept = [f"^{_name(k)}" for k in used]
    # One s-var a bit, so input of another length halts unanswered.
    plain = _RULES.format(unpack="", bits=_bits(n), kept="".join(kept), stored=entries)
    return min(plain, _blocked(entries, kept, n) or plain, key=len)


def _blocked(entries: str, kept: list[str], n: int) -> str | None:
    """Store four rows a symbol, or None for under three inputs.

    The last two bits ride behind ``!``.  Once the others' index is spent,
    :data:`_UNPACK` leaves the head symbol before them, and its rule turns it into
    a table of its rows that those bits index as any other.
    """
    if len(kept) < 3:
        return None
    blocks = [entries[i : i + 4] for i in range(0, len(entries), 4)]
    names = {block: _name(k) for k, block in enumerate(dict.fromkeys(blocks))}
    rules = [f"{name}_I->_I@#{block}\n" for block, name in names.items()]
    stored = "".join(names[block] for block in blocks) + "!" + "".join(kept[-2:])
    return _RULES.format(
        unpack=_UNPACK + "".join(rules),
        bits=_bits(n),
        kept="".join(kept[:-2]),
        stored=stored,
    )


def _walk(table: str, n: int) -> str | None:
    """Return the rules of a state machine that eats one bit a rewrite, if any.

    The state is a marker ahead of the bits left; behind the last bit the
    marker alone is the answer, so no state is named a digit.  The last rule
    marks an input of exactly n characters with the start, so another length
    stays unanswered.
    """
    if (found := machine(table)) is None:
        return None
    answers = [
        f"{_name(state)}->={int(answer)}\n"
        for state, answer in enumerate(found.answers)
        if answer is not None
    ]
    moves = [
        f"{_name(state)}{bit}_T->{_name(to)}_T\n"
        for bit, row in enumerate(found.moves)
        for state, to in enumerate(row)
        if to is not None
    ]
    bits = _bits(n)
    return "".join(answers + moves) + f"{bits}->{_name(found.start)}{bits}\n"


def sonata_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return sonata(request.table)
