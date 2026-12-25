"""Prime exponents hold words of answers, several a fraction, another the row."""

from collections.abc import Iterator

from esolangs.generation.fraction_templates import fraction_template
from esolangs.generation.projection import essential_inputs, read_at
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


def packed(table: str, n: int, primes: list[int]) -> TemplateLayout:
    """Select a fraction of several words, then one chunk, then its bit.

    ``primes`` start at 7; the words take the shortest.  A marker raises the
    address by a chunk once selection ends, so the lowest has a guard too.
    """
    kept = essential_inputs(table, n)
    table = read_at(table, kept, n)
    # About sqrt(T)/n words would be shortest, but not poly n steps.
    size, (width, chunk) = max(2, len(kept) - 7), bank_shape(len(kept))
    banks, (swap, marker, *rest) = primes[:size], primes[size:]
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
    fractions.extend(decoder(chunk))
    root = f"{power(5, floor + 1)}*{marker}"
    return fraction_template(inputs, fractions, root=root)
