"""The simplest Circuit Diagram generator: a tree of gates on horizontal tracks.

A choice between two subtables is ``(~x AND zero) OR (x AND one)``, less the
gates a constant half makes needless, or one ``x`` between a half and its
opposite.  Input ``i`` is on row ``2i``; a gate takes the first row at or below
its upper input with both sides free, three columns on.
"""

from collections import Counter

from esolangs.generation.decision import DecisionNode


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    if len(set(table)) == 1:
        return "-\n" * n + "()"[int(table[0])] + "-:"
    gates: list[tuple[str, list[int]]] = []

    def add(kind: str, *inputs: int) -> int:
        gates.append((kind, list(inputs)))
        return n + len(gates) - 1

    def mixed(part: str) -> bool:
        return len(set(part)) == 2

    def parity(low: str, high: str) -> tuple[str, str] | None:
        """Name the gate between a half and its opposite, and the half it reads."""
        if not mixed(low) or low.translate(str.maketrans("01", "10")) != high:
            return None
        half = len(low) // 2
        return ("X", high) if high == "0" * half + "1" * half else ("x", low)

    # ``0/x`` is ``x AND`` and ``x/1`` is ``x OR``: neither reads ``~x``.
    negations: set[int] = set()

    def scan(part: str, level: int) -> None:
        low, high = part[: len(part) // 2], part[len(part) // 2 :]
        if whole := parity(low, high):
            scan(whole[1], level + 1)
        elif mixed(part):
            if "1" in low and "0" in high:
                negations.add(level)
            scan(low, level + 1)
            scan(high, level + 1)

    scan(table, 0)
    negated = {level: add("~", level) for level in sorted(negations)}

    def choice(part: str, level: int) -> int:
        low, high = part[: len(part) // 2], part[len(part) // 2 :]
        if whole := parity(low, high):
            return add(whole[0], level, choice(whole[1], level + 1))
        zero = choice(low, level + 1) if mixed(low) else None
        one = choice(high, level + 1) if mixed(high) else None
        if zero is not None and one is not None:
            off = add("a", negated[level], zero)
            return add("o", off, add("a", level, one))
        if one is not None:
            return add("o", negated[level], one) if "1" in low else add("a", level, one)
        if zero is not None:
            arm = "o" if "1" in high else "a"
            return add(arm, level if arm == "o" else negated[level], zero)
        return negated[level] if "1" in low else level

    return _draw(gates, choice(table, 0), n)


def _draw(gates: list[tuple[str, list[int]]], root: int, n: int) -> str:
    left = Counter([root, *(i for _, inputs in gates for i in inputs)])
    cells = {(2 * i, 0): "-" for i in range(n)}
    row = {i: 2 * i for i in range(n)}
    end = dict.fromkeys(range(n), 0)
    x = 1

    def wire(signal: int, to: int) -> None:
        for col in range(end[signal] + 1, x):
            at = row[signal], col
            cells[at] = "=" if cells.get(at) == "|" else "-"
        for at_row in range(min(row[signal], to) + 1, max(row[signal], to)):
            at = at_row, x
            cells[at] = "=" if cells.get(at) == "-" else "|"
        cells[row[signal], x] = cells[to, x] = "."
        end[signal] = x

    for out, (kind, inputs) in enumerate(gates, n):
        # A port no gate reads holds its row through the first column.
        taken = {at for i, at in row.items() if left[i] or x == 1}
        ends = sorted(inputs, key=row.__getitem__)
        start = row[ends[0]]
        if kind == "~":
            free = [at for at in range(2 * len(cells)) if at not in taken]
            to = min(free, key=lambda at: (abs(at - start), -at))
            wire(ends[0], to)
        else:
            taken -= {row[i] for i in ends}
            to = start + 1
            while taken & {to - 1, to, to + 1}:
                to += 1
            if to + 1 > row[ends[1]]:
                wire(ends[1], to + 1)
                row[ends[1]] = to + 1
                x += 2
            wire(ends[0], to - 1)
            wire(ends[1], to + 1)
        left.subtract(inputs)
        cells[to, x + 1] = kind
        row[out], end[out] = to, x + 1
        x += 3
    wire(root, row[root])
    cells[row[root], x] = ":"
    lines = [""] * (1 + max(at for at, _ in cells))
    for (at, col), char in sorted(cells.items()):
        lines[at] = lines[at].ljust(col) + char
    return "\n".join(lines)


def _every_input(table: str, n: int) -> tuple[list[int], str]:
    return list(range(n)), table


def _unshared(table: str, n: int) -> tuple[list[DecisionNode], int]:
    """Return a decision tree in which every subtable has its own node."""
    nodes = [DecisionNode(n, 0, 0), DecisionNode(n, 1, 1)]

    def node(part: str, level: int) -> int:
        if len(set(part)) == 1:
            return int(part[0])
        half = len(part) // 2
        found = DecisionNode(
            level, node(part[:half], level + 1), node(part[half:], level + 1)
        )
        nodes.append(found)
        return len(nodes) - 1

    root = node(table, 0)
    return nodes, root


def _no_lookup(*_: object, **__: object) -> list[object]:
    return []


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": ("_essential_table", _every_input),
    "shared subtrees": ("tree.reduced_diagram", _unshared),
    "lookup": ("folded_tables", _no_lookup),
    "letter blocks": ("folded_table.MAX_BLOCK", 1),
    "signed weights": ("signed_sum", None),
    "state walk": ("walked", None),
}
