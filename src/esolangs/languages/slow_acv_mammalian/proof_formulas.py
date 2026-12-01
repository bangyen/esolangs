"""Executed command, character and bit bounds for the default dialect.

A nonconstant program doubles the prefix through its last read level and
adds 8194 tokens for the common print tail. The old prologue allowance
includes the removed print setup, so it still bounds the new prefix.
Ignored reads have zero weights and no pool; the full layout bounds them
with the same first window, prologue, and per-level arm budgets.

"""

from functools import cache, lru_cache

from esolangs.languages.slow_acv_mammalian.interpreter import _OPCODE, _advance, _State

_ROUTE_BACK, _EXACT = 58, 257
_ROUTE_PRINT, _ROUTE_POOL = (29, 40), 44


def _cdiv(a: int, b: int) -> int:
    return -(-a // b)


def _layout(n: int) -> tuple[list[int], list[int | None], int]:
    """Weights, pools and leaf unit of the all-essential build."""
    free = min(n, 5)
    unit, stride = (7, 255) if n > 5 else (8, 256)
    weights = [stride << (n - free - 1 - i) for i in range(n - free)]
    weights += [unit << k for k in range(free)]
    pools: list[int | None] = [None] * (n - free + 1) + [2, 4, 6, 8][: free - 1]
    return weights, pools, unit


def _window(table: int) -> int:
    """Exact first-jump target (``_merge_address`` at rest 0)."""
    chunks = max(1, _cdiv(table + 6, 251))
    spent = 254 + 3 * chunks - 1 + (254 + chunks - 1) // 255
    chunks += table + spent + 7 > 254 * (chunks + 1)
    return 254 * (chunks + 1)


def _raise(w: int) -> int:
    """Tokens of a raise of array 16 by ``w`` from any state."""
    if w <= 0:
        return 0
    greedy = (623 * (w - 254)) // 60945 + 24 if w > 508 else 0
    return greedy + (2 if w > 254 else 1) * _EXACT


def _chain(w: int, pool: int | None) -> int:
    """``_chain_bound``: the generator's own sizing of the 0-branch chain."""
    body = 3 if pool is not None else 17 * _cdiv(max(0, w - 508), 238) + 514
    start = 47 + body + 256 + 257 - 63 - 254
    if start + 8 <= 254:
        return 0
    chunks = _cdiv(start + 9 - 254, 251)
    return 3 * (chunks + 1) + _cdiv(chunks + 2, 255)


_PROJECTION_MAXIMA = (
    98851,
    113270,
    124122,
    138650,
    166682,
    201563,
    260455,
    372582,
    583406,
)


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Return the projection maximum or the full-layout token envelope."""
    if 4 <= n <= 12:
        return {"W": 0, "P": 0, "Q": 0, "S": _PROJECTION_MAXIMA[n - 4]}
    weights, pools, unit = _layout(n)
    table = sum(weights) + unit
    window = _window(table)
    # base = window - table <= 254 (ceil((table + 6) / 251) + 2) - table
    base = (3 * table + 1270) // 251 + 764
    free = min(n, 5)
    delta = [8 << k for k in range(1, free)]
    prologue = 2 * (28 + _EXACT + 2) + sum(_ROUTE_PRINT)
    prologue += sum(28 + 2 * _EXACT + 2 * d + _ROUTE_POOL for d in delta)
    prologue += 28 + _raise(base) + _ROUTE_BACK
    levels = 0
    for i, (w, pool) in enumerate(zip(weights, pools, strict=True)):
        chain = _chain(w, pool)
        if pool is not None:
            core, kb = 28 + 3 + _ROUTE_BACK, 0
        else:
            core = 28 + _raise(w) + _ROUTE_BACK
            kb = 0 if chain <= 12 else _cdiv(chain + 240, 251) + 1
        cs = core + _EXACT
        m = 0 if cs <= 514 else max(1, _cdiv(cs - 513, 251)) + 1
        if i == 0:
            spill = (3 * prologue + 254 * (240 + chain)) // 251
            levels += spill + 1269 + 254 * (m + 1)
        else:
            levels += 760 + 254 * (kb + m + 1)
    return {"W": window, "P": prologue, "Q": levels, "S": 0}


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
