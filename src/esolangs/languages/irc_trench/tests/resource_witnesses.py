"""Tables that ignore inputs, whose one-line programs outrun wound ones."""

from random import Random


def ignoring(n: int, used: tuple[int, ...]) -> str:
    """Return an ``n``-input table that depends on exactly ``used``."""
    rng = Random(n)
    core = "01" + "".join(rng.choice("01") for _ in range((1 << len(used)) - 2))
    return "".join(
        core[int("".join(f"{row:0{n}b}"[i] for i in used), 2)] for row in range(1 << n)
    )


def resource_tables(n: int) -> tuple[str, ...]:
    """Return the widest one-line programs each arity ships."""
    if n < 6:
        return ()
    sets = [tuple(range(5)), tuple(range(6))]
    if n == 7:
        sets.append((0, 2, 3, 4, 5, 6))
    return tuple(ignoring(n, used) for used in sets)
