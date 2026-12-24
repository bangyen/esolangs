"""The simplest Blindfolded Arithmetic generator: a number shifted by the row.

``b`` holds an answer a bit.  Each input bit, last first, divides it by ``e``,
``2**2**k``, or by 1, and ``i`` ends as the lowest bit left.
"""


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    code = ["a=i/i", "c=a+a", "e=c*a", "i=i-a"]
    for entry in reversed(table):
        code += ["b=b+b"] + ["b=b+a"] * int(entry)
    for _ in range(n):
        code += ["d=i/c", "i=i-d", "i=i-d"]
        # The bit times e - 1, and 1 more.
        code += ["e=e-a", "i=i*e", "i=i+a", "b=b/i", "e=e+a", "e=e*e", "i=d*a"]
    code += ["d=b/c", "b=b-d", "i=b-d", "e=a-a", "e=e/e"]
    return ";".join(code)


ROUTES = {
    "background prefix": ("background_prefixes", ()),
    "digit runs": ("interchangeable_runs", [1]),
    "class counts": ("counted_lookup", None),
    "signed weights": ("signed_lookups", []),
    "split": ("split_chains", ()),
    "state walk": ("walked", None),
}
