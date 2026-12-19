"""Executed command and snapshot-bit bounds."""

import re

from esolangs.generation.helpers import _ASCII_ZERO
from esolangs.languages.rotfuck.dialect import ROTFUCK_CYCLES


def _constant_details(n: int, p: str) -> tuple[str, int, int] | None:
    """Native constants start with a read; lookups start by planting their strip."""
    if not p.lstrip().startswith(","):
        return None
    positions = [i for i, c in enumerate(p) if c in ROTFUCK_CYCLES["backward"]]
    source = "".join(p[i] for i in positions)
    if not source.startswith(",") or len(source) not in (n + 26, n + 27):
        return None
    second = "," if n > 1 else ">"
    for rotation, cycle in ROTFUCK_CYCLES.items():
        if source[1] == cycle[(cycle.index(second) - 1) % 8]:
            # Six trips execute the body/closing bracket span five extra times.
            return rotation, len(source), positions[n + 23] - positions[n + 7]
    return None


def _forward(program: str) -> bool:
    """A positive0/1 strip begins >> or +>>, whose second glyph names the cycle."""
    chars = "".join(c for c in program if c in ROTFUCK_CYCLES["backward"])
    return len(chars) >= 2 and chars[1] == "-"


def _negated(program: str, *, forward: bool) -> tuple[int, int]:
    """Return a fold's negated reads and the length of its strip.

    Loops cycle in multiples of eight, so command ``i`` always executes at
    rotation ``i``.  Only a negated read restores its bias with 49 ``+``.
    """
    cycle = ROTFUCK_CYCLES["forward" if forward else "backward"]
    chars = [c for c in program if c in cycle]
    text = "".join(cycle[(cycle.index(c) + i) % 8] for i, c in enumerate(chars))
    runs = [len(run) for run in re.findall(r"\++", text)]
    return runs.count(_ASCII_ZERO + 1), text.index(",")


def _raw_execution(n: int, *, forward: bool, folded: bool) -> int:
    """All-one digits maximize the bounded-byte Horner/walk cost.

    A negated bit lacks the bias, so a folded digit takes the byte ceilings.
    """
    widths = ([n % 5] if n % 5 else []) + [5] * (n // 5)
    steps, shift = 3 * (1 << n) - 2 + 50, 0
    for width in widths:
        steps += 1
        for j in range(1, width):
            partial = 49 * ((1 << j) - 1) % 256
            twice = 2 * partial % 256
            if folded:
                partial, twice = 255, 254
            steps += 7 + (16 if forward else 8) * partial + 16 * twice
        bias = -48 * ((1 << width) - 1) % 256
        steps += 128 if folded else min(bias, 256 - bias)
        stride, count = 2 << shift, (1 << width) - 1
        even = (stride.bit_length() - 1) % 2 == 0
        inner = 4 * stride + (16 if forward else 8)
        other = (4 * stride + 16 * (1 + even)) // 3
        other += 8 * (not even) if forward else 0
        steps += 1 + count * other + count * (count + 1) // 2 * inner
        shift += width
    return steps


def execution(n: int, p: str) -> int:
    """Default exact finite rungs; raw digits use the same derived loop costs."""
    if details := _constant_details(n, p):
        return len(p) + 5 * details[2]
    forward = _forward(p)
    negated, strip = _negated(p, forward=forward)
    if n >= 7:
        bound = _raw_execution(n, forward=forward, folded=negated > 0)
    elif forward:
        bound = 199 if n == 1 else 12 * (1 << (2 * n)) + 55 * (1 << n) + 7 * n - 21
    else:
        bound = 183 if n == 1 else 8 * (1 << (2 * n)) + 43 * (1 << n) + 15 * n - 5
    if negated:
        # A negated read takes 838 commands (454 forward) on either bit,
        # against 49, or one raw; the fold's strip replaces the full one.
        plain = 1 if n >= 7 else _ASCII_ZERO + 1
        bound += negated * ((454 if forward else 838) - plain)
        bound += strip - (3 * (1 << n) - 2)
    # Comment cells execute without rotating; a retained count walk can visit
    # its body255*256/2 times. Default finite-rung formulas are unchanged.
    return bound + 32768 * sum(c not in ROTFUCK_CYCLES["backward"] for c in p)


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """Retain constant rotation details or the low-arity execution ceiling."""
    if details := _constant_details(n, program):
        rotation, size, _ = details
        return {"C": 1, "F": int(rotation == "forward"), "S": size, "X": 0}
    return {"C": 0, "F": 0, "S": 0, "X": execution(n, program) if n <= 6 else 0}
