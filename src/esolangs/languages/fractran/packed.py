"""One prime exponent holds a bank of answers, another the row address."""

from collections.abc import Iterator
from decimal import Decimal

from esolangs.generation.fraction_templates import fraction_template
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.template import TemplateLayout
from esolangs.runtime.memory import format_integer


def bank_width(n: int) -> int:
    """Cap literal integers at O(2**n) bits and trim a decimal-width crossing."""
    width = min(n, 4) if n < 7 else n
    return width - (
        Decimal((1 << width) - 1).adjusted() > Decimal(1 << (width - 1)).adjusted()
    )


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


def decoder(width: int) -> Iterator[str]:
    """Test the addressed bit before clearing each remaining set bit."""
    for offset in reversed(range(width)):
        digit = power(3, 1 << offset)
        address = power(5, 2 * offset + 1)
        yield f"2/{digit}*{address}"
        yield f"1/{address}"
        yield f"1/{digit}"


def packed(table: str, n: int, primes: list[int]) -> TemplateLayout:
    """Map an odd address to a word, then clear its bits from high to low."""
    kept = essential_inputs(table, n)
    table = read_at(table, kept, n)
    width = min(bank_width(n), len(table))
    inputs = [1] * n
    primes = primes[: len(kept) - 1]
    for depth, base in zip(kept, (*primes, 25), strict=True):
        inputs[depth] = base
    fractions = list(conversions(primes))
    for lo in reversed(range(0, len(table), width)):
        word = int(table[lo : lo + width][::-1], 2)
        fractions.append(f"{power(3, word)}/{power(5, 2 * (width + lo))}")
    fractions.extend(decoder(width))
    return fraction_template(inputs, fractions, root=power(5, 2 * width + 1))
