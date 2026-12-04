"""Price the full suffix dictionary and its shortest mandatory mask arguments."""

from esolangs.languages.forbin.generator import mask_inputs
from esolangs.languages.forbin.proof_formulas import name_span


def packed_price(n: int, k: int) -> int:
    """Maximum over full-support tables with all unequal suffix masks present."""
    # Scratch, register, k tail inputs and the complemented last input.
    allocated = k + 3
    setup = len("c=!y;\n")
    child_letters = 4  # 0, 1, the last input and its complement
    for depth in range(2, k + 1):
        children = 1 << (1 << (depth - 1))
        active = children * (children - 1)
        targets = name_span(allocated, active)
        # Each child is a source children-1 times in each column assignment.
        setup += (
            2 * targets
            + 2 * (children - 1) * child_letters
            + 4 * active
            + len("for _:1..x{")
            + 2
        )
        allocated += active
        child_letters += targets
    widest = name_span(allocated - 1, 1)
    short_arguments = active * widest - targets

    remaining = n - k
    high = remaining // 2
    low = remaining - high
    block = 1 << low
    cells = allocated + remaining
    reads = 7 * n + 8 * n - 1 + len("=(in 0);") + name_span(allocated, remaining) + k
    register = len("b {}") + name_span(cells, block) + block - 1
    register += len("out 0,0,1,1,0,0,0,;") + name_span(cells, 1)
    for i in range(low):
        live = block >> i
        register += (
            len("for _:1..{}")
            + name_span(allocated + high + i, 1)
            + name_span(cells, live)
            + live
            - 1
        )
    branches = sum(
        (1 << i) * (len("for _:1..{") + name_span(allocated + i, 1) + 3)
        for i in range(high)
    )
    leaves = (
        (1 << high) * len("return(b )")
        + (1 << remaining) * (widest + 1)
        - short_arguments
    )
    return len("main{\n") + reads + 1 + setup + register + 1 + branches + leaves + 1


def scaling_terms(n: int, _: str) -> dict[str, int]:
    return {"P": packed_price(n, mask_inputs(n)) if n >= 6 else 0}
