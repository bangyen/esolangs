"""Executed command and snapshot-bit bounds.

Eight-row endpoint cells have at most two codes from n=7: at most
16 decoder lines, half as many table cells, code values at most 8, and a
constant closure contained in the four-row envelope. Their extra selector
replaces one address bit; each snapshot part stays below that envelope.

Hosting only removes chain lines, and its array bases move earlier. The
envelope includes the two superseded bootstrap lines. Affine streams use
n+5m+13+bias lines and at most 273+bl(n+5m+15)+bl(2n-1) bits, dominated by
the same bounds for n>=3; m<=n counts selected inputs.
"""

from collections import Counter
from collections.abc import Iterable
from itertools import product

from esolangs.languages.collatz_multiverse.interpreter import (
    _advance,
    _prepare_source,
)
from esolangs.languages.collatz_multiverse.quotients import loop_steps
from esolangs.languages.collatz_multiverse.shared import shared_bounds


def execution_terms(_: int, program: str) -> dict[str, int]:
    """E: the exact worst line count; a straight program runs every line once."""
    if "\nP[j]=" in program:
        return {"E": _quotient_steps(program)}
    if "\nA[i]=" in program:
        return {"E": _cells_steps(program)}
    if "\nlineNumber=" in program:
        return {"E": shared_bounds(program)[0]}
    return {"E": len(_prepare_source(program))}


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """W: the peak of registers, arrays, instruction and input cursor."""
    if "\nP[j]=" in program:
        return {"W": _quotient_workspace(program)}
    if "\nA[i]=" in program:
        return {"W": _cells_workspace(program)}
    if "\nlineNumber=" in program:
        return {"W": shared_bounds(program)[1]}
    if n >= 16:
        return {"W": _large_workspace(n, program)}
    return {"W": _straight_workspace(program)}


def _bits(value: int) -> int:
    return max(1, value.bit_length()) + (value < 0)


def _held(registers: Iterable[tuple[str, int]]) -> int:
    return sum(8 * len(name) + _bits(value) for name, value in registers)


def _straight_workspace(program: str) -> int:
    """Return the exact peak of a program whose every line runs once.

    Constants and arrays take one value.  The registers an input reaches are
    kept jointly while some line still reads them, then as their width alone,
    so the rows merge to one state an address.
    """
    lines = _prepare_source(program)
    last = {name: at for at, line in enumerate(lines) for name in line[:-1]}
    known = {"negativeOne": -1}
    arrays: dict[str, dict[int, int]] = {}
    fixed = 8 * len("negativeOne") + _bits(-1)
    cells = reads = 0
    # Live input-dependent registers and the dead ones' bits, to the peak.
    states: dict[tuple[frozenset[tuple[str, int]], int], int] = {
        (frozenset(), 0): fixed
    }
    varying: set[str] = set()
    for at, line in enumerate(lines):
        name, index = line[:2]
        inputs = line.count("input")
        if not inputs and varying.isdisjoint(line[:-1]):
            value, cell, _ = _advance(at + 1, known, arrays, line, ())
            if cell:
                cells += _bits(cell) + _bits(value)
                cells += 8 * len(name) * (name not in arrays)
                arrays.setdefault(name, {})[cell] = value
                continue
            fixed += _bits(value)
            fixed -= _bits(known[name]) if name in known else -8 * len(name)
            known[name] = value
            states = {
                (live, dead): max(high, fixed + dead + _held(live))
                for (live, dead), high in states.items()
            }
        else:
            assert index is None
            if name in known:
                fixed -= _bits(known[name]) + 8 * len(name)
            varying.add(name)
            later: dict[tuple[frozenset[tuple[str, int]], int], int] = {}
            for (live, dead), high in states.items():
                for read in product((0, 1), repeat=inputs):
                    registers = known | dict(live)
                    value, _, _ = _advance(at + 1, registers, arrays, line, read)
                    now = dict(live) | {name: value}
                    gone = {x for x in now if last[x] <= at}
                    kept = frozenset((x, v) for x, v in now.items() if x not in gone)
                    shed = dead + _held((x, now[x]) for x in gone)
                    key = kept, shed
                    top = max(high, fixed + dead + _held(now.items()))
                    later[key] = max(later.get(key, 0), top)
            states = later
            known.pop(name, None)
        reads += inputs
    return (
        max(states.values())
        + cells
        + _bits(len(lines) + 1)
        + _bits(max(0, 2 * reads - 1))
    )


