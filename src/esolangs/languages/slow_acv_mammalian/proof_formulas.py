"""Exact command, character and bit bounds for the default dialect."""

from functools import cache, lru_cache

from esolangs.languages.slow_acv_mammalian._sums import _leaf
from esolangs.languages.slow_acv_mammalian.generator import _emit, _weights
from esolangs.languages.slow_acv_mammalian.interpreter import _OPCODE, _advance, _State


def _layout(n: int) -> tuple[list[int], list[int | None], int]:
    """Weights, pools and leaf unit of the all-essential build."""
    free = min(n, 5)
    unit, stride = (7, 255) if n > 5 else (8, 256)
    weights = _weights(n, stride=stride, unit=unit)
    pools: list[int | None] = [None] * (n - free + 1) + [2, 4, 6, 8][: free - 1]
    return weights, pools, unit


def _leaf_growth(m: int, unit: int) -> int:
    """Add the leaf bodies and one guard per contiguous run of slots."""
    premium = sum(len(token) - 4 for token in _leaf(0, unit=unit))
    return (premium << m) + (2 << max(0, m - 5))


_SIZE_MAXIMA = (
    62806,
    73794,
    84904,
    98851,
    113270,
    124122,
    138650,
    166682,
    201563,
    260455,
    372582,
    583406,
    983858,
    1781661,
    3361259,
    6522496,
)


@cache
def _full_size(n: int) -> int:
    weights, pools, unit = _layout(n)
    tokens, _ = _emit(weights, pools, io_modulus=255, unit=unit)
    return len(" ".join(tokens)) + _leaf_growth(n, unit)


def source_size(n: int, _program: str) -> int:
    """Measure the proven maximizing layout without filling any leaf slots."""
    return _SIZE_MAXIMA[n - 1] if n <= 16 else _full_size(n)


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
