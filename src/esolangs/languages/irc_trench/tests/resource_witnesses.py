"""Tables that ignore inputs, whose one-line programs outrun wound ones."""

from random import Random


def ignoring(n: int, used: tuple[int, ...]) -> str:
    """Return an ``n``-input table that depends on exactly ``used``."""
    rng = Random(n)
    core = "01" + "".join(rng.choice("01") for _ in range((1 << len(used)) - 2))
    return "".join(
        core[int("".join(f"{row:0{n}b}"[i] for i in used), 2)] for row in range(1 << n)
    )
