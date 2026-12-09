"""CreativeScript v2 Boolean program generator: shift the table by the row.

Straight-line code, no jump.  ``set! N`` holds the table, read at its
essential inputs, as one integer with bit ``r`` the answer for row ``r``.
Each essential input ``x`` (least significant first) multiplies a divisor
``p`` by ``1 + x(Q - 1)`` with ``Q = 2**2**m`` kept by squaring, so ``p`` ends
as ``2**row``; ``N // p mod 2`` is the answer.  An ignored input is read
into a scratch variable.  A constant run of 64 or more rows is computed,
``2**L`` by squaring, when that is shorter than its digits.

Complementing a common prefix can move the contrasting rows to the low end
of the packed integer. The shorter program wins.

Size:
    Theta(T) text for the literal plus 5 lines an essential input;
    n=4 parity: 320 chars, n=10 parity: 1,025 chars; n=16 zero half:
    11,181 chars against 20,860 random.  Commands: 6n+5, plus O(log T) a
    folded run.
    Constants use 6n+6 chars, n+1 commands and 1+bl(n+1)+bl(2n-1) written bits.
"""

from esolangs.generation.helpers import _validate_truth_table, constant_spans
from esolangs.generation.projection import (
    background_prefixes,
    essential_inputs,
    read_at,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program
from esolangs.runtime.memory import format_integer

#: Shortest constant run computed rather than written: ``2**64`` by
#: squaring costs about 70 characters against 20 digits a 64 rows.
_LEAST_RUN = 64


def _power(length: int) -> list[str]:
    """Lines leaving ``2**length`` in ``t``, squaring a two once a binary digit."""
    lines = ["set! t 2"]
    for digit in f"{length:b}"[1:]:
        lines.append("mul! t t t")
        if digit == "1":
            lines.append("mul! t two t")
    return lines


def _folded_literal(bits: str) -> list[str] | None:
    """Lines setting ``N`` to the table integer, constant runs computed.

    Rows run from the top by Horner's rule: a dense stretch shifts by its
    length and adds its literal (through ``p``), a zero run shifts by
    ``2**L``, and a one run maps ``x`` to ``(x + 1) 2**L - 1``; a one run at
    the top is ``-1``, whose floored bits are ones all the way up.  ``t`` and ``p``
    are overwritten before the inputs use them.  None when no run is 64
    rows long.
    """
    runs = constant_spans(bits, _LEAST_RUN)
    if not runs:
        return None
    lines = ["set! one 1", "set! two 2"]
    started = False
    done = len(bits)
    for start, stop, bit in [*reversed(runs), (0, 0, "0")]:
        # A block outside every run is not constant, so no stretch is zero.
        if stretch := bits[stop:done]:
            literal = format_integer(int(stretch[::-1], 2))
            if started:
                lines += [*_power(len(stretch)), "mul! N t N"]
                lines += [f"set! p {literal}", "add! N p N"]
            else:
                lines.append(f"set! N {literal}")
                started = True
        if stop > start and not started and bit == "1":
            # -1 only at the top; under a zero top N is 2**L - 1.
            if stop == len(bits):
                lines.append("set! N -1")
            else:
                lines += [*_power(stop - start), "sub! t one N"]
            started = True
        elif stop > start and started:
            power = [*_power(stop - start), "mul! N t N"]
            lines += ["add! N one N", *power, "sub! N one N"] if bit == "1" else power
        done = start
    return lines


def creativescript_v2(truth_table: str) -> str:
    """Build a program printing ``truth_table[row]`` for the n input integers."""
    n = _validate_truth_table(truth_table)
    essential = essential_inputs(truth_table, n)
    table = read_at(truth_table, essential, n)
    if not essential:
        return "\n".join([*(["in! z"] * n), f"say! {table}"])
    best = _lookup(n, essential, table, 0)
    prefix = background_prefixes(table) if len(table) >= 256 else ()
    for mask, _ in prefix:
        shifted = "".join(table[row ^ mask] for row in range(len(table)))
        best = min(best, _lookup(n, essential, shifted, mask), key=len)
    return best


def _lookup(n: int, essential: list[int], table: str, mask: int) -> str:
    name = {k: f"x{k}" for k in essential}
    reads = [f"in! {name.get(k, 'z')}" for k in range(n)]
    head = [f"set! N {format_integer(int(table[::-1], 2))}", "set! one 1", "set! two 2"]
    folded = _folded_literal(table)
    if folded is not None and len("\n".join(folded)) < len("\n".join(head)):
        head = folded
    lines = [*head, "set! q 2", *reads]
    for count, k in enumerate(reversed(essential)):
        # t = 1 + x(Q - 1): 1 for a zero bit, Q for a one.
        lines += ["sub! q one t", f"mul! t {name[k]} t"]
        # q - x*(q - 1) uses the same operations for a complemented bit.
        factor = "sub! q t" if mask & (1 << count) else "add! t one"
        lines += [f"{factor} p"] if not count else [f"{factor} t", "mul! p t p"]
        if count < len(essential) - 1:
            lines.append("mul! q q q")
    return "\n".join([*lines, "div! N p N", "mod! N two N", "out! N"])


def creativescript_v2_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return creativescript_v2(request.table)
