"""The simplest SLOW ACV MAMMALIAN generator: a jump into a table of toggles.

Array 0's sum gathers up to 8 inputs: it doubles between reads, and before them
until the table lies past the code.  From the row on, each DIGEST turns the
accumulator between the sum and 0, and the ending sends 0 to an array whose head
is the character 1, anything else to one whose head is 0.
"""

from esolangs.generation.projection import WeightedLookup


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    double = ["DIGEST", "EXCRETE"]
    code, first, spare = [], -1, -1
    while len(code) > first:
        spare += 1
        code = ["SEED", *double * spare]
        for k in range(n - 1):
            # An array's head is its number and 1, so ten moves reach array 11.
            # Its sum, made 48, turns a character read into its bit.
            code += ["SPRINT"] * 10 + double * 2 * (k == 0)
            code += ["DIGEST", "ACCEPT", "DIGEST", "SPRINT", *double]
        # A last character read whole leaves a nonzero end, which the jump needs.
        code += ["ACCEPT", *["SEED"] * 22, "DIGEST", "LEAPFROG"]
        first = (1 << spare + n - 1) + 47
    # With 23 seeds SPRINT moves nowhere, so it fills the table.
    code += ["SEED"] * (first - len(code))
    for answer, following in zip(table, table[1:] + "0", strict=True):
        code.append("SPRINT" if answer == following else "DIGEST")
    code += ["SEED"] * 4 + ["SPRINT", "EXCRETE"] + ["SEED"] * 11 + ["SPRINT"]
    return " ".join([*code, *["SEED"] * 13, "DIGEST", "PRONOUNCE"])


ROUTES = {
    "constants": ("constant_output", None),
    "counted seeds": ("_counts_seeds", False),
    "ignored inputs": (
        "input_weights",
        lambda table, n: WeightedLookup(tuple(1 << i for i in range(n))[::-1], table),
    ),
    "symmetric counts": ("symmetric_lookup", None),
    "ring": ("ringed", None),
    "state walk": ("machine", None),
}
