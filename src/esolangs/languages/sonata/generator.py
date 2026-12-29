"""Sonata Boolean program generator: rules a row, a row index or a state walk.

The input is the initial string.  One rule a row answering 1 rewrites it, and a last
rule answers 0 (:func:`_rows`); a constant table is that last rule.  From three inputs
a rule with one s-var a bit may keep the essential bits and append their table
(:func:`_indexed`): one rule moves each kept bit behind a doubled index between ``@``
and ``#`` (``_U_U^b``), so the index holds the row's count of ``1``s, each ``1``
strips a table entry, and ``_U#^x_T->^x`` leaves the answer.  When every input is
kept, ``^a_I^z`` takes the input instead of an s-var a bit: no intermediate
string reaches it, and the one-character answer cannot match it.  A symbol may hold
two rows (:func:`_paired`) or several (:func:`_packed`).  The final string is the
answer alone, but behind ``=`` at n=1, where an input rule would match it.

A table that few states answer (:mod:`esolangs.generation.machine`) is rules
that eat one bit each, a marker naming the state (:func:`_walk`; n=12 two
adjacent ones: 127 chars, 2026-12-29).

Size:
    At most (n + 4)T + 2n + 4 chars as rows, T + 4n + 62 stored (T + 74 with
    every input kept), T/2 + 4n + 92 in pairs (T/2 + 104) and
    T/k + 10*2^k + 2k + 4n + 105 at k rows a symbol. n=4 parity: 70 chars,
    n=8 random 1847: 232 chars,
    n=10 random 1847: 569 chars.

Decisions:
    Halving the table pairwise by a walking cursor (T + 101 chars) was not
    shipped: it transfers a collected rewriting generator step for step.
"""

from itertools import pairwise
from string import ascii_letters

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output, de_bruijn
from esolangs.generation.machine import machine
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

# After setup, a remaining bit matches the index rule; otherwise an index
# holding a 1 matches strip, and one of 0s alone matches final. Those precede
# setup, which the one-character answer cannot match.
_RULES = """\
^b_R@_U#_T->_R@_U_U^b#_T
_A1_U#^x_T->_A_U#_T
{pairs}_U#^x_T->^x
{bits}->{kept}@#{stored}
"""
#: The last input answers where a pair of rows is 01, and indexes 10.
_PAIRS = "_U#a_T^z->^z\n_U#b_T^z->^z@#10\n"
#: Any input of two or more characters, when every one is kept.
_ANY = "^a_I^z"
#: The same with symbols: the index strips one for its rows, and ``R`` is the bits
#: and then the table.  What is left of it goes behind the head symbol, one more
#: than the rows to skip, and each rename in ``{chain}`` sends the symbol to the end,
#: from where it comes back with a unit more.
_PACKED = """\
0_R@_U->_R@_U_U
1_R@_U->_R@_U_Uu
^x_T@{strip}_U->_T@_U
^x_T@_U->^xu_U
u_I^s->^suu_I
{first}_I->+{windows}_I
{chain}_T^xu_U->_T_U
+_T^x->^x
{bits}->{kept}{stored}@
"""
_PAIR = {"00": "0", "01": "a", "10": "b", "11": "1"}
#: Rows a symbol may stand for.
_SIZES = range(3, 9)
#: Symbols: no digit, and no character of the rules'.
_SYMBOLS = ascii_letters.replace("u", "")


def _name(k: int) -> str:
    """Return a symbol no input bit or rule marker can be."""
    return ascii_letters[k] if k < len(ascii_letters) else chr(0x100 + k)


def _bits(n: int) -> str:
    """Match an input of exactly ``n`` characters, an s-var each."""
    return "".join("^" + _name(k) for k in range(n))


