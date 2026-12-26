"""BrainIf Boolean program generator: guarded gotos over one input cell.

A shared decision tree reads every input into one cell, whose last digit
guards each read and jump.  Where few states read the inputs one at a time, a
block of lines a state walks them (:mod:`.walk`): n=12 two adjacent ones
2,380 -> 557 chars.  From six inputs two kept values and a tree, into a
dictionary of four-row words, races both (:mod:`.bank`): n=12 random 38,657 ->
18,105 chars (both measured 2026-12-26).  Cells only count up, so a '0' after a '1'
read climbs 48 lines in a fresh cell.

Size:
    O(T) lines for the lookup; n=10 parity: 1,213 chars, n=10 random 1847:
    7,008 chars; n=8 random 1847: 3,858 chars; n=8 or: 425 chars.  Constants:
    the tree's 28n+770 chars for zero and 28n+11 for one, or the walk's 15n+916
    and 15n+175; n=8 zero: 994 chars.
"""

from esolangs.generation.decision import decision_layers
from esolangs.generation.helpers import _ASCII_ONE, _ASCII_ZERO, _validate_truth_table
from esolangs.generation.projection import readings
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.wrap import align_fields
from esolangs.languages.brainif._assembly import _climb, _resolve
from esolangs.languages.brainif.bank import word_bank
from esolangs.languages.brainif.walk import walk
from esolangs.runtime._program import Program


def brainif(truth_table: str) -> str:
    """Build BrainIf, reading each input in order."""
    n = _validate_truth_table(truth_table)
    routes = [_shared_tree(truth_table), word_bank(truth_table)]
    routes += [walk(truth_table, used, n) for used in readings(truth_table, n)]
    return min((text for text in routes if text is not None), key=len)


def _agree(zero: int, one: int) -> bool:
    """Whether a node's subtrees are one, so that it only reads its input."""
    return zero == one


def _shared_tree(table: str) -> str:
    """Read every input into one cell, each distinct subtree of a level once.

    A node's read overwrites either digit, a 0 falls into its subtree and a 1
    jumps; a subtree already placed is jumped to.
    """
    layers = decision_layers(table)
    n = len(layers.children)
    lines: list[str] = []
    placed: set[tuple[int, int]] = set()

    def enter(level: int, key: int, digits: tuple[int, ...]) -> None:
        """Place a subtree where control falls in, or jump to it."""
        if (level, key) in placed:
            lines.extend(f"if {digit} goto @{level}_{key}" for digit in digits)
            return
        placed.add((level, key))
        lines.append(f"@{level}_{key}")
        if level == n:
            # Only a 1 read before a 0 answer has to climb.
            climbs = any(one == 0 for _, one in layers.children[-1].values())
            lines.extend(_ending(key, climbs=climbs))
            return
        lines.extend(["if 48 increment", "if 49 input"] if level else ["if 0 input"])
        zero, one = layers.children[level][key]
        if _agree(zero, one):
            enter(level + 1, zero, (_ASCII_ZERO, _ASCII_ONE))
            return
        if (level + 1, zero) not in placed:
            lines.append(f"if 49 goto @{level + 1}_{one}")
            enter(level + 1, zero, (_ASCII_ZERO,))
            if (level + 1, one) in placed:
                return
        else:
            enter(level + 1, zero, (_ASCII_ZERO,))
        enter(level + 1, one, (_ASCII_ONE,))

    enter(0, layers.root, ())
    if lines[-1].endswith("@end"):
        # The last ending runs off the end.
        lines.pop()
    return _resolve([*lines, "@end"])


def _ending(answer: int, *, climbs: bool) -> list[str]:
    """Print ``answer`` from either digit; a 0 after a 1 climbs a fresh cell."""
    if answer:
        return ["if 48 increment", "if 49 output", "if 49 goto @end"]
    climb = ["if 49 move right", *_climb()] if climbs else []
    return [*climb, "if 48 output", "if 48 goto @end"]


def brainif_request(request: GenerationRequest) -> Program:
    """Emit source; balanced output lines each command up after its value."""
    text = brainif(request.table)
    return align_fields(text, 2) if request.balance else text
