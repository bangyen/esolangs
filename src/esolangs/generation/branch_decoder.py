"""Hoisted subtract-and-branch trees with direct or indirect jump targets."""

from esolangs.generation.helpers import (
    _ASCII_ONE,
    _ASCII_ZERO,
    _validate_truth_table,
    subtree_ids,
    subtree_slot,
)


def hoisted_tree(
    truth_table: str,
    perm: tuple[int, ...],
    *,
    direct: bool = False,
    flip: bool = False,
    rest: str | None = None,
) -> str:
    """Emit one input order's hoisted program; with shared residuals.

    ``perm[k]`` is the input the tree tests at level ``k``; the read block
    stays in input order, so the program consumes its input stream exactly
    as the node-read build did.  A subtree already emitted is jumped to,
    not repeated.  ``direct`` renders byte I/O and immediate jump targets
    from the same folded instructions.  ``flip`` branches on a 0 bit
    instead of a 1 and the one half falls through, so a repeated zero half
    is a jump target, not a relay jump.  Indirect, the test ``-48 - (-x)``
    runs on a per-input copy of the constant, spent with the path; direct,
    it is ``x - 48`` on the byte as read (:func:`_direct_flip_tree`).

    With ``rest``, ``truth_table`` is a bit of the first inputs, a tree over
    them leaves it in a cell after the value cells, and a second tree reads
    the inputs after them and tests that cell last: its table is ``rest``,
    whose input 0 is the bit.  A leaf of the first tree subtracts a constant
    from the cell, which leaves it not positive and so jumps, or jumps alone.
    """
    first = _validate_truth_table(truth_table)
    n = first if rest is None else first + _validate_truth_table(rest) - 1
    extra = 0 if rest is None else 1
    neg49 = 0
    vbase = 4
    bit = vbase + n
    nxtbase = vbase + n + extra
    cbase = nxtbase + n

    # (a operand, b operand, kind, kind's argument); ``a``/``b`` are data
    # offsets made absolute below, and ``kind`` picks how ``c`` is filled.
    # A ``one`` or ``jump`` argument is the instruction index it goes to.
    instructions: list[tuple[int, int, str, int]] = [
        (vbase + i, -2, "nxt", i) for i in range(n)
    ]

    def tree(truth_table: str, perm: tuple[int, ...], *, last: bool) -> None:
        """Lay one tree out; ``last`` prints its leaves, else they pass on."""
        ids = subtree_ids(truth_table)
        # First instruction of each emitted subtree, by :func:`subtree_slot` name.
        placed: dict[tuple[int, int], int] = {}

        def resolve(level: int, block: int) -> tuple[int, int, tuple[int, int]]:
            return subtree_slot(ids, level, block, skip=True)

        def emit(level: int, block: int) -> None:
            """Lay the subtree out where control falls in, or jump to its copy.

            The jump ``0 0 c`` empties the always-zero cell 0, so it is taken.
            """
            level, block, slot = resolve(level, block)
            if slot in placed:
                instructions.append((0, 0, "jump", placed[slot]))
                return
            placed[slot] = len(instructions)
            if slot[0] < 0:
                if last:
                    instructions.append((-3, 1 + slot[1], "out", 0))
                    instructions.append((0, 0, "halt", 0))
                elif slot[1]:
                    instructions.append((bit, 1, "set", -1))
                else:
                    instructions.append((0, 0, "jump", -1))
                return
            at = len(instructions)
            instructions.append((0, 0, "", 0))  # the branch, once its target is known
            emit(level + 1, 2 * block + flip)
            # The other subtree is branched to, so an earlier copy costs nothing.
            one = placed.get(resolve(level + 1, 2 * block + 1 - flip)[2])
            if one is None:
                one = len(instructions)
                emit(level + 1, 2 * block + 1 - flip)
            if flip:
                instructions[at] = (
                    cbase + perm[level],
                    vbase + perm[level],
                    "one",
                    one,
                )
            else:
                instructions[at] = (vbase + perm[level], neg49, "one", one)

        emit(0, 0)

    if rest is None:
        tree(truth_table, perm, last=True)
    else:
        tree(truth_table, perm, last=False)
        root = len(instructions)
        instructions[:] = [
            (a, b, kind, root if arg == -1 else arg) for a, b, kind, arg in instructions
        ]
        # The direct 0-branching tree's cell starts set, so it holds the
        # complement.
        half = len(rest) // 2
        ordered = "".join(
            rest[(b ^ (direct and flip)) * half + row]
            for row in range(half)
            for b in (0, 1)
        )
        tree(ordered, (*range(first, n), n), last=True)

    if direct:
        render = _direct_flip_tree if flip else _direct_tree
        return render(instructions, n, extra)

    onebase = cbase + (n + extra) * flip
    # One target cell per distinct target: two branches to one copy share it.
    targets = dict.fromkeys(
        arg for _a, _b, kind, arg in instructions if kind in {"one", "jump", "set"}
    )
    slot_of = {arg: i for i, arg in enumerate(targets)}
    data_base = 9
    code_base = data_base + onebase + len(targets)

    cells: list[int] = []
    for a, b, kind, arg in instructions:
        if kind == "out":
            cells += [-3, data_base + b, 0]
        elif kind == "halt":
            cells += [0, 0, 3]
        elif kind == "nxt":
            cells += [data_base + a, -2, data_base + nxtbase + arg]
        elif kind == "jump":
            cells += [0, 0, data_base + onebase + slot_of[arg]]
        else:
            cells += [data_base + a, data_base + b, data_base + onebase + slot_of[arg]]

    data = (
        [-_ASCII_ONE, _ASCII_ZERO, _ASCII_ONE, -1]
        + [0] * n
        + [-_ASCII_ZERO] * extra
        + [code_base + 3 * (i + 1) for i in range(n)]
        + [-_ASCII_ZERO] * ((n + extra) * flip)
        + [code_base + 3 * arg for arg in targets]
    )
    # Instruction 0 jumps over inert low-address data to the code.  Keeping
    # the data first shortens every repeated a/b/c operand; the large code
    # targets remain values stored once in that data.
    prelude = [0, 0, 6, -1, 0, 0, code_base, 0, 0]
    cells = prelude + data + cells
    return " ".join(map(str, cells))


