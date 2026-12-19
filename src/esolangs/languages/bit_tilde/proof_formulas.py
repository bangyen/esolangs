"""Terms of a lookup whose first jumps run to marks."""

from esolangs.languages.bit_tilde.generator import jump_cost, run_inputs


def size_terms(n: int, _: str) -> dict[str, int]:
    """Return D, the characters that marks save over spelled strides."""
    steps = n - 2
    return {"D": jump_cost(0, steps) - jump_cost(run_inputs(steps), steps)}


def group_terms(n: int, _: str) -> dict[str, int]:
    """Return G, the groups of pairs each half heads with a mark, 0 for none."""
    runs = run_inputs(n - 2)
    return {"G": 1 << runs if runs else 0}


def step_terms(n: int, _: str) -> dict[str, int]:
    """Return M, the commands the all-zero row spends on the groups."""
    groups = group_terms(n, _)["G"]
    return {"M": 34 * groups - 6 if groups else 0}
