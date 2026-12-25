"""The simplest SendStuff generator: a decision tree, a named node a branch."""

from collections import Counter
from string import ascii_letters, digits

from esolangs.generation.decision import DecisionLayers

_CHARS = digits + ascii_letters + "_."


def _name(rank: int) -> str:
    """Count in names of one character, then two, the first character last."""
    name = _CHARS[rank % 64]
    while rank := rank // 64:
        rank -= 1
        name = _CHARS[rank % 64] + name
    return name


def plain(table: str) -> str:
    """Branch b of the tree leads to 2b on a 0 and 2b + 1 on a 1; 1 is the root."""
    size = len(table)
    uses = Counter(
        answer for row in range(0, size, 2) for answer in {*table[row : row + 2]}
    )
    # An answer is named as often as it is, a branch once: the shorter names first.
    keys: list[int | str] = [*range(2, size), *dict.fromkeys(table)]
    keys.sort(key=lambda key: -uses[key] if isinstance(key, str) else -1)
    names = {key: _name(rank) for rank, key in enumerate(keys)}

    def read(branch: int) -> str:
        zero, one = (
            names[to if to < size else table[to - size]]
            for to in (2 * branch, 2 * branch + 1)
        )
        return f"!y {one}!z {zero}"

    program = "@o(>(Subtract 49>%))@z(>(Divide 48>(Subtract 1>%)))@y(Input!o %)"
    for answer in dict.fromkeys(table):
        program += f"|{names[answer]}(Constant {48 + int(answer)}>(Output))"
    # Definitions precede users: the deepest level first.
    for branch in sorted(range(2, size), key=lambda branch: -branch.bit_length()):
        program += f"|{names[branch]}({read(branch)})"
    return f"{program}>({read(1)})"


def _tree(table: str) -> DecisionLayers:
    """Number each branch, whether or not its subtable is another's."""
    size = len(table)
    return DecisionLayers(
        1,
        tuple(
            {
                at: (2 * at, 2 * at + 1)
                if 4 * first <= size
                else (int(table[2 * at - size]), int(table[2 * at + 1 - size]))
                for at in range(first, 2 * first)
            }
            for first in (1 << depth for depth in range(size.bit_length() - 1))
        ),
    )


ROUTES = {
    "constants": ("_constant_reader", None),
    "ignored inputs": ("_alike", lambda *_: False),
    "shared subtrees": ("decision_layers", _tree),
    "one constant": ("constant_table", None),
    "one remainder": ("remainder_test", None),
    "counting": ("count_test", None),
}
