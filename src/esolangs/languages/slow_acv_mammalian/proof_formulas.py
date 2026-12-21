"""Exact command, character and bit bounds for the default dialect."""

from functools import cache, lru_cache

from esolangs.languages.slow_acv_mammalian.generator import _horner, _toggles
from esolangs.languages.slow_acv_mammalian.interpreter import _OPCODE, _advance, _State

#: Exhaustive: the one-input maximum, below the Horner arm.
_ONE_INPUT_MAXIMUM = 8358


@cache
def _toggle_full(n: int) -> int:
    # DIGEST and SPRINT are both six letters, so the slot bits change nothing.
    return len(_toggles("0" * (1 << n), n, 255, list(range(n)), "after"))


@cache
def _horner_size(n: int) -> int:
    # Slot bits change nothing here either; every other arm is longer somewhere.
    program = _horner("0" * (1 << n), n, 255, "after")
    assert program is not None
    return len(program)


def source_size(n: int, _program: str) -> int:
    """The Horner arm at n=2..8, the all-essential toggle table from n=9."""
    if n == 1:
        return _ONE_INPUT_MAXIMUM
    return _horner_size(n) if n <= 8 else _toggle_full(n)


def _width(value: int) -> int:
    return max(1, value.bit_length()) + (value < 0)


@lru_cache(maxsize=1)
def _resources(program: str) -> tuple[int, int]:
    """Compute command and written-bit maxima over feasible ACCEPT choices."""
    tokens = [_OPCODE[token] for token in program.split()]
    constant = 7 not in tokens
    initial: _State = (((0,),) * 23, 0, 0, 0, False)
    pending = [(initial, 0, (0, 0, 0, 0))]
    commands = workspace = 0

    @cache
    def array_bits(array: tuple[int, ...]) -> int:
        return sum(map(_width, array))

    while pending:
        state, steps, (pointer, accumulator, arrays, cursor) = pending.pop()
        heads, ptr, acc, ip, stopped = state
        # Generated programs seed the arrays and move the instruction
        # pointer. The pointer and accumulator count only once written.
        peaks = (
            max(pointer, ptr.bit_length()),
            max(accumulator, _width(acc) if acc else 0),
            max(arrays, sum(map(array_bits, heads))),
            max(cursor, _width(ip)),
        )
        if stopped or ip >= len(tokens):
            commands = max(commands, steps)
            workspace = max(workspace, sum(peaks) + int(stopped))
        else:
            opcode = tokens[ip]
            if opcode == 8:
                # Constant readers append each ASCII digit to array zero,
                # but never use it. Both digits have the same width.
                inputs: tuple[int | None, ...] = (48,) if constant else (48, 49)
            else:
                inputs = (None,)
            pending.extend(
                (_advance(state, opcode, byte), steps + 1, peaks) for byte in inputs
            )
    return commands, workspace


def execution_terms(_: int, program: str) -> dict[str, int]:
    """Count the longest executed route, excluding skipped padding."""
    return {"E": _resources(program)[0]}


def workspace_terms(_: int, program: str) -> dict[str, int]:
    """Price the written machine components on one feasible route."""
    return {"M": _resources(program)[1]}
