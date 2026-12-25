"""The simplest Smu generator: a full decision tree, a run for every input bit."""

SKIP = "k((())=())k"
NODE = "n(+)=(|)=()+kkkkkkk()n"
LEAVES = {"0": "z()=(||||++||)z", "1": "o()=(+|||++||)o"}
LAST = "0u(+)=(|)=()+kkkkkk()0u"


def plain(table: str) -> str:
    """Store a node's halves under the bit's two names and push the one it names.

    ``k`` skips the byte's other bits, one fewer in the last node, whose leaf
    then takes the last bit and prints ``0`` or ``1``.
    """

    def node(part: str) -> str:
        if len(part) == 1:
            return "zo"[int(part)]
        half = len(part) // 2
        return f"({node(part[:half])})({node(part[half:])}){'0u' if half == 1 else 'n'}"

    inner = NODE if len(table) > 2 else ""
    leaves = "".join(LEAVES[bit] for bit in "01" if bit in table)
    return SKIP + inner + leaves + LAST + node(table)


def _apart(table: str) -> list[list[int]]:
    """Number every subtree of a level differently."""
    n = len(table).bit_length() - 1
    return [list(range(1 << depth)) for depth in range(n + 1)]


ROUTES = {
    "ignored inputs": ("subtree_ids", _apart),
    "walk": ("walked", None),
    "four-row macros": ("_packed", None),
    "delimiter macros": ("_DELIMITERS", ()),
}
