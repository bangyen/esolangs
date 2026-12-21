"""Snapshot-bit bounds."""

import re

from esolangs.languages.sendstuff._constant import _factor
from esolangs.languages.sendstuff.interpreter import _parse


def _frame_indices(n: int) -> int:
    """Total index widths over the largest parser shapes at each depth."""

    def nodes(j: int) -> int:
        """Most parser nodes at depth j: 4 per unequal-halves subtable, 1 else."""
        if j == n:
            return 4
        s, p = 1 << (n - j), 1 << j
        b = min(p, (1 << s) - (1 << (s // 2)))
        return 4 * b + min(p - b, 1 << (s // 2))

    later = nodes(n)
    bits = 0
    for depth in range(n - 1, -1, -1):
        later += nodes(depth)
        bits += (later - 3).bit_length()
    return bits


def _constant_bits(n: int, program: str) -> int:
    """At most this much: a waiting frame a digit, under the widest product.

    The digit at place ``i`` waits with its value, ``V S + y`` for
    ``V < 10^i/8``, while a 0 is tested and the digits below it run.  A frame
    spends 4 bits besides its value and node.
    """
    places = [len(zeros) for zeros in re.findall(r"\|_0(0*)\(Add!", program)]
    node = len(_parse(program).commands).bit_length()
    scale = 10 ** (5 << (len(places) - 4))
    waiting = peak = 0
    for rank, place in reversed([*enumerate(places)]):
        power = 10**place * scale
        product = (power // 8 + scale) * _factor(rank)
        peak = max(peak, waiting + 4 + node + product.bit_length())
        waiting += 4 + node + (power // 8 + scale).bit_length()
        peak = max(peak, waiting + 4 + node + (11 * power).bit_length())
    return peak + n.bit_length()


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """Identify unary readers or measure the generic frame index widths."""
    terms = execution_terms(n, program)
    if terms["P"]:
        return {"U": 0, "R": 0, "W": 0, "P": 1, "C": _constant_bits(n, program)}
    wide = 0 if terms["U"] else _frame_indices(n)
    return {"U": terms["U"], "R": terms["R"], "W": wide, "P": 0, "C": 0}


def execution_terms(_: int, program: str) -> dict[str, int]:
    """Identify unary readers and count the sends beyond the plain reader."""
    text = "".join(program.split())
    if "InputNumber" in text:
        # Reductions past the twelve that every such program spells.
        extra = sum(map(text.count, ("DivideBy", "ModuloBy", "Multiply"))) - 12
        return {"U": 0, "R": 0, "P": 1, "M": 7 * text.count("(Add!") + 7 + extra}
    if not text.startswith(">(Input>"):
        return {"U": 0, "R": 0, "P": 0, "M": 0}
    if "Constant" in text:
        return {"U": 1, "R": 1, "P": 0, "M": 0}
    return {"U": 1, "R": 2 * int("Divide48" in text), "P": 0, "M": 0}
