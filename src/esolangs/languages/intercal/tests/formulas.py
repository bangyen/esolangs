"""The exact maximum length of INTERCAL's packed-word candidate."""


def packed_size(n: int, limit: int = 65535) -> int:
    """Count maximum-width literals, muxes, bindings and polite prefixes."""
    low = min(n, 4)
    high = min(n - low, limit)
    extra = n - low - high
    word = 1 + len(str((1 << (1 << low)) - 1))
    bodies = 8 + sum(15 + len(str((1 << (1 << j)) - 1)) for j in range(low))
    for j in range(1, high + 1):
        digits = len(str(j))
        bodies += 36 + digits
        word = 2 * word + 7 + digits
    if extra:
        blocks = 1 << extra
        # Each pair has two retrieves, a copy and a mux. Only the last
        # pair prints its result without first stashing it.
        bodies += 46 * extra + (word + 19) * blocks
        bodies += 48 * (blocks - 1) + 8 * (blocks - 2) + 18
        statements = high + 4 * extra + 7 * blocks - 3
    else:
        bodies += word + 21
        statements = high + 3
    return bodies + 4 * statements - 1 + 4 * ((statements + 4) // 5)


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Return the maximum character count at this arity."""
    return {"F": packed_size(n)}
