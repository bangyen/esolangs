"""One lookup by a signed sum that array 0 keeps modulo the I/O modulus.

At 255 eight doublings are the identity, so an input weighs any power of two
of either sign, in any order, by the doublings after it.  An odd factor adds
the input's cell that many times (:func:`_times`), 39 chars each.  The sum is
under 255, too low to pass the code, so the table goes first, behind a jump
that doubles one array.
"""

from collections.abc import Sequence

from esolangs.generation.projection import WeightedLookup
from esolangs.languages.slow_acv_mammalian._sums import DOUBLE, Sum, answers
from esolangs.languages.slow_acv_mammalian.dialect import ARRAYS, MammalianModuli

#: After one SEED array k's head is k + 1, so SPRINT from k reaches 2k + 1.
_CYCLE = (0, 1, 3, 7, 15, 8, 17, 12, 2, 5, 11)
#: An array on the cycle whose head, 13, is odd.
_ODD = 12
#: Arrays the opening jump may double: the ring reads past them.
_LAUNCH = (1, 3, 7, 8, 17)

#: With array 0 ``[h, 0, S, B]``: the same cells with ``S + 2 (B + h)`` for S.
_TWICE = ["DIGEST", "EXCRETE", "CONSUME", "CONSUME", "EXCRETE"] * 2
#: The same to ``[h, 0, S + B + h]``.
_ONCE = ["EXCRETE", "DIGEST", "EXCRETE", *["CONSUME"] * 3]


def ringed(lookup: WeightedLookup, moduli: MammalianModuli) -> str | None:
    """Return the program that indexes by the ring's sum, or None.

    Its SEEDs are the fewest that leave room: more were shorter for no lookup.
    """
    if (moduli.cell_modulus, moduli.io_modulus) != (256, 255):
        return None
    weights, table = lookup
    if len(table) >= moduli.io_modulus:
        return None
    late = next(k for k, weight in enumerate(reversed(weights)) if weight)
    # The table runs with array 0's head, the SEEDs so far, a multiple of 23.
    for seeds in range(ARRAYS, moduli.cell_modulus, ARRAYS):
        st = Sum(moduli)
        _read(st, weights)
        st.seed(seeds - st.seeds)
        _reduce(st)
        rows = answers(table, late, st)
        end = st.rest + len(rows) + 1
        opening = min(
            (_opening(array, end) for array in _LAUNCH), key=lambda jump: jump[1]
        )
        first = st.rest - (moduli.leapfrog_resume == "at")
        if len(opening[0]) >= first or st.rest + len(table) > st.io:
            continue
        # The digit's array is its head alone, so the last LEAPFROG halts.
        tokens = [*opening[0], *["SEED"] * (first - len(opening[0])), *rows]
        tokens.append("LEAPFROG")
        tokens += ["SPRINT"] * (opening[1] - len(tokens))
        hops = len(_CYCLE) - _CYCLE.index(opening[2])
        tokens += ["EXCRETE", *["SPRINT"] * hops, *st.out[1:], "DIGEST", "LEAPFROG"]
        return " ".join(tokens)
    return None


def _opening(array: int, end: int) -> tuple[list[str], int, int]:
    """Return the first jump past ``end``, where it lands, and its array."""
    total = array + 1
    doublings = 0
    while total - array - 1 < end:
        total += total % 255
        doublings += 1
    jump = ["SEED", *["SPRINT"] * _CYCLE.index(array), *[*DOUBLE] * doublings]
    return [*jump, "DIGEST", "LEAPFROG"], total - array - 1, array


def _read(st: Sum, weights: Sequence[int]) -> None:
    """Read the inputs into array 0's sum by weight.

    The least row's sum: a positive weight counts on a 1, a negative one on a
    0.  Trailing ignored inputs stay unread.
    """
    reads = [(i, weight) for i, weight in enumerate(weights) if weight]
    last = -1
    # Whether array 0 is ``[h, 0, S]``.
    flat = False
    for (i, weight), (_, after) in zip(reads, [*reads[1:], (0, 1)], strict=True):
        ignored = i - last - 1
        st.discard(ignored)
        last = i
        odd, turn = _odd(weight)
        if odd > 1 and (ignored or not flat):
            _reduce(st)
        cell = ord("0")
        if weight > 0:
            st.out.append("ACCEPT")
        else:
            # Array 12's sum is 13, and 48 + b XOR 13 is 61 - b.
            cell = ord("1") ^ _ODD + 1
            hops = _CYCLE.index(_ODD)
            st.out += [*["SPRINT"] * hops, "DIGEST", "ACCEPT", "DIGEST"]
            st.out += ["SPRINT"] * (len(_CYCLE) - hops)
        st.rest += cell
        st.size += 1
        if odd > 1:
            st.out += _TWICE * (odd // 2) + _ONCE
            st.rest += (odd - 1) * cell + odd * st.head(0)
            st.rest %= st.io
            st.size = 3
        turn = (turn - _odd(after)[1]) % 8
        st.double(turn)
        flat = odd > 1 and not turn


def _odd(weight: int) -> tuple[int, int]:
    """Return a weight's odd part, unsigned, and how often that is doubled."""
    weight = abs(weight)
    turn = (weight & -weight).bit_length() - 1
    return weight >> turn, turn


def _reduce(st: Sum) -> None:
    """Leave array 0 its head, a zero and its sum modulo the I/O modulus.

    The sum is appended, then a zero, so CONSUMEs take every cell from the
    first to the sum, the sum last, and it is appended again.
    """
    st.out += ["DIGEST", *["EXCRETE"] * 2, *["CONSUME"] * st.size, "EXCRETE"]
    st.rest = (st.head(0) + st.rest) % st.io
    st.size = 3