def _direct_tree(
    instructions: list[tuple[int, int, str, int]], n: int, extra: int
) -> str:
    """Render hoisted reads and a shared tree with direct byte I/O."""
    # D residual tests need at most D zero-edge jumps and four leaf commands.
    # Three commands per read give <=3n+2D+4 instructions, plus 7+n prefix cells.
    data_base = 3
    code_base = 7 + n + extra

    def address(index: int) -> int:
        return code_base + 3 * (index + 2 * min(index, n))

    cells = [0, 0, code_base, -_ASCII_ONE, _ASCII_ZERO, _ASCII_ONE, 0] + [0] * n
    cells += [-_ASCII_ZERO] * extra
    for index, (a, b, kind, arg) in enumerate(instructions):
        if kind == "nxt":
            # Byte I/O ignores its third cell; zero is the minimal spelling.
            # the reader takes +byte; negate it before the tree tests 49-byte.
            value = data_base + a
            pc = address(index)
            cells += [-1, 6, 0, value, value, pc + 6, 6, value, pc + 9]
        elif kind == "out":
            cells += [data_base + b, -1, 0]
        elif kind == "halt":
            cells += [0, 0, -1]
        elif kind == "jump":
            cells += [0, 0, address(arg)]
        else:
            cells += [data_base + b, data_base + a, address(arg)]
    return " ".join(map(str, cells))


def _direct_flip_tree(
    instructions: list[tuple[int, int, str, int]], n: int, extra: int
) -> str:
    """Render the 0-branching tree: one instruction a read, no negation.

    The reader takes +byte and ``48 x target`` leaves 0 on a ``0``, so the
    read lands in the value cell as it is (AND n=8 362 -> 174 chars
    against the 1-branching tree's three instructions a read).
    """
    zero = 3  # cells 3, 4: the bytes 48 and 49, the test's and the prints'
    value = 5 - 4  # a value offset (vbase 4) to its cell
    code_base = 5 + n + extra
    cells = [0, 0, code_base, _ASCII_ZERO, _ASCII_ONE] + [0] * n
    cells += [_ASCII_ONE] * extra
    for a, b, kind, arg in instructions:
        if kind == "nxt":
            cells += [-1, value + a, 0]
        elif kind == "out":
            cells += [zero + b - 1, -1, 0]
        elif kind == "halt":
            cells += [0, 0, -1]
        elif kind == "jump":
            cells += [0, 0, code_base + 3 * arg]
        elif kind == "set":
            cells += [zero + 1, value + a, code_base + 3 * arg]
        else:
            cells += [zero, value + b, code_base + 3 * arg]
    return " ".join(map(str, cells))
