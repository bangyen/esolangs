"""Hot Boolean program generator.

AA0 uses the input marker to select the next bit, which chooses between
two subtrees. Equal halves use A0 twice and keep one subtree. Symmetric
tables can instead store one output per set-bit count and take the tail
on input one. Both routes emit the framed output after the last read.

Size:
    Worst 10T-7 chars through three inputs, then 10T-13.
    n=8 majority: 228 chars, n=8 zero: 35 chars.
"""

from esolangs.generation.helpers import _validate_truth_table, subtree_ids
from esolangs.generation.lookup import constant_output, counted_outputs
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

_LEAVES = {"0": "DCC", "1": "DDC"}


def _tree(table: str) -> str:
    """Emit one read per level, keeping equal siblings once."""
    ids = subtree_ids(table)
    n = len(ids) - 1
    pieces: list[str] = []
    pending: list[tuple[int, int] | str] = [(0, 0)]
    while pending:
        item = pending.pop()
        if isinstance(item, str):
            pieces.append(item)
            continue
        depth, slot = item
        if depth == n:
            pieces.append(_LEAVES[table[slot]])
            continue
        level = depth + 1
        lo, hi = 2 * slot, 2 * slot + 1
        if ids[level][lo] == ids[level][hi]:
            pieces.append("A0A0")
            pending.append((level, lo))
        else:
            # AA0 hi lo -> A 1 0 hi lo -> 1 bit 0 hi lo -> bit hi lo.
            pieces.append("AA0(")
            pending.extend((")", (level, lo), ")(", (level, hi)))
    return "".join(pieces)


def _profile_list(outputs: str) -> str:
    """Read into a list cursor, then frame and print its selected head."""
    n = len(outputs) - 1
    # pair b d = S (S I (K b)) (K d); the final cell only needs a head.
    cells = "".join(f"S(S(0K)(K{bit}))(K(" for bit in outputs[:-1])
    data = cells + "K" + outputs[-1] + "))" * n
    # H1 f = f data; H(i+1) f = f (Hi f). AA0 selects tail or identity.
    reader = "S(0K)(" * (n - 1) + f"S(0K)(K({data}))" + ")" * (n - 1)
    return reader + "(AA0(S(0K)(K0))(0K))K(DDC)(DCC)"


def hot(truth_table: str) -> str:
    """Build a Hot program printing the table entry after reading all inputs."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        return "A0A0" * n + _LEAVES[bit]
    if n >= 4 and (outputs := counted_outputs(truth_table, n)) is not None:
        listed = _profile_list(outputs)
        # Even an endpoint test needs a growing constant sibling per tree level.
        if n >= 10:
            return listed
        return min(_tree(truth_table), listed, key=len)
    return _tree(truth_table)


def hot_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return hot(request.table)
