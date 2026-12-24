"""The simplest Suffolk generator: a test of every row whose answer is 1.

Only NOR is at hand: ``!`` turns a 0 cell to 1 when the accumulator is 0.  A
row's test adds up the inputs that differ from it.  One cell counts the rows
tested and another those that fail, so their difference is the answer.  The
second pass ends at its first read.
"""

DIGIT, FAILED, TEST, ONE, INPUTS = range(5)


def plain(table: str) -> str:
    n = len(table).bit_length() - 1

    def add(cell: int) -> str:
        return ">" * cell + "<"

    def take(cell: int) -> str:
        """Set the cell to one more, less the accumulator."""
        return ">" * cell + "!"

    def wrong(k: int, bit: str) -> int:
        """Return the cell that is 1 where input ``k`` is not ``bit``."""
        return INPUTS + 2 * k + (bit == "0")

    code = [take(DIGIT) * 48, take(ONE)]
    for k in range(n):
        code += [take(wrong(k, "1")) * 48, ",", take(wrong(k, "1"))]
        code += [add(wrong(k, "1")), take(wrong(k, "0"))]
    for row, answer in enumerate(table):
        if answer == "1":
            code += [add(wrong(k, bit)) for k, bit in enumerate(f"{row:0{n}b}")]
            code += [take(TEST), add(TEST), take(FAILED), take(DIGIT)]
            code += [add(TEST), add(ONE), take(TEST)]
    code += [add(FAILED), take(DIGIT), add(DIGIT), "."]
    return "".join(code)


ROUTES = {
    "quarter sweep": ("quarter_sweep", None),
    "shared gates": ("shared_dag", None),
    "class counts": ("counted_lookup", None),
    "signed weights": ("signed_lookups", []),
    "split": ("chained_lookups", ()),
    "state walk": ("walk", None),
}
