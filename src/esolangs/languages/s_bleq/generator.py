"""S*bleq Boolean program generator: a shared branch tree or a projected lookup.

Reads every input once. Short projections use one cell per output bit or a
digit per row pair; larger tables use packed chunks. Either lookup races the
shared tree, and a table symmetric in its essential inputs also races a
summed read (:mod:`summed_reads`); one symmetric only within classes of
inputs counts each class in its own cell and tests them class by class
(n=12, first half's count above the second's: 849 -> 308 chars).  A
constant consumes all inputs before printing.

Size:
    n=10 random 1847: 1,369 chars, n=10 parity: 174 chars,
    n=10 and: 113 chars (3 cells an input, 4 a change of output by count
    after the first). Constants use 7n+7 chars,
    n+1 commands and bl(3n+3)+bl(n) written bits.
"""

from functools import partial

from esolangs.generation.branch_decoder import hoisted_tree as _sbleq_hoisted
from esolangs.generation.helpers import (
    _validate_truth_table,
    in_input_order,
)
from esolangs.generation.lookup import constant_output
from esolangs.generation.packed_decoder import (
    _packed_nonconstant,
    _sbleq_constant,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.summed_reads import sbleq_classed, sbleq_summed
from esolangs.runtime._program import Program


def s_bleq(truth_table: str) -> str:
    """Read once, then choose a shared tree, projected lookup or summed read.

    Each branch destroys its input once; value cells never alias indirect
    targets. Constants consume all inputs before printing.
    """
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        return _sbleq_constant(n, bit)
    lookup = _packed_nonconstant(truth_table, n, direct=False, race_bits=True)
    if summed := sbleq_summed(truth_table, n) or sbleq_classed(truth_table, n):
        lookup = min(lookup, summed, key=len)
    if _tree_min_chars(truth_table, n) > len(lookup):
        return lookup
    return min(lookup, _tree(truth_table), key=len)


def _tree(truth_table: str) -> str:
    """The hoisted tree, branching on a 1 bit or on a 0 bit: the shorter.

    A branch falls through into the zero half and jumps to the one half, so
    a repeated zero half costs a relay jump a level (AND ran 1.3x its
    complement-input twin NOR); the flipped test costs one constant cell an
    input.
    """
    n = len(truth_table).bit_length() - 1
    return min(
        _compact_tree(in_input_order(truth_table, _sbleq_hoisted), n),
        _compact_tree(
            in_input_order(truth_table, partial(_sbleq_hoisted, flip=True)), n
        ),
        key=len,
    )


def _compact_tree(program: str, n: int) -> str:
    """Remove inert cells and send both print routes to one final instruction.

    The entry subtracts cell zero from itself before jumping, so zero
    remains the relay cell. All value cells stay below contiguous code.
    """
    cells = list(map(int, program.split()))
    code = cells[6]
    exits = [
        at + 2 for at in range(code, len(cells), 3) if cells[at : at + 3] == [0, 0, 3]
    ]
    referenced = set(cells[code:])
    data = [6, *(at for at in range(9, code) if at in referenced)]
    relocated = {old: new for new, old in enumerate(data, 3)}
    delta = 3 + len(data) - code

    def address(old: int) -> int:
        return relocated.get(old, old + delta if old >= code else old)

    # Reader pointers start at13+n; later flip literals are negative, unchanged.
    values = [
        address(cells[at]) if at == 6 or at >= 13 + n else cells[at] for at in data
    ]
    image = [0, 0, relocated[6], *values, *map(address, cells[code:])]
    target_cell = len(image)
    for exit_operand in exits:
        image[exit_operand + delta] = target_cell
    # The code pointer in cell 3 is positive and subtraction of zero makes
    # the last instruction fall through, leaving its target unused.
    image.extend((target_cell + 1, 3, 0, target_cell))
    return " ".join(map(str, image))


def _tree_min_chars(truth_table: str, n: int) -> int:
    """A lower bound on the hoisted tree's characters, from its emission.

    The rendered tree is its cells joined by spaces, so its length is
    the cells' digit counts plus one a cell.  One bottom-up pass over
    the table, keeping a single level of subtable ids, counts the
    distinct subtables whose halves differ -- each is placed once, as
    one branch instruction -- and the distinct targets those branches
    point at; the return expression charges each cell class the
    emission's forced minimum digit width (the read block, branch
    operands, target cells).  A bound past the packed text's length
    proves the packed text wins the race, so the tree need not be
    built. Before compaction, the scaling tree text was 3.65x the packed
    at n = 21 and its build peaks at 2.8 GB at n = 25, against the
    packed build's 1.6 GB.
    """
    data = truth_table.encode()
    level: list[int] = []
    seen: dict[tuple[int, int], int] = {}
    fresh = 2
    branches = 0
    targets: set[int] = set()
    flipped: set[int] = set()  # the flipped tree branches to the zero halves
    leaf_bits = 0
    for i in range(0, len(data), 2):
        zero, one = data[i] & 1, data[i + 1] & 1
        leaf_bits |= 1 << zero | 1 << one
        if zero == one:
            level.append(zero)
            continue
        node = seen.get((zero, one))
        if node is None:
            node = fresh
            fresh += 1
            seen[zero, one] = node
            branches += 1
            targets.add(one)
            flipped.add(zero)
        level.append(node)
    while len(level) > 1:
        seen = {}
        above: list[int] = []
        for zero, one in zip(level[::2], level[1::2], strict=True):
            if zero == one and zero < 2:
                above.append(zero)
                continue
            node = seen.get((zero, one))
            if node is None:
                node = fresh
                fresh += 1
                seen[zero, one] = node
                if zero != one:
                    branches += 1
                    targets.add(one)
                    flipped.add(zero)
            above.append(node)
        level = above

    def digits(value: int) -> int:
        return len(str(value))

    # Either polarity may ship (see _tree), so the floor takes the fewer.
    targets = min(targets, flipped, key=len)
    code_base = 7 + 2 * n + len(targets)
    return (
        branches * 6
        + len(targets) * (digits(code_base + 3 * n) + 1)
        + n * (digits(code_base + 3) + 1)
        + n * 9
        + 16
        + 13 * leaf_bits.bit_count()
        + digits(code_base)
    )


def s_bleq_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return s_bleq(request.table)
