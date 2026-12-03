"""Forbin's identifier, loop-cursor and live-local prices."""

from esolangs.languages.forbin.generator import (
    _FORBIN_ALPHABET,
    _FORBIN_RESERVED,
    mask_inputs,
)


def name_sum(count: int) -> int:
    """Total letters in the first count non-keyword identifiers."""
    total = 0
    width = 1
    band = len(_FORBIN_ALPHABET)
    while count:
        take = min(count, band - sum(len(word) == width for word in _FORBIN_RESERVED))
        total += width * take
        count -= take
        width += 1
        band *= len(_FORBIN_ALPHABET)
    return total


def name_span(start: int, count: int) -> int:
    """Letters in a consecutive allocation of names."""
    return name_sum(start + count) - name_sum(start)


def _loop_peak(height: int) -> int:
    """Bound the loop cursor and its split of height across two integers."""
    if height == 0:
        return 1
    width = height.bit_length()
    extra = int(2 * height >= 3 * (1 << (width - 1)))
    return 11 + max(width + 1, 2 * width - 2 + extra)


def execution_terms(n: int, _: str) -> dict[str, int]:
    """Longest literal chain or fully populated mask lookup."""
    literal = 2 * max(n - 3, 0) + 2
    k = mask_inputs(n)
    packed = 3 + 5 * (k - 1) + 2 * ((n - k) // 2)
    return {"E": max(literal, packed) if n >= 6 else literal}


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """Price live locals, the loop frame and the input counters."""
    constant = program.startswith(("main{a,", "main{r{a,a,a,a,a,a,a,a=(in 0)}"))
    if constant:
        return {"W": 21 + 2 * n.bit_length()}
    if n < 6:
        return {"W": 20 + 2 * n.bit_length() + 9 * n + _loop_peak(max(n - 3, 0))}
    k = mask_inputs(n)
    count = n + 3
    for depth in range(2, k + 1):
        children = 1 << (1 << (depth - 1))
        count += children * (children - 1)
    # All names through the last high input are live except the register function.
    locals_bits = 8 * (name_sum(count) - 1) + count - 1
    high = (n - k) // 2
    front = 2 * k
    cursor = max(
        (front - 1).bit_length() + 1,
        *(
            (front + i).bit_length() + max(1, (high - i - 1).bit_length())
            for i in range(high)
        ),
    )
    return {"W": 22 + 2 * n.bit_length() + locals_bits + cursor}
