"""Character and native resource counts for FRACTRAN's two constructions."""

from collections.abc import Iterator
from itertools import product

from esolangs.languages.fractran.generator import _primes
from esolangs.languages.fractran.packed import (
    CHUNK,
    bank_count,
    bank_width,
    conversions,
    decoder,
    mover,
    power,
)


def _rising_digits(first: int, step: int, count: int) -> int:
    """Sum the decimal widths of ``first, first + step, ...`` at powers of ten."""
    digits = count * len(str(first))
    threshold: int = 10 ** len(str(first))
    while threshold <= first + step * (count - 1):
        digits += count - (threshold - first + step - 1) // step
        threshold *= 10
    return digits


def _chunked_size(n: int) -> int:
    """Price every word at its widest, then the rules no table changes."""
    size, width = bank_count(n), bank_width(n)
    primes = _primes(size + n + 4)[3:]
    banks, (swap, marker, *rest) = primes[:size], primes[size:]
    span, total = size * width, 1 << n
    floor, groups = 2 * (span + CHUNK), -(-total // span)
    rules = [
        f"5/{swap}",
        *conversions(rest),
        f"{power(5, 2 * CHUNK)}/{marker}",
        *mover(banks, swap, width),
        *decoder(CHUNK),
    ]
    chars = len(f"{power(5, floor + 1)}*{marker}") + sum(1 + len(x) for x in rules)
    chars += sum(3 + len(str(p)) for p in (*rest, 25))
    # A group is " ", "*" between words and "/5^" with its denominator.
    chars += 4 * groups + _rising_digits(floor, 2 * span, groups)
    full, tail = divmod(total, width)
    for rank, base in enumerate(banks):
        held = full // size + (rank < full % size)
        chars += held * (len(power(base, (1 << width) - 1)) + (rank > 0))
    if tail:
        rank = full % size
        chars += len(power(banks[rank], (1 << tail) - 1)) + (rank > 0)
    return chars


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Price maximal bank literals and sum decimal widths at powers of ten."""
    if n >= 8:
        return {"S": _chunked_size(n)}
    w = bank_width(n)
    primes = _primes(n + 2)[3:]
    full, tail = divmod(1 << n, w)
    groups = full + bool(tail)
    size = len(power(5, 2 * w + 1)) + sum(3 + len(str(p)) for p in (*primes, 25))
    size += sum(1 + len(rule) for rule in conversions(primes))
    size += sum(1 + len(rule) for rule in decoder(w))
    size += full * len(power(3, (1 << w) - 1))
    if tail:
        size += len(power(3, (1 << tail) - 1))
    # Each bank adds " /5^" and at least one denominator digit.
    size += 5 * groups
    threshold = 10
    while threshold <= 2 * w * groups:
        size += groups - (threshold - 1) // (2 * w)
        threshold *= 10
    return {"S": size}


def _bank_words(rules: list[str], count: int, width: int) -> Iterator[tuple[int, int]]:
    banks = rules[count : -3 * width]
    for group, rule in enumerate(reversed(banks)):
        numerator = rule.partition("/")[0]
        word = int(numerator[2:]) if "^" in numerator else int(numerator == "3")
        yield word, min(width, (2 << count) - group * width)


def _groups(rules: list[str]) -> tuple[int, list[int], list[list[int]]]:
    """Return essential inputs, bank primes and each group's words, lowest first."""
    # The marker's rule stands in for the last input, which needs none.
    kept = sum(rule.startswith("5^") for rule in rules)
    banks = _primes(bank_count(kept) + 3)[3:]
    last = next(i for i, rule in enumerate(rules) if rule.startswith("3*"))
    groups = []
    for rule in reversed(rules[kept : last - 1]):
        held = {}
        for term in rule.partition("/")[0].split("*"):
            base, _, exponent = term.partition("^")
            held[base] = int(exponent or 1)
        groups.append([held.get(str(base), 0) for base in banks])
    return kept, banks, groups


def _digits(words: list[int], width: int) -> list[list[int]]:
    """Split each word into chunks, lowest first."""
    mask = (1 << CHUNK) - 1
    return [[w >> at & mask for at in range(0, width, CHUNK)] for w in words]


def _chunked_steps(rules: list[str]) -> int:
    """Count reads, selection, marker, clears, guarded moves, the bit and the halt.

    Each unit of the addressed digit restores its guard one address at a time.
    """
    kept, banks, groups = _groups(rules)
    width, steps = bank_width(kept), 0
    span = len(banks) * width
    for group, words in enumerate(groups):
        digits = _digits(words, width)
        clears = sum(map(sum, digits))
        for offset in range(min(span, (1 << kept) - group * span)):
            rank, place = divmod(offset, width)
            chunk, bit = divmod(place, CHUNK)
            digit = digits[rank][chunk]
            guard = 2 * (rank * width + (chunk + 1) * CHUNK)
            reads = ((group * span + offset) >> 1).bit_count()
            found = digit.bit_count() - (digit >> bit & 1)
            steps = max(steps, reads + 5 + clears + digit * guard + found)
    return steps


def _held(prime: int, exponent: int) -> int:
    """Price one stored prime and its exponent."""
    return prime.bit_length() + exponent.bit_length() if exponent else 0


def _split_bits(swap: int, guard: int, total: int) -> int:
    """Price the widest ``swap**x * 5**(total - x)`` with ``x <= guard``.

    A width changes only at a power of two of either exponent.
    """
    powers = [1 << j for j in range(total.bit_length())]
    at = {0, guard, *(min(guard, p) for p in powers)}
    at.update(total - p for p in powers if total - p <= guard)
    return max(_held(swap, x) + _held(5, total - x) for x in at)


def _chunked_bits(rules: list[str]) -> int:
    """Price the conversions, each selected group and the restoring guards."""
    kept, banks, groups = _groups(rules)
    size, width = len(banks), bank_width(kept)
    swap, marker, *rest = _primes(size + kept + 4)[3 + size :]
    span = size * width

    address = 2 * (span + CHUNK) + 3
    waiting = sum(_held(prime, 1) for prime in (*rest, marker))
    peak = waiting + _held(5, address)
    for rank, prime in zip(range(len(rest), 0, -1), rest, strict=True):
        waiting -= _held(prime, 1)
        address += 2 << rank
        peak = max(peak, waiting + _held(5, address))
    for group, words in enumerate(groups):
        last = min(span, (1 << kept) - group * span) - 1
        stored = [_held(base, w) for base, w in zip(banks, words, strict=True)]
        peak = max(
            peak,
            sum(stored) + _held(marker, 1) + _held(5, 2 * last + 1),
            sum(stored) + _held(5, 2 * (last + CHUNK) + 1),
        )
        for rank, at in product(range(size), range(0, width, CHUNK)):
            # The widest address in a chunk dominates the others.
            if (low := rank * width + at) > last:
                continue
            top = min(last, rank * width + min(at + CHUNK, width) - 1)
            guard, total = 2 * (low + CHUNK), 2 * (top + CHUNK) + 1
            pair = _split_bits(swap, guard, total)
            rest_of = words[rank] & ((1 << at + CHUNK) - 1)
            below = sum(stored[:rank])
            for moved in range(1, (rest_of >> at) + 1):
                word = rest_of - (moved << at)
                peak = max(
                    peak, below + _held(banks[rank], word) + _held(3, moved) + pair
                )
    return peak + 1


def _packed_head(head: str) -> tuple[int, list[int]] | None:
    factors = head.split("*")
    if not factors[0].startswith("5^"):
        return None
    width = (int(factors[0][2:]) - 1) // 2
    bases = [int(term.split("^")[0]) for term in factors[1:]]
    return width, [p for p in bases if p not in (1, 25)]


def execution_terms(n: int, program: str) -> dict[str, int]:
    """Count conversions, the selected word's set bits, its address and the halt."""
    start, *rules = program.split()
    if rules[0].startswith("5/"):
        return {"E": _chunked_steps(rules)}
    packed = _packed_head(start)
    if packed is None:
        return {"E": n + 1}
    width, primes = packed
    steps = 0
    for group, (word, length) in enumerate(_bank_words(rules, len(primes), width)):
        clears = word.bit_count()
        for offset in range(length):
            reads = ((group * width + offset) >> 1).bit_count()
            steps = max(steps, reads + 3 + clears - ((word >> offset) & 1))
    return {"E": steps}


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """Price the all-ones conversion prefixes and each bank's last address."""
    start, *rules = program.split()
    if rules[0].startswith("5/"):
        return {"W": _chunked_bits(rules)}
    packed = _packed_head(start)
    if packed is None:
        head = start.split("*")
        if "^" in head[0] or head[0] == "2":
            value = int(head[0] == "2")
            factors = _primes(n + value)[value:]
            peak = sum(p.bit_length() + 1 for p in factors) + 3 * value
        else:
            # A requested narrow header can swap the root with the first state.
            largest = max(int(rule.partition("/")[0]) for rule in rules)
            peak = max(int(head[0]), largest).bit_length() + 1
            peak += sum(int(term.split("^")[0]).bit_length() + 1 for term in head[1:])
        return {"W": peak + 1}

    width, primes = packed
    address = 2 * width + 3
    remaining = sum(p.bit_length() + 1 for p in primes)
    peak = remaining + 3 + address.bit_length()
    for rank, prime in zip(range(len(primes), 0, -1), primes, strict=True):
        remaining -= prime.bit_length() + 1
        address += 2 << rank
        peak = max(peak, remaining + 3 + address.bit_length())
    for word, length in _bank_words(rules, len(primes), width):
        stored = 2 + word.bit_length() if word else 0
        peak = max(peak, stored + 3 + (2 * length - 1).bit_length())
    return {"W": peak + 1}
