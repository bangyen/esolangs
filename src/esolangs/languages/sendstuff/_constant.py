"""SendStuff's table as one constant, divided by a power the inputs build.

``InputNumber`` reads all the bits as one decimal number ``V``.  The program
carries ``V*S + y``, ``S`` a power of ten above every ``y``, and takes ``V``'s
digits from the top, the one with weight ``10^i S`` in the node ``_0..0``:

    a 1   is taken off, the value multiplied by ``F`` and reduced modulo
          ``(F-1) S``, which turns ``V*S*F + y*F`` into ``V*S + y*F``
    a 0   is reflected twice, ``c % x = c - x`` for ``c/2 < x < c``, so that the
          ``Subtract`` between them stops a 1

``F`` is ``2, 4, 16, 256`` for the last four inputs and ``10^(5*2^k)`` above, so
row ``16a + b`` ends at ``y = 10^(5a) 2^b``.  The constant has five digits per
16 rows, ``constant // y`` odd where the row is 1.

The runs of digits are macros named by the zeros of their level, as the nodes
are, so one parameter gives a level its node, weight and factor.  A run writes
the one before with its argument doubled.
"""

from itertools import pairwise
from math import isqrt

#: ``L``: a 0 goes on to the node named by one zero less.  ``H``: both bits, the
#: factor a run.  ``K``: both bits, the factor and one less in ``m`` and ``n``.
_LEVELS = (
    "@L(>(Add 9%!S>(Modulo 11%!S>(Subtract 1%!S>(Add 9%!S>(Modulo 10%!S>_%))))))"
    "@H(!L % >(Subtract 1%!S>(Multiply 1!% 0 >(ModuloBy !% 9!S>_%))))"
    "@K(!L:%;>(Subtract 1%!S>(Multiply !m% :;>(ModuloBy !n% :;!S>_%))))"
)


def packed_rows(table: str) -> str:
    """Return the constant: bit ``b`` of ``constant // 10^(5a)`` is row ``16a+b``.

    The digits above a word reach its 16 bits, so each is solved from the top.
    """
    digits = []
    above = 0
    for start in range(len(table) - 16, -1, -16):
        above = above * 10**5 % (1 << 16)
        word = (int(table[start : start + 16][::-1], 2) - above) % (1 << 16)
        digits.append(f"{word:05d}")
        above += word
    return "".join(digits).lstrip("0") or "0"


def _factor(rank: int) -> int:
    """What a 1 of the ``rank``-th used digit multiplies ``y`` by."""
    return 1 << (1 << rank) if rank < 4 else int(10 ** (5 << (rank - 4)))


def constant_table(table: str, n: int, used: list[int]) -> str:
    """Look ``table``, read at the ``used`` inputs of ``n``, up in one constant.

    Needs five used inputs: through four the factors are literals.
    """
    low = n - 1 - used[-1]
    at = [n - 1 - low - i for i in reversed(used)]
    root = [f"(DivideBy {10**low}>"] if low else []
    # Reducing modulo (F-1) S must leave the digits below alone.
    if all(10**place // 9 + 2 <= _factor(rank) for rank, place in enumerate(at)):
        if used[0]:
            root.append(f"(ModuloBy {10 ** (at[-1] + 1)}>")
    else:
        # Collect the used digits under the rest, then drop what is left.
        count, rank = len(at), len(at)
        root.append(f"(Multiply {10**count}>")
        for place in range(n - 1 - low, -1, -1):
            modulus = 10 ** (place + count)
            if place in at:
                rank -= 1
                modulus -= 10**rank
            root.append(f"(ModuloBy {modulus}>")
        at = list(range(count))

    runs = ["0" * place for place in at[4:]]
    out = [f"@{runs[0]}(%%%%%)"]
    out += [f"@{run}(!{half}:%%;)" for half, run in pairwise(runs)]
    out += [f"@S(!{runs[-1]}:00;%)", _LEVELS]
    for rank, place in enumerate(at[:4]):
        zeros, factor = "0" * place, _factor(rank)
        out.append(f"@m{zeros}({factor})@n{zeros}({factor - 1})")
    out.append(f"|_(Divide {packed_rows(table)}>(ModuloBy 2>(Add 48>(Output))))")
    for place in range(at[-1] + 1):
        zeros = "0" * place
        if place not in at:
            out.append(f"|_0{zeros}(ModuloBy 1{zeros}!S>_{zeros})")
            continue
        # An empty argument is spelled out, or it would take the next sigil.
        level = "H" if place in at[4:] else "K"
        out.append(f"|_0{zeros}(Add!{level} {zeros or ':;'})")
    out += [">(InputNumber>", *root, f"(Multiply 1!S>(Add 1>_{'0' * (at[-1] + 1)}"]
    return "".join(out)


def split_constant(program: str) -> str:
    """Spell the constant in macros, so that lines can break inside it."""
    start = program.index("(Divide ") + len("(Divide ")
    digits = program[start : program.index(">", start)]
    size = 8 + isqrt(len(digits))
    pieces = [digits[at : at + size] for at in range(0, len(digits), size)]
    return (
        "".join(f"@p{at}({piece})" for at, piece in enumerate(pieces))
        + program[:start]
        + "".join(f"!p{at}" for at in range(len(pieces)))
        + ":;"
        + program[start + len(digits) :]
    )
