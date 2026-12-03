"""Resource proofs for generated straight-line Boolean expressions."""

from esolangs.languages.fargo._lookup import best_lookup
from esolangs.languages.fargo.interpreter import _prepare_source


def workspace_terms(_: int, program: str) -> dict[str, int]:
    """Compute peak continuation bits for the default emitted program."""
    defs, calls = _prepare_source(program)
    sizes: dict[str, int] = {}
    arities = {"%": 2, "@": 1, "^": 2, "&": 2, "|": 2, "$": 0}

    def price(tokens: tuple[str, ...], name: str, params: tuple[str, ...]) -> int:
        # Every bound parameter and the result occupy one bit on every row.
        fixed = (
            8 * (len(name) + sum(map(len, tokens)) + sum(map(len, params)))
            + len(params)
            + 1
        )
        peak = fixed + 1
        bits = 0
        pending: list[tuple[str, int, int, int]] = []
        for pos, token in enumerate(tokens, 1):
            base = fixed + pos.bit_length()
            if arities.get(token, 0):
                count = arities[token]
                cost = 8 * len(token) + count.bit_length()
                pending.append((token, count, 0, cost))
                bits += cost
            else:
                if token in sizes:
                    peak = max(peak, base + bits + sizes[token])
                while pending:
                    op, count, used, cost = pending.pop()
                    if used + 1 < count:
                        pending.append((op, count, used + 1, cost))
                        bits += 1
                        break
                    # A full call leaves the pending stack before its callee starts.
                    bits -= cost + used
                    if op in sizes:
                        peak = max(peak, base + bits + sizes[op])
            peak = max(peak, base + bits)
        assert not pending
        return peak

    for name, definition in defs.items():
        arities[name] = len(definition.params)
        sizes[name] = price(definition.code, name, definition.params)
    frames = max(price(call, "", ()) for call in calls)
    # Input is loaded before sampling. Only the false literal leaves output
    # untouched on every row, and it has one top-level call instead of two.
    return {"F": frames, "D": int(program == "$")}


def execution_terms(_: int, program: str) -> dict[str, int]:
    """Count eager expression tokens and frame exits without unfolding calls."""
    definitions, calls = _prepare_source(program)
    cost: dict[str, int] = {}

    def tokens_cost(tokens: tuple[str, ...]) -> int:
        return len(tokens) + sum(cost.get(token, 0) for token in tokens)

    # Definitions are emitted children first. The reference token already
    # pays for frame entry; each callee needs just one separate exit step.
    for name, definition in definitions.items():
        cost[name] = 1 + tokens_cost(definition.code)
    return {"E": sum(2 + tokens_cost(call) for call in calls)}


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Small exact expression maxima, followed by the shortest fixed lookup."""
    finite = (14, 24, 51, 91, 149, 254, 398)
    return {"F": finite[n - 1] if n <= len(finite) else best_lookup(n)[0]}
