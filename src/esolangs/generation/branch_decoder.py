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
) -> str:
    """Emit one input order's hoisted program; with shared residuals.

    ``perm[k]`` is the input the tree tests at level ``k``; the read block
    stays in input order, so the program consumes its input stream exactly
    as the node-read build did.  A subtree already emitted is jumped to,
    not repeated.  ``direct`` renders byte I/O and immediate jump targets
    from the same folded instructions.  ``flip`` (indirect only) branches
    on a 0 bit instead of a 1: the test ``-48 - (-x)`` runs on a per-input
    copy of the constant, spent with the path, and the one half falls
    through, so a repeated zero half is a jump target, not a relay jump.
    """
    n = _validate_truth_table(truth_table)
    if flip and direct:
        raise ValueError("flip is the indirect tree's test")
    neg49 = 0
    vbase = 4
    nxtbase = vbase + n
    cbase = nxtbase + n

    # (a operand, b operand, kind, kind's argument); ``a``/``b`` are data
    # offsets made absolute below, and ``kind`` picks how ``c`` is filled.
    # A ``one`` or ``jump`` argument is the instruction index it goes to.
    instructions: list[tuple[int, int, str, int]] = [
        (vbase + i, -2, "nxt", i) for i in range(n)
    ]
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
            instructions.append((-3, 1 + slot[1], "out", 0))
            instructions.append((0, 0, "halt", 0))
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
            instructions[at] = (cbase + perm[level], vbase + perm[level], "one", one)
        else:
            instructions[at] = (vbase + perm[level], neg49, "one", one)

    emit(0, 0)

    if direct:
        return _direct_tree(instructions, n)

    onebase = cbase + n * flip
    # One target cell per distinct target: two branches to one copy share it.
    targets = dict.fromkeys(
        arg for _a, _b, kind, arg in instructions if kind in {"one", "jump"}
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
        + [code_base + 3 * (i + 1) for i in range(n)]
        + [-_ASCII_ZERO] * (n * flip)
        + [code_base + 3 * arg for arg in targets]
    )
    # Instruction 0 jumps over inert low-address data to the code.  Keeping
    # the data first shortens every repeated a/b/c operand; the large code
    # targets remain values stored once in that data.
    prelude = [0, 0, 6, -1, 0, 0, code_base, 0, 0]
    cells = prelude + data + cells
    return " ".join(map(str, cells))


def _direct_tree(instructions: list[tuple[int, int, str, int]], n: int) -> str:
    """Render hoisted reads and a shared tree with direct byte I/O."""
    # D residual tests need at most D zero-edge jumps and four leaf commands.
    # Three commands per read give <=3n+2D+4 instructions, plus 7+n prefix cells.
    data_base = 3
    code_base = 7 + n

    def address(index: int) -> int:
        return code_base + 3 * (index + 2 * min(index, n))

    cells = [0, 0, code_base, -_ASCII_ONE, _ASCII_ZERO, _ASCII_ONE, 0] + [0] * n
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


def tree_steps(cells: list[int], n: int, *, direct: bool) -> int:
    """Longest emitted tree path. Every test consumes a distinct input bit."""
    from functools import cache

    @cache
    def visit(pc: int) -> int:
        if pc < 0 or pc + 2 >= len(cells):
            return 0
        if not direct and pc == len(cells) - 3:
            return 1
        a, b, target = cells[pc : pc + 3]
        if (direct and b == -1) or (not direct and a == -3):
            return 1 + visit(pc + 3)
        jump = target if direct else cells[target]
        if a == b == 0:
            return 1 + visit(jump)
        return 1 + max(visit(pc + 3), visit(jump))

    reads = 3 * n if direct else n
    code = cells[2] if direct else cells[3]
    return 1 + reads + visit(code + 3 * reads)
