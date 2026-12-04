"""Character and native resource counts for FRACTRAN's two constructions."""

from collections.abc import Iterator

from esolangs.languages.fractran.generator import _primes
from esolangs.languages.fractran.packed import bank_width, conversions, decoder, power


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Price maximal bank literals and sum decimal widths at powers of ten."""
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
