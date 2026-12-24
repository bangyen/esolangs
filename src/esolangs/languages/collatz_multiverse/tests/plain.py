"""The simplest Collatz Multiverse generator: a line an entry, stored at its number.

``v`` starts at -1 and doubles plus ``2 * input + 1`` stay odd, so no step
halves: it ends at ``2 * row - 1``.  Adding twice the line before the table and
three makes it even, and halving gives the entry's line.
"""


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    read = ["p=z x+input", "p=two x+one", "v=two x+p"]
    lines = ["one=z x+lineNumber", "two=z x+lineNumber", "three=z x+lineNumber"]
    lines += ["v=z x+negativeOne", "c=z x+lineNumber"]
    lines += ["c=two x+one", "c=two x+one", "c=two x+two"]
    lines += read * n
    # An odd ``t`` would make ``v`` even one step early.
    lines += ["v=one x+z"] * (n % 2 == 0) + ["t=z x+lineNumber"]
    lines += [f"A[lineNumber]=z x+{('z', 'one')[int(answer)]}" for answer in table]
    lines += ["v=one x+t", "v=one x+t", "v=one x+three", "v=z x+z"]
    return ",NOT PRINT.\n".join([*lines, "A[v]=one x+c,DO PRINT."])


ROUTES = {
    "packed lookup": ("_cm_build", None),
    "affine": ("_cm_affine_program", None),
    "signed weights": ("signed_sums", ()),
    "horner cells": ("horner.horner_cells", None),
    "quotient cells": ("quotients.quotient_cells", None),
    "shared subtrees": ("shared.shared_collatz_multiverse", None),
    "split": ("split_chains", ()),
    "state walk": ("machine", None),
}
