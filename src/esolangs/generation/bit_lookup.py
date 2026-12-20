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

    data = 5 + 3 * active
    code = data + len(table)
    pointer = code + 3 * (n + active) + 1
    prefix = [0, 0, 3, code, 49]
    reads: list[int] = []
    for weight in weights:
        if not weight:
            reads.extend((-2, 0, 0))
            continue
        slot = len(prefix)
        # 49 minus ASCII one branches past the subtraction. A zero read
        # subtracts its weight from the pointer, initially at the last row.
        prefix.extend((49, weight, code + len(reads) + 6))
        reads.extend((slot, -2, slot + 2, pointer, slot + 1, 0))
    reads.extend((4, code - 1, 0, -3, 4, 0))
    return " ".join((" ".join(map(str, prefix)), payload, " ".join(map(str, reads))))


#: A cell's value for its row pair ``(b0, b1)``, where the last essential
#: input is 0 and 1.  Each pair route tests the value against thresholds: the
#: route branching first gets an interval bit, the one it falls into a
#: threshold bit, so the two need no jump between them.
_DIRECT_PAIRS = {(0, 0): 1, (0, 1): 0, (1, 0): 2, (1, 1): 3}
_INDIRECT_PAIRS = {(0, 0): 1, (0, 1): 2, (1, 0): 0, (1, 1): 3}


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

    def text(self) -> str:
        for at, name in self.uses:
            self.cells[at] = self.names[name]
        return " ".join(map(str, self.cells))


def pair_lookup(weights: Sequence[int], table: str, *, direct: bool) -> str:
    """Return a lookup storing two rows a one-digit cell, ``0`` to ``3``.

    The last essential input is not added to the load address; it picks a
    route that decodes its row from the loaded value.  Needs two essential
    inputs: the other weights are halved, so one of them must remain.
    """
    essential = [i for i, weight in enumerate(weights) if weight]
    last = essential[-1]
    pairs = _DIRECT_PAIRS if direct else _INDIRECT_PAIRS
    values = [pairs[int(table[j]), int(table[j + 1])] for j in range(0, len(table), 2)]
    image = _Image()
    if direct:
        # Cells 0 and 1 are zero once the jump to the code runs: the loaded
        # value's negation and the interval route's register.  Cell 3 is 48,
        # read against each input and later the printed byte.
        image.emit(0, 0, "code", 48, 0, 0, 2, -1, -1)
        slots = {}
        for i in essential[:-1]:
            slots[i] = len(image.cells)
            image.emit(-(weights[i] >> 1))
        image.mark("code")
        for i, weight in enumerate(weights):
            image.emit(-1, 5 if i == last else 4, 0)
            if weight and i != last:
                image.emit(3, 4, len(image.cells) + 6, slots[i], "load", 0)
        image.mark("load")
        image.emit("data", 0, len(image.cells) + 3, 3, 5, "single")
        image.emit(0, 1, "one", 6, 1, "print")
        image.mark("single")
        image.emit(0, 7, "print")
        image.mark("one")
        image.emit(8, 3, len(image.cells) + 3)
        image.mark("print")
        image.emit(3, -1, 0, 0, 0, -1)
        image.mark("data")
        image.emit(*values)
        return image.text()
    # Indirect: a jump names the cell holding its target.  The input cell
    # starts at 51, so its read never jumps, and 2 below it is 0 for a 1.
    image.emit(0, 0, 3, "code", 48, 51, 2, -1, 9, 9, 8, "single", "one", "print")
    slots = {}
    for i in essential[:-1]:
        slots[i] = len(image.cells)
        image.emit(49, weights[i] >> 1, f"skip{i}")
    image.emit(*values)
    end = len(image.cells) - 1
    image.mark("code")
    for i, weight in enumerate(weights):
        if i == last:
            image.emit(5, -2, 0)
        elif not weight:
            image.emit(-2, 0, 0)
        else:
            slot = slots[i]
            image.emit(slot, -2, slot + 2, "pointer", slot + 1, 0)
            image.mark(f"skip{i}")
    image.mark("load")
    image.names["pointer"] = image.names["load"] + 1
    image.emit(8, end, 0, 5, 6, 11, 9, 8, 12, 9, 6, 13)
    image.mark("single")
    image.emit(10, 8, 13)
    image.mark("one")
    image.emit(4, 7, 0)
    image.mark("print")
    image.emit(-3, 4, 0)
    return image.text()
