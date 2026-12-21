"""REFRACTRAN's table as numerators, picked by the high inputs' primes.

Writing ``s`` for the high inputs and ``j`` for the low ones, the list holds

    decoder   per column ``j``, ascending, ``L_j/(k*z)`` then ``L_j*d_j/(k*z)``,
              ``L_j`` the low input primes of ``j`` and ``d_j`` the column's
    turn      ``y/q y/(t*z)``
    bank      per chunk ``s``, descending, ``N_s*g/A_s``: ``N_s`` the primes of
              the columns it marks, ``A_s`` the high input primes of ``s``

The scan meets a set's supersets first, so the first denominator it can divide
out is ``A_s`` itself.  Going back it meets the decoder the same way and takes
column ``j``'s marked or unmarked fraction, whose ``k`` is odd for answer one.
It then leaves forward.  Chunk 0 has no high prime and takes the root's ``t``;
the turn strips ``t`` from the other runs, which would fire chunk 0 as they leave.

A fraction just passed must not fire on the way back.  ``g`` exceeds that of
every later chunk whose columns include these, and no ``k`` divides an earlier
one.
"""

from functools import cache
from math import gcd, isqrt, prod

from esolangs.generation.fraction_templates import fraction_template
from esolangs.generation.projection import read_at
from esolangs.generation.template import TemplateLayout


def primes_through(bound: int) -> list[int]:
    """The primes up to ``bound``; a fresh list over a cached sieve."""
    return list(_sieve(bound))


@cache
def _sieve(bound: int) -> tuple[int, ...]:
    """Sieve each composite once, at its least prime factor.

    The bound depends only on the arity, and the exhaustive n=4 size test
    sieved five times a table (20,458 calls in 4,096 tables).
    """
    composite = bytearray(bound + 1)
    primes: list[int] = []
    for value in range(2, bound + 1):
        if not composite[value]:
            primes.append(value)
        for prime in primes:
            multiple = prime * value
            if multiple > bound:
                break
            composite[multiple] = 1
            if value % prime == 0:
                break
    return tuple(primes)


def bank_primes(n: int, low: int) -> tuple[list[int], int]:
    """The odd primes the fractions name, then the product of the decoder's own."""
    named = n + (1 << low) + 4
    rank = named + (1 << low) + 1
    primes = primes_through(2 * rank * (rank.bit_length() + 1))[1:rank]
    return primes[:named], prod(primes[named:])


def _subset(primes: list[int], chosen: int) -> int:
    return prod(p for k, p in enumerate(primes) if chosen >> k & 1)


def bank(table: str, n: int, used: list[int], low: int) -> TemplateLayout:
    """Hold ``2**low`` rows a fraction, ``table`` read at its ``used`` inputs."""
    table = read_at(table, used, n)
    high = len(used) - low
    width, chunks = 1 << low, 1 << high
    # Chunks marking each column; an unmarked row has the column's common answer.
    columns = [int(table[j::width][::-1], 2) for j in range(width)]
    common = [column.bit_count() * 2 > chunks for column in columns]
    columns = [
        column ^ ((1 << chunks) - 1) * flip
        for column, flip in zip(columns, common, strict=True)
    ]
    live = sum(map(bool, columns))

    # Primes by use, the smallest to the most: columns, low and high inputs, t z y q.
    uses = [column.bit_count() + bool(column) for column in columns]
    for k in range(low):
        taking = [columns[j] for j in range(width) if j >> k & 1]
        uses.append(len(taking) + sum(map(bool, taking)) + 1)
    uses += [chunks // 2 + 1] * high + [3, width + live + 1, 2, 1]
    named, own = bank_primes(len(used), low)
    label = [0] * len(uses)
    ranked = sorted(range(len(uses)), key=uses.__getitem__, reverse=True)
    for name, prime in zip(ranked, named, strict=True):
        label[name] = prime
    data, lows = label[:width], label[width : width + low]
    highs, (t, z, y, q) = label[width + low : -4], label[-4:]

    reserved = prod(named)
    foreign = reserved // prod(lows)
    # Every divisor of an earlier tag, so a tag dividing one is a set lookup.
    taken_divisors: set[int] = set()
    fractions = []
    for j, (column, flip) in enumerate(zip(columns, common, strict=True)):
        for marked in range(1 + bool(column)):
            taken = _subset(lows, j) * (data[j] if marked else 1)
            tag = 1 + (marked == flip)
            while gcd(tag, foreign * taken) > 1 or tag in taken_divisors:
                tag += 2
            for d in range(1, isqrt(tag) + 1):
                if tag % d == 0:
                    taken_divisors.update((d, tag // d))
            fractions.append(f"{taken}/{tag * z}")
    fractions += [f"{y}/{q}", f"{y}/{t * z}"]

    stored = []
    # A superset head has at least as many marks and is marked in every
    # column of ``marks``, so the least of those running maxima bounds its
    # guard: the exact superset query was quadratic in the chunks
    # (generation work x8.1 from n=12 to 14).
    above = [0] * (width + 2)
    column_max = [0] * width
    for s in range(chunks):
        marks = [j for j in range(width) if columns[j] >> s & 1]
        word = prod(data[j] for j in marks)
        guard = 1 + min([above[len(marks)], *(column_max[j] for j in marks)])
        while gcd(guard, 2 * own * (reserved // word)) > 1:
            guard += 1
        for count in range(len(marks), -1, -1):
            if above[count] >= guard:
                break
            above[count] = guard
        for j in marks:
            column_max[j] = max(column_max[j], guard)
        stored.append(f"{word * guard}/{_subset(highs, s) if s else t}")

    slots = [1] * n
    for k, prime in enumerate(reversed(lows + highs)):
        slots[used[k]] = prime
    return fraction_template(slots, fractions + stored[::-1], root=str(t))
