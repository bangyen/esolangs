"""Prime exponents hold words of answers, several a fraction, another the row."""

from collections.abc import Iterator

from esolangs.generation.fraction_templates import fraction_template
from esolangs.generation.projection import read_at
from esolangs.generation.template import TemplateLayout
from esolangs.runtime.memory import format_integer


def bank_shape(n: int) -> tuple[int, int]:
    """Return the answers in a word and in a chunk, which one rule moves.

    A word is an exponent under ``2**(n + 4)``, so the integers stay O(2**n)
    bits; a chunk's digit takes up to ``2**chunk - 1`` firings.
    """
    return (n + 4, 8) if n > 8 else (n if n > 6 else 4, 4)


def power(base: int, exponent: int) -> str:
    """Spell one factor with its unit powers contracted."""
    if exponent == 0:
        return "1"
    if exponent == 1:
        return str(base)
    return f"{base}^{format_integer(exponent)}"


def conversions(primes: list[int]) -> Iterator[str]:
    """Consume the high input primes in descending address weight."""
    for rank, prime in zip(range(len(primes), 0, -1), primes, strict=True):
        yield f"{power(5, 2 << rank)}/{prime}"


def decoder(chunk: int) -> Iterator[str]:
    """Test the addressed bit before clearing each remaining set bit."""
    for offset in reversed(range(chunk)):
        digit = power(3, 1 << offset)
        address = power(5, 2 * offset + 1)
        yield f"2/{digit}*{address}"
        yield f"1/{address}"
        yield f"1/{digit}"


def halving(a: int, c: int, q: int, b: int, y: int) -> list[str]:
    """Halve the addressed chunk's ``3**digit`` once an address unit; read the residue.

    The mover leaves the digit on 3 and ``5**(2 offset + 1)``.  The last
    fraction, ``a/5``, starts a pass once nothing else fires: ``a`` and ``b``
    ping-pong to halve the 3s onto ``q``, then with two 5s left the residue
    drops and ``c`` and ``y`` move ``q`` back to 3; with one 5 left the residue
    is the bit.  The loop has 11 fractions whatever the chunk.
    """
    return [
        f"{a}/{b}",
        f"{c}/{y}",
        f"{b}*{q}/{a}*9",
        f"{c}/{a}*75",
        f"{c}/{a}*25",
        f"{y}*3/{c}*{q}",
        f"{a}/{c}",
        f"2/{a}*3",
        f"1/{q}",
        f"1/{a}",
        f"{a}/5",
    ]


def word(answers: str) -> int:
    """Read a word's answers with the first in the lowest bit."""
    return int(answers[::-1] or "0", 2)


def mover(banks: list[int], swap: int, width: int, chunk: int) -> Iterator[str]:
    """Move the addressed chunk to prime 3 and clear every other one.

    Chunks run down from the highest address.  Those above the addressed one
    clear; its guard consumes the address into ``swap``, which the first rule
    of the program restores, so it fires once a unit.  Spent, the address
    drops below every guard and the rest clear.
    """
    for rank in reversed(range(len(banks))):
        for offset in reversed(range(0, width, chunk)):
            digit = power(banks[rank], 1 << offset)
            address = 2 * (rank * width + offset + chunk)
            guard = power(5, address)
            yield f"3*{power(swap, address)}/{guard}*{digit}"
            yield f"1/{guard}"
            yield f"1/{digit}"


