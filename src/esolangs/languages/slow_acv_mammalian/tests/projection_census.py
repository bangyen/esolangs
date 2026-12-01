"""Exact projection census with shared read prefixes."""

from esolangs.languages.slow_acv_mammalian import generator as g
from esolangs.languages.slow_acv_mammalian.proof_formulas import _layout, _leaf_growth

type _StateKey = tuple[
    int, int, int, int, tuple[int, ...], tuple[tuple[int, tuple[int, ...]], ...]
]


def _key(state: g._Sums) -> _StateKey:
    return (
        state.acc,
        state.ptr,
        state.n0,
        state.nw,
        tuple(state.heads),
        tuple((index, tuple(values)) for index, values in sorted(state.cells.items())),
    )


def _size(tokens: list[str]) -> int:
    return len(" ".join(tokens)) + bool(tokens)


def _ending(state: g._Sums, position: int) -> int:
    target = 2 * position + 8192
    tokens: list[str] = []
    for digit, array in enumerate(g._PRINT):
        tokens += g._print_bank(state, array, g._ASCII_ZERO + digit, target)
    tokens += g._route(state, g._W)
    tokens += ["SEED"] * g._dispatch_head(state) + ["DIGEST", "LEAPFROG"]
    fill = target - 1 - position - len(tokens)
    return _size(tokens) + 5 * fill + len("SPRINT CONSUME PRONOUNCE")


def _projection_size(n: int, m: int) -> int:
    state = g._Sums(io_modulus=255)
    weights, pools, unit = _layout(m)
    leaf_tokens = sum(weights) + unit
    window = g._merge_address(state.h0, state.n0, leaf_tokens, 255)
    jump = g._jump(state, window)
    pooled = [
        (weight, pool)
        for weight, pool in zip(weights, pools, strict=True)
        if pool is not None
    ]
    prologue = g._prologue(state, pooled, window - leaf_tokens)
    initial = _size(jump) + 5 * (window - len(jump)) + _size(prologue)
    initial += _leaf_growth(m, unit)
    frontier = {(0, window + len(prologue), _key(state)): (initial, state)}
    for index in range(n):
        following: dict[tuple[int, int, _StateKey], tuple[int, g._Sums]] = {}
        for (used, position, _), (size, state) in frontier.items():
            choices = []
            if index - used < n - m:
                choices.append((used, 0, None))
            if used < m:
                choices.append((used + 1, weights[used], pools[used]))
            for following_used, weight, pool in choices:
                tokens, child, end = g._level(state.clone(), weight, pool, position)
                key = (following_used, end, _key(child))
                length = size + _size(tokens)
                previous = following.get(key)
                if previous is None or length > previous[0]:
                    following[key] = (length, child)
        frontier = following
    return max(
        size + _ending(state, position)
        for (_, position, _), (size, state) in frontier.items()
    )


def projection_maximum(n: int) -> int:
    """Price every essential set by keeping the longest equal-state prefix."""
    return max(_projection_size(n, m) for m in range(1, n + 1))
