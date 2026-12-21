"""Character bound: a stored table whose words take every value equally often."""

from functools import cache

from esolangs.languages.shakespeare.generator import _cast_pool
from esolangs.languages.shakespeare.stored import _play, _read, spell

#: Rows a word whose values all fit the cast.
_SIZES = range(2, 8)
#: The actors' own values leave no name for their doubles, and parity of the
#: name count picks "[Exit" or "[Exeunt]".
_SLACK = 90


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Return ``S``, at most which the shortest play of ``n`` inputs takes.

    An ignored input halves the table and unrolls the reads.
    """
    return {"S": max(min(_full(m, n, k) for k in _SIZES) for m in range(1, n + 1))}


@cache
def _full(kept: int, n: int, size: int) -> int:
    """Price the play of ``size`` rows a word that names every value there is.

    A value not used only saves: its double is then spelled longer by less
    than its own name and line.  Names go by use, shortest first, so a word is
    at most as long as the mean name.
    """
    rows = 1 << kept
    words = -(-rows // size)
    pool = _cast_pool()
    count = (1 << size) - 2
    lengths = sorted(len(name) for name in pool[3 : 3 + count])
    mean = max(4, -(-sum(lengths) // count))
    # All-zero words name nothing, so what is left is the fixed text.
    fixed = len(_play("0" * rows, [True] * kept, size, 0, pool))
    fixed += (10 + mean - len("Remember zero.")) * words
    if kept < n:
        listen = len(f"{pool[1]}:Listen to your heart.")
        # An ignored input is one sentence, and its gap may unroll every loop.
        reads = sum(map(len, _read([True] * kept, *pool[:3])))
        unrolled = kept * len(f"{pool[0]}:You are the sum of I and twice you.")
        fixed += unrolled + n * listen - reads
    halves = sum(lengths[-(count // 2) :]) * 2
    prefixes = sum(len(spell(value, {value // 2: ""})) for value in range(2, count + 2))
    # "Name,a." then half of "[Enter A and B]B:You are .A:You are .[Exeunt]".
    return fixed + 3 * sum(lengths) + 25 * count + halves + prefixes + _SLACK
