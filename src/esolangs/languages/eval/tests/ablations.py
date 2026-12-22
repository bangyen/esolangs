"""Independent Eval lookup with restoring reversals as the ablation."""

from typing import Literal

from esolangs.generation.helpers import permute_truth_table
from esolangs.generation.projection import essential_inputs, read_at


def ablate(truth: str, rule: Literal["default", "orientation_carry"]) -> str:
    """Return a Gray-carried or restoring lookup that drops one entry a character."""
    n = len(truth).bit_length() - 1
    if len(set(truth)) == 1:
        return "$" * (2 * n) + ("0" if truth[0] == "0" else "`") + "."
    table = permute_truth_table(truth, tuple(reversed(range(n))))
    used = essential_inputs(table, n)
    reduced = read_at(table, used, n)
    carry = rule == "default"

    def layout(bits: str) -> str:
        return "".join(bits[i ^ (i >> 1)] for i in range(len(bits))) if carry else bits

    out = [
        "$" * (2 * n),
        "".join("`" if b == "1" else "0" for b in layout(reduced)),
    ]
    remaining = len(reduced)
    for level in range(n):
        if level not in used:
            out.append("~;~")
        else:
            remaining //= 2
            out.extend(("~=~?*" if carry else "~^=~?*", ";" * remaining))
            if not carry:
                out.append("~=~?*")
    # A drain and the halving after it switch stacks twice.
    return "".join(out).replace("~~", "") + "."
