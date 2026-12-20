"""Line resource witnesses for the default layout."""

from random import Random


def resource_tables(n: int) -> tuple[str, ...]:
    """Exhaustive argmaxes through n=4, then the lookup's dearest rows."""
    if n <= 4:
        # Step and workspace argmaxes over every table.
        steps = ("11", "1100", "10111111", "1011111111111111")[n - 1]
        bits = ("11", "1100", "11111110", "1111111111111110")[n - 1]
        return (steps, bits)
    rows = 1 << n
    # The dearest entry to scan past everywhere but the first: a 1 in a cell of
    # its own, two 0s in a cell of two.
    dear = "0" + "1" * (rows - 1) if n <= 7 else "10" + "0" * (rows - 2)
    return (dear, f"{Random(1).getrandbits(rows):0{rows}b}")