def packed(
    table: str, kept: list[int], n: int, primes: list[int], *, halved: bool = False
) -> TemplateLayout:
    """Select a fraction of several words, then one chunk, then its bit.

    ``primes`` start at 7; the words take the shortest.  A marker raises the
    address by a chunk once selection ends, so the lowest has a guard too.
    ``halved`` reads the bit by :func:`halving`, whose loop does not grow with
    the chunk: words of k + 8 answers, chunks of up to 10, max(2, k - 8) words
    a fraction, k inputs kept.
    """
    table = read_at(table, kept, n)
    k = len(kept)
    # About sqrt(T)/n words would be shortest, but not poly n steps.
    size, (width, chunk) = max(2, k - 7), bank_shape(k)
    if halved:
        size, width, chunk = max(2, k - 8), k + 8, min(k + 8, 10)
    banks, (swap, *rest) = primes[:size], primes[size:]
    states = rest[:5] if halved else []
    marker, *rest = rest[len(states) :]
    rest = rest[: len(kept) - 1]
    inputs = [1] * n
    for depth, base in zip(kept, (*rest, 25), strict=True):
        inputs[depth] = base
    span = size * width
    floor = 2 * (span + chunk)
    fractions = [f"5/{swap}", *conversions(rest)]
    for lo in reversed(range(0, len(table), span)):
        words = (word(table[at : at + width]) for at in range(lo, lo + span, width))
        held = [power(b, w) for b, w in zip(banks, words, strict=True) if w]
        fractions.append(f"{'*'.join(held) or 1}/{power(5, floor + 2 * lo)}")
    fractions.append(f"{power(5, 2 * chunk)}/{marker}")
    fractions.extend(mover(banks, swap, width, chunk))
    fractions.extend(halving(*states) if halved else decoder(chunk))
    root = f"{power(5, floor + 1)}*{marker}"
    return fraction_template(inputs, fractions, root=root)


#: Answers a word of the direct route: ``2**OFFSET`` rows a group, a fixed rule.
OFFSET = 4


def _slot(
    base: int, weight: int, primes: list[int], trades: list[str], limit: int
) -> int:
    """Spell an input of ``weight`` units of ``base``: a power, or a prime and a trade.

    A power up to ``limit``, which the interpreter indexes whole, is written
    when no longer than a prime of its own and the fraction trading it.
    """
    if (literal := int(base**weight)) <= limit:
        trade = len(str(primes[0])) + 1 + len(f"{power(base, weight)}/{primes[0]}")
        if len(str(literal)) <= trade:
            return literal
    prime = primes.pop(0)
    trades.append(f"{power(base, weight)}/{prime}")
    return prime


def direct(
    table: str,
    kept: list[int],
    n: int,
    primes: list[int],
    *,
    group: bool = True,
    limit: int = 0,
) -> TemplateLayout:
    """Put one word straight on 3, picked by the high inputs; halve it by the low.

    The high inputs count a group ``g`` on ``primes[0]``, which the root holds
    once; the low ``OFFSET`` put twice the offset on 5.  The fractions
    ``3**word / primes[0]**(g + 1)`` run highest first, so the first that divides
    takes every count and fires once, leaving the word on 3 and
    ``5**(2 offset + 1)``: the :func:`halving` loop's contract.  Without
    ``group`` the whole row is on 5 and a word's fraction tests a floor on it.
    An input slot is a power of its base up to ``limit`` where that is shorter.
    """
    table = read_at(table, kept, n)
    k, words = len(kept), 1 << OFFSET
    count = primes.pop(0) if group else 5
    states, primes = primes[:5], primes[5:]
    inputs = [1] * n
    trades: list[str] = []
    high = k - OFFSET
    for rank, depth in enumerate(kept):
        if rank < high and group:
            inputs[depth] = _slot(count, 1 << (high - 1 - rank), primes, trades, limit)
        else:
            inputs[depth] = _slot(5, 2 << (k - 1 - rank), primes, trades, limit)
    floor = 2 * words
    fractions = trades
    for g in reversed(range(1 << high)):
        answers = power(3, word(table[g * words : (g + 1) * words]))
        test = power(count, g + 1) if group else power(5, floor + 2 * g * words)
        fractions.append(f"{answers}/{test}")
    fractions.extend(halving(*states))
    root = f"{5 * count}" if group else power(5, floor + 1)
    return fraction_template(inputs, fractions, root=root)
