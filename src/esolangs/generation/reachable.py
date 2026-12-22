"""A program's worst run over every row, walking its distinct states between reads.

Rows that bring a machine to the same state at a read run alike from there
on.  A program over a table's distinct subtables reaches only a few states
a read, so walking them prices every row in time linear in the states
rather than the rows.
"""

from collections.abc import Hashable, Iterable
from fractions import Fraction
from functools import lru_cache
from itertools import product
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from esolangs.runtime._source import ProgramSource


class _Machine(Protocol):
    @property
    def halted(self) -> bool: ...

    def step(self) -> None: ...

    def snapshot(self) -> Hashable: ...


@lru_cache(maxsize=256)
def all_row_bounds(name: str, program: "ProgramSource", n: int) -> tuple[int, int]:
    """:func:`row_bounds` over all ``2**n`` rows, kept for a claim's other cell."""
    return row_bounds(name, program, product((0, 1), repeat=n))


def row_bounds(
    name: str, program: "ProgramSource", rows: Iterable[tuple[int, ...]]
) -> tuple[int, int]:
    """Most steps and written bits of ``program`` over ``rows``, run one by one.

    Runs the registered machine as the proofs measure it: each changed
    component's peak bits, summed, with the post-halt dump.
    """
    import esolangs
    from esolangs.runtime._vm_adapter import _capture_workspace
    from esolangs.vm import complete_vm, make_vm

    worst = widest = 0
    for bits in rows:
        # A filled template holds its inputs and reads none.
        stdin = esolangs.encode_inputs(name, bits) if bits else ""
        machine = make_vm(name, program, stdin=stdin)
        start = _capture_workspace(machine).parts
        peaks: list[int | None] = [None] * len(start)
        steps = 0
        while True:
            done = machine.halted
            if done:
                complete_vm(machine, max_steps=0)
            else:
                machine.step()
                steps += 1
            for at, part in enumerate(_capture_workspace(machine).parts):
                peak = peaks[at]
                if peak is None and part == start[at]:
                    continue
                if peak is None:
                    peak = _bits(start[at])
                peaks[at] = max(peak, _bits(part))
            if done:
                break
        worst = max(worst, steps)
        widest = max(widest, sum(p for p in peaks if p is not None))
    return worst, widest


def _bits(value: object) -> int:
    """Written bits of a snapshot value: integer widths, 8 a character."""
    from esolangs.runtime._state import WorkspaceVariant

    if value is None:
        return 0
    if isinstance(value, int):
        return (value.bit_length() or 1) + (value < 0)
    if isinstance(value, str):
        return 8 * len(value)
    if isinstance(value, Fraction):
        return _bits(value.numerator) + _bits(value.denominator)
    if isinstance(value, WorkspaceVariant):
        return sum(map(_bits, value.values))
    assert isinstance(value, (tuple, frozenset))
    return sum(map(_bits, value))
