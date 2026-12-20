"""Line resource witnesses for the default layout."""

from random import Random


def resource_tables(n: int) -> tuple[str, ...]:
    """Exhaustive argmaxes through n=4, then the lookup's dearest rows."""
    if n <= 4:
        # Step and workspace argmaxes over every table.
        steps = ("10", "1100", "11000000", "0000000000000100")[n - 1]
        bits = ("11", "0011", "00000011", "0000000011000011")[n - 1]
        return (steps, bits)
    rows = 1 << n
    # Every entry but the first is 3, the dearest to scan past: the first row
    # scans them all, and the first entry's own test takes the longest arm.
    return (
        "10" + "0" * (rows - 2),
        f"{Random(1).getrandbits(rows):0{rows}b}",
    )