def sonata(truth_table: str) -> str:
    """Build a Sonata program whose final string is ``truth_table[row]``."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        return _rest(n, bit)
    programs = [_rows(truth_table, n)]
    if n >= 3:  # Below, a rule a row is the shortest (every n=2 table).
        others = _indexed(truth_table, n), _walk(truth_table, n)
        programs += [program for program in others if program]
    return min(programs, key=len)


def _rows(table: str, n: int) -> str:
    """Return a rule for each row answering 1, then 0 for the rest.

    The first matching rule rewrites, and an ignored input is an s-var.
    """
    used = essential_inputs(table, n)
    rules = []
    for row, bit in enumerate(read_at(table, used, n)):
        if bit == "1":
            # A row of no inputs still has a digit.
            read = dict(zip(used, f"{row:0{len(used)}b}", strict=False))
            pattern = "".join(read.get(i, f"^{_name(i)}") for i in range(n))
            rules.append(f"{pattern}->{_mark(n)}1\n")
    return "".join(rules) + _rest(n, "0")


def _rest(n: int, bit: str) -> str:
    """Answer ``bit`` for any input of ``n`` characters."""
    return f"{_bits(n)}->{_mark(n)}{bit}\n"


def _mark(n: int) -> str:
    """Return what goes before an answer: ``=`` at n=1, where a rule reads one bit."""
    return "=" if n == 1 else ""


def _indexed(table: str, n: int) -> str | None:
    """Return the shortest program that strips a stored table by a unary index."""
    used = essential_inputs(table, n)
    entries = read_at(table, used, n)
    bits, kept = _bits(n), "".join(f"^{_name(k)}" for k in used)
    setups = [(bits, kept)]
    if len(used) == n:  # Nothing to drop: one m-var takes the middle bits.
        setups.append((_ANY, _ANY))
    stored = [
        program
        for setup in setups
        for program in (
            _RULES.format(bits=setup[0], kept=setup[1], stored=entries, pairs=""),
            _paired(entries, *setup),
        )
    ]
    packed = [_packed(entries, size, bits, kept) for size in _SIZES]
    return min(filter(None, [*stored, *packed]), key=len)


def _paired(entries: str, bits: str, kept: str) -> str | None:
    """Store two rows a symbol, the last bit kept behind them to pick one."""
    pairs = [_PAIR[entries[at : at + 2]] for at in range(0, len(entries), 2)]
    stored = "".join(pairs) + kept[-2:]
    return _RULES.format(bits=bits, kept=kept[:-2], stored=stored, pairs=_PAIRS)


def _packed(entries: str, size: int, bits: str, kept: str) -> str:
    """Store ``size`` rows a symbol, each symbol's rows where it starts in a string.

    :func:`.de_bruijn` holds every run of ``size`` rows once.  A symbol is renamed to
    the one whose rows start a place before, adding a unit, down to the first, which
    is rewritten to the string, reversed: the units strip it to the row.
    """
    rows = de_bruijn(size)
    symbols = [
        _SYMBOLS[k] if k < len(_SYMBOLS) else chr(0x100 + k - len(_SYMBOLS))
        for k in range(1 << size)
    ]
    names = {rows[k : k + size]: symbol for k, symbol in enumerate(symbols)}
    entries += "0" * (-len(entries) % size)
    blocks = [entries[at : at + size] for at in range(0, len(entries), size)]
    return _PACKED.format(
        strip="u" * size,
        first=symbols[0],
        # The unit that is one more strips the last.
        windows=rows[::-1] + "0",
        chain="".join(f"{b}_I->_I{a}\n" for a, b in pairwise(symbols)),
        bits=bits,
        kept=kept,
        stored="".join(names[block] for block in blocks),
    )


def _walk(table: str, n: int) -> str | None:
    """Return the rules of a state machine that eats one bit a rewrite, if any.

    The state is a marker ahead of the bits left; behind the last bit the
    marker alone is the answer, so no state is named a digit.  The last rule
    marks an input of n characters with the start.
    """
    if (found := machine(table)) is None:
        return None
    answers = [
        f"{_name(state)}->{int(answer)}\n"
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
