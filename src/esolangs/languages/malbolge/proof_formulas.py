"""Execution and memory bounds for the main line and answer stub."""

from functools import cache

from esolangs.languages.malbolge.descriptor import (
    _PACKED_COMMAND_BOUND as _PACKED_COMMAND_BOUND,
)
from esolangs.languages.malbolge.descriptor import _PACKED_PREFIX, MAX_INPUTS
from esolangs.languages.malbolge.generator.constant import _constant_program
from esolangs.languages.malbolge.generator.core import _ENTRY, _hub_layout, _stub_builds
from esolangs.languages.malbolge.generator.digits import (
    _COMPACT_HUBS,
    _D_FLOOR,
    _ELEVEN_HUBS,
    _SHORT_MAX,
    _digits_program,
    _full_layout,
    _hubs,
    _Layout,
    _longest_stub,
    _readouts,
)
from esolangs.languages.malbolge.generator.packed_layout import _MARKER_SEED_CELL
from esolangs.languages.malbolge.interpreter import _advance, _initial_memory, _op


@cache
def _full_stub() -> int:
    longest = 0
    layout = _full_layout()
    hubs = _hubs(layout)
    _, stubs = _hub_layout(
        hubs,
        set(),
        _D_FLOOR,
        _stub_builds(hubs, layout.stubs),
        packed=True,
        claimed=set(),
    )
    start = 0
    for address, op in sorted(stubs.items()):
        if address - 1 not in stubs:
            start = address
        if op == "v":
            longest = max(longest, address + 1 - start)
    return longest


@cache
def _low_hubs() -> set[int]:
    return {
        v
        for hubs in (_COMPACT_HUBS, _ELEVEN_HUBS)
        for vs in _hubs(_Layout(hubs, {})).values()
        for v in vs
    }


def _main(program: str) -> tuple[int, int, int]:
    """Count prefix steps and data writes through halt or stub dispatch."""
    memory = list(_initial_memory(program))
    state = 0, 0, 0, False
    total = writes = 0
    while total < len(program):
        _, c, d, _ = state
        op = _op(memory[c], c)
        total += 1
        if op == "v":
            return total, writes, 0
        # The packed prefix dispatches through low register 136 at PC 4242.
        # A hub below the entry dispatches from its next cell.
        if op == "i" and (
            d >= _ENTRY
            or d - 1 in _low_hubs()
            or (total == _PACKED_PREFIX and d == _MARKER_SEED_CELL)
        ):
            return total, writes, 1
        writes += int(op in ("p", "*"))
        state, changed, _ = _advance(state, memory, 48 if op == "/" else None)
        for address, value in changed:
            memory[address] = value
    raise AssertionError("generated main line did not halt or dispatch")


def execution_terms(n: int, program: str) -> dict[str, int]:
    """Measure the executed main prefix and bound the answer stub."""
    prefix, _, stub = _main(program)
    if n == MAX_INPUTS and prefix == _PACKED_PREFIX:
        return {"E": prefix, "J": _PACKED_COMMAND_BOUND - prefix}
    longest = _longest_stub(n) if n <= _SHORT_MAX else _full_stub()
    return {"E": prefix, "J": longest if stub else 0}


@cache
def _worst_commands(n: int) -> int:
    if n == 1:
        # Exhaust all four tables: table 10 attains it.  The longest stub
        # is the ``n`` stub, which no nonconstant one-input table reaches.
        return 7886
    if n == MAX_INPUTS:
        # The decoder graph bounds every path; seed 68002 row 84982 attains it.
        return _PACKED_COMMAND_BOUND
    # Only answer cells depend on the table. Every nonconstant executes the
    # same main instruction sequence up to dispatch, and every label can occur.
    # Constant sources halt within their first 88 instructions.
    source = _digits_program("10" * (1 << (n - 1)), n)
    return sum(execution_terms(n, source).values())


def worst_execution_terms(n: int, _: str) -> dict[str, int]:
    """Return the largest command count over every table and input row."""
    return {"M": _worst_commands(n)}


@cache
def _constant_workspace(n: int, bit: int) -> int:
    """Sum peak component widths along the constant program's fixed path."""
    memory = list(_initial_memory(_constant_program(n, bit)))
    bits = sum(word.bit_length() or 1 for word in memory)
    memory_peak = bits
    a_peak = c_peak = d_peak = 0
    state = 0, 0, 0, False
    while not state[3]:
        # Both input digits occupy six bits. The rotation after the reads
        # replaces the accumulator before its value can affect any write.
        state, changes, _ = _advance(state, memory, 48)
        a, c, d, _ = state
        a_peak = max(a_peak, a)
        c_peak = max(c_peak, c)
        d_peak = max(d_peak, d)
        for address, value in changes:
            bits += (value.bit_length() or 1) - (memory[address].bit_length() or 1)
            memory[address] = value
        memory_peak = max(memory_peak, bits)
    # Halt writes the one-bit stop flag; the cursor consumes all n digits.
    return memory_peak + sum(x.bit_length() for x in (a_peak, c_peak, d_peak, n)) + 1


def workspace_terms(n: int, _: str) -> dict[str, int]:
    """Return the larger constant footprint; the nonconstant envelope fits below it."""
    return {"K": max(_constant_workspace(n, bit) for bit in (0, 1))}


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Return the last readout table cell; compact builds end two past it."""
    return {"R": max(_readouts(n)) + 1 if 1 <= n <= MAX_INPUTS - 1 else 0}