def _large_workspace(n: int, program: str) -> int:
    """Price registers and at most one cell per array-writing line."""
    lines = _prepare_source(program)
    bits = max(n, len(lines).bit_length()) + 8
    registers = {"negativeOne"}
    writes: Counter[str] = Counter()
    for name, index, *_ in lines:
        if name != "lineNumber":
            registers.add(name)
        if index is not None:
            writes[name] += 1
    register_bits = sum(8 * len(name) + bits for name in registers)
    array_bits = sum(8 * len(name) + 2 * bits * count for name, count in writes.items())
    return register_bits + array_bits + 4 * bits


def _cells_steps(program: str) -> int:
    """Row 0 of a cell program: every line, and eight passes less three runs."""
    lines = program.splitlines()
    runs = lines.index("lineNumber=q x+g,NOT PRINT.") - 4
    return len(lines) + 8 * (runs + 1) - 3


def _cells_workspace(program: str) -> int:
    """Each part of a cell program's workspace at its own peak.

    The first and last rows reach every register's peak but ``t``'s, which is
    the widest cell's.
    """
    lines = _prepare_source(program)
    reads = sum(line.count("input") for line in lines)
    peaks = {"negativeOne": _bits(-1)}
    cells: dict[int, int] = {}
    for read in (0, 1):
        registers = {"negativeOne": -1}
        arrays: dict[str, dict[int, int]] = {}
        at = 1
        while at <= len(lines):
            line = lines[at - 1]
            given = (read,) * line.count("input")
            value, index, at = _advance(at, registers, arrays, line, given)
            if index:
                arrays.setdefault("A", {})[index] = value
                cells[index] = _bits(index) + _bits(value)
                peaks["t"] = max(peaks.get("t", 0), _bits(value))
            elif line[0] != "lineNumber":
                registers[line[0]] = value
                peaks[line[0]] = max(peaks.get(line[0], 0), _bits(value))
    return (
        sum(8 * len(name) + bits for name, bits in peaks.items())
        + 8
        + sum(cells.values())
        + _bits(len(lines) + 1)
        + _bits(2 * reads - 1)
    )


def _quotient_steps(program: str) -> int:
    """Row 0 of a quotient program: every line, and the loop over a whole cell."""
    lines = program.splitlines()
    # Two lines of the frame step i; each input within a cell adds to it once.
    return len(lines) + loop_steps(sum(line.startswith("i=") for line in lines) - 2)


def _quotient_workspace(program: str) -> int:
    """Registers at their own peaks, and the arrays at row 0's.

    Every cell is as wide, and of a step's two values one is 0 and the other as
    wide as ``t // 2``, so a row's arrays hold what row 0's do after as many
    steps, under longer indices; row 0 takes the most steps and fills every index.
    """
    lines = _prepare_source(program)
    reads = sum(line.count("input") for line in lines)
    peaks = {"negativeOne": _bits(-1)}
    widest = 0
    for read in (0, 1):
        registers = {"negativeOne": -1}
        arrays: dict[str, dict[int, int]] = {}
        held = 0
        at = 1
        while 1 <= at <= len(lines):
            line = lines[at - 1]
            name = line[0]
            given = (read,) * line.count("input")
            value, index, at = _advance(at, registers, arrays, line, given)
            if index:
                cells = arrays.setdefault(name, {})
                if index in cells:
                    held -= _bits(cells[index])
                else:
                    held += _bits(index)
                held += _bits(value)
                cells[index] = value
                if not read:
                    widest = max(widest, held)
            elif name != "lineNumber":
                registers[name] = value
                peaks[name] = max(peaks.get(name, 0), _bits(value))
    return (
        sum(8 * len(name) + bits for name, bits in peaks.items())
        + 8 * len("AEPQ")
        + widest
        + _bits(len(lines) + 1)
        + _bits(2 * reads - 1)
    )
