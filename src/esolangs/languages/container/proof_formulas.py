"""Executed command and snapshot-bit bounds."""

from esolangs.languages.container.interpreter import (
    _advance,
    _parse,
    _ports,
    _State,
    _tick,
    _Vars,
)


def execution_terms(n: int, program: str) -> dict[str, int]:
    """The EXIT rule fires on the tick after its time threshold."""
    ticks = 2 * n if program.startswith("T=") else int(program.rsplit(">=", 1)[1]) + 1
    return {"E": ticks}


def _width(value: int) -> int:
    return max(1, value.bit_length()) + (value < 0)


def workspace_terms(_: int, program: str) -> dict[str, int]:
    """Price the live values and exit code on each feasible input path."""
    objects, initial = _parse(program.splitlines())
    start: _State = initial, None, 0, 0
    pending = [(start, 0)]
    reached: dict[tuple[_Vars, int], int] = {}
    maximum = 0
    while pending:
        state, peak = pending.pop()
        variables, exit_code, _ticks, reads = state
        peak = max(
            peak, sum(8 * len(name) + _width(value) for name, value in variables)
        )
        if exit_code is not None:
            maximum = max(maximum, peak + _width(exit_code))
            continue
        key = variables, reads
        if peak <= reached.get(key, -1):
            continue
        reached[key] = peak
        # A tick depends on the current values. Only a read pulse can
        # split its successor, and both fresh input bytes are feasible.
        updated = _tick(objects, variables)
        _output, reading = _ports(variables, updated)
        if reading:
            pending.extend(
                (_advance(state, updated, byte, read_success=True), peak)
                for byte in (48, 49)
            )
        else:
            pending.append((_advance(state, updated, None), peak))
    return {"W": maximum}
