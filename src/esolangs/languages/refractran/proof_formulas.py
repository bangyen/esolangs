"""Resource peaks of the default REFRACTRAN swap layouts."""

from functools import lru_cache
from itertools import product
from math import prod

from esolangs._bindings import TEMPLATE_CHAR
from esolangs.languages.refractran.interpreter import _parse


@lru_cache(maxsize=1)
def _peaks(program: str) -> tuple[int, int]:
    """Price the four-fraction swaps directly on their Boolean rails."""
    base, fractions, _ = _parse(program.replace(TEMPLATE_CHAR, "0"))
    if not fractions:
        return 1, 1  # The integer is unchanged; only the dump runs.
    inputs = tuple(
        int(term.split("^", 1)[0])
        for term in program.split(maxsplit=1)[0].split("*")
        if term.endswith("^" + TEMPLATE_CHAR)
    )
    gates = []
    for i in range(0, len(fractions), 4):
        control = fractions[i][1] // 11
        left, right = (fractions[i + j][1] // control for j in (1, 2))
        gates.append((left, right, control))
    used = []
    for prime in inputs:
        if any(control % prime == 0 for _, _, control in gates):
            used.append(prime)
        else:
            # An unused prime cannot change a route. Its largest exponent
            # maximizes every integer encountered in that route.
            base *= prime
    cursor_bits = len(fractions).bit_length()
    execution = workspace = 0
    for row in product((0, 1), repeat=len(used)):
        value = base * prod(p for p, bit in zip(used, row, strict=True) if bit)
        peak = value
        extra = 0
        for left, right, control in gates:
            if value % control:
                continue
            if value % left == 0:
                rest = value // left
                # Left-to-right visits the 221 and 11 scratch rails.
                peak = max(peak, rest // control * 221, rest * 11)
                value = rest * right
                extra += 4
            else:
                rest = value // right
                # Right-to-left returns through the preceding fraction.
                peak = max(peak, rest // control * 221)
                value = rest * left
                extra += 2
            peak = max(peak, value)
        execution = max(execution, len(fractions) + extra + 1)
        # A swap writes the integer and reverses direction. Every route
        # writes the cursor through the end and then sets the print flag.
        bits = cursor_bits + 1 + (2 + peak.bit_length() if extra else 0)
        workspace = max(workspace, bits)
    return execution, workspace


def execution_terms(_: int, program: str) -> dict[str, int]:
    """Return the most fraction inspections and the final dump."""
    return {"E": _peaks(program)[0]}


def workspace_terms(_: int, program: str) -> dict[str, int]:
    """Return the largest written-state peak on a feasible input."""
    return {"W": _peaks(program)[1]}
