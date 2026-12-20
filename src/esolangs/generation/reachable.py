"""A program's worst run over every row, walking its distinct states between reads.

Rows that bring a machine to the same state at a read run alike from there
on.  A program over a table's distinct subtables reaches only a few states
a read, so walking them prices every row in time linear in the states
rather than the rows.
"""

from collections.abc import Callable, Hashable, Iterable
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


def worst_run[M: _Machine](
    make: Callable[[list[int]], M],
    reads: Callable[[M], int],
    measure: Callable[[M], int],
    n: int,
    limit: int = 1 << 20,
) -> tuple[int, int]:
    """Return the most steps and the largest ``measure`` over all ``2**n`` rows.

    ``make(bits)`` builds a machine fed ``bits`` and ``reads`` counts the
    inputs it has taken.  A state is the machine's ``snapshot()`` on the
    step that takes a read; equal states merge, keeping their longest route,
    which is exact because the steps after a state depend on it alone.
    ``measure`` is sampled as ``measure_run`` samples: at the start and
    after every step.  Each state's window is rerun from the start along one
    route to it; a run past ``limit`` steps raises.
    """
    # Each state: a route to it, and the most steps any route takes.
    frontier: dict[Hashable, tuple[list[int], int]] = {(): ([], 0)}
    longest = peak = 0
    for depth in range(n + 1):
        after: dict[Hashable, tuple[list[int], int]] = {}
        for route, cost in frontier.values():
            for bit in (0, 1) if depth < n else (None,):
                bits = route if bit is None else [*route, bit]
                machine = make(bits + [0] * (n - len(bits)))
                count, start = 0, 0 if depth == 0 else None
                while True:
                    taken = reads(machine)
                    if start is None and taken == depth:
                        start = count
                    if start is not None:
                        peak = max(peak, measure(machine))
                    if taken > depth or machine.halted:
                        break
                    if count > limit:
                        raise RuntimeError("a run passed the step limit")
                    machine.step()
                    count += 1
                assert start is not None, "the route lost a read"
                if bit is None:
                    assert machine.halted, "a row read past its inputs"
                    longest = max(longest, cost + count - start)
                    continue
                assert taken == depth + 1, "a row halted before its last read"
                key, total = machine.snapshot(), cost + count - start
                if key not in after or total > after[key][1]:
                    after[key] = (bits, total)
        frontier = after
    return longest, peak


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
