"""Subtract-and-branch lookups: a complement literal a row, or a digit a row pair."""

from collections.abc import Sequence


def bit_lookup(weights: Sequence[int], table: str, *, direct: bool) -> str:
    """Patch the load address by the binary weight of each retained input."""
    n = len(weights)
    active = sum(map(bool, weights))
    payload = " ".join(table.translate(str.maketrans("01", "10")))
    if direct:
        code = 6 + active
        load = code + 3 * n + 6 * active
        data = load + 9
        # TMP is cell 4; a one falls through to add its weight to the load.
        cells = [0, 0, code, 48, 0, 49, *(-w for w in weights if w)]
        slot = 6
        for weight in weights:
            cells.extend((-1, 4, 0))
            if weight:
                cells.extend((3, 4, len(cells) + 6, slot, load, 0))
                slot += 1
        cells.extend((data, 5, 0, 5, -1, 0, 0, 0, -1))
        return " ".join(map(str, cells)) + " " + payload

    # An ignored read takes its byte off a cell above every sum of reads.
    ignored = n - active
    data = 5 + 3 * active + bool(ignored)
    code = data + len(table)
    pointer = code + 3 * (n + active) + 1
    printed = pointer + 2
    prefix = [0, 0, 3, code, 49]
    reads: list[int] = []
    for weight in weights:
        if not weight:
            reads.extend((data - 1, -2, 0))
            continue
        slot = len(prefix)
        # 49 minus ASCII one branches past the subtraction. A zero read
        # subtracts its weight from the pointer, initially at the last row.
        prefix.extend((49, weight, code + len(reads) + 6))
        reads.extend((slot, -2, slot + 2, pointer, slot + 1, 0))
    if ignored:
        prefix.append(49 * ignored + 1)
    # The print's own -3 is its jump target and the stop's: it stops after.
    reads.extend((4, code - 1, 0, -3, 4, printed, 0, 0, printed))
    return " ".join((" ".join(map(str, prefix)), payload, " ".join(map(str, reads))))


def read_runs(weights: Sequence[int]) -> tuple[list[int], list[int]]:
    """Return the ignored reads before, between and after the runs, and the runs.

    A run is of essential inputs.
    """
    gaps, runs = [0], [0]
    for weight in weights:
        if weight:
            runs[-1] += 1
        elif runs[-1]:
            gaps.append(1)
            runs.append(0)
        else:
            gaps[-1] += 1
    if runs[-1]:
        gaps.append(0)
    else:
        runs.pop()
    return gaps, runs


class _Image:
    """Cells with named addresses, patched once every name is placed."""

    def __init__(self) -> None:
        self.cells: list[int] = []
        self.names: dict[str, int] = {}
        self.uses: list[tuple[int, str]] = []

    def emit(self, *values: int | str) -> None:
        for value in values:
            if isinstance(value, str):
                self.uses.append((len(self.cells), value))
            self.cells.append(0 if isinstance(value, str) else value)

    def mark(self, name: str) -> None:
        self.names[name] = len(self.cells)

    def store(self, table: str, size: int) -> None:
        """Store ``size`` rows a literal, in order, blanks around.

        Literal ``k`` serves the values up to ``size * k``, from ``k`` = 2.
        """
        last = len(table) + 48
        rows = "0" * size + table + "0" * size
        self.names["table"] = len(self.cells) - 1
        for end in range(2 * size, last + size, size):
            self.emit(int(rows[last - end + size : last - end + 2 * size], 2))

    def text(self) -> str:
        for at, name in self.uses:
            self.cells[at] = self.names[name]
        return " ".join(map(str, self.cells))
