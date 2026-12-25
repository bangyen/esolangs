"""The simplest Container generator: latch the inputs, then add them up in one tick.

Input ``k`` sits in ``IN`` on ticks ``2k`` and ``2k + 1``; its window is 49 on the
first alone, so its latch takes a one.  The gate dips for one tick, in which the
counter becomes the row, and ``OUT`` adds up the table's steps to it.
"""

from string import ascii_letters

from esolangs.generation.projection import WeightedLookup


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    names = [name for name in ascii_letters if name != "T"]
    counter, gate = names[:2]
    latches, windows = names[2 : 2 + n], names[2 + n : 2 + 2 * n]
    lines = ["T:", "1 T>=", ":", "1 T>="]
    for k in range(1, n):
        lines += [f"-2 T>={2 * k - 1}", f"2 T>={2 * k}"]
    lines.append("IN=50:")
    for k in range(n):
        lines += [f"{windows[k]}=65:", f"-16 T>={2 * k}"]
        if k < n - 1:
            lines.append(f"32 T>={2 * k + 1}")
        lines += [f"{latches[k]}:", f"1 IN>={windows[k]}"]
    lines += [f"{gate}=2:", f"-1 T>={2 * n - 1}", f"{counter}:"]
    lines += [f"{1 << n - 1 - k} {latches[k]}>={gate}" for k in range(n)]
    lines.append(f"OUT={48 + int(table[0])}:")
    for row in range(1, len(table)):
        if change := int(table[row]) - int(table[row - 1]):
            lines.append(f"{change} {counter}>={row}")
    lines += ["PRINT:", f"1 T>={2 * n + 1}", "EXIT=1:", f"-1 T>={2 * n + 1}"]
    return "\n".join(lines)


def _every_input(table: str, n: int) -> WeightedLookup:
    return WeightedLookup(tuple(1 << n - 1 - i for i in range(n)), table)


ROUTES = {
    "constants": ("_constant", None),
    "ignored inputs": ("input_weights", _every_input),
    "packed lookup": ("_packed_program", None),
    "state walk": ("_walks", ()),
}
