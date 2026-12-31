"""The simplest Combientièm generator: a decision tree of named nodes.

A node's name rebinds ``b`` and ``a`` to its two children's names, so the next input
runs the one it picks.  A leaf binds a to its answer and b to ``0``; a's entry holds
the answer when the inputs end, and every other entry is then emptied.
"""

import re
import unicodedata
from itertools import count


def _names(size: int) -> list[str]:
    found: list[str] = []
    for code in count(0x21):
        c = chr(code)
        if len(found) == size:
            return found
        if (
            c not in "NMRDLab01$猫^~"
            and c.isprintable()
            and not unicodedata.combining(c)
            and unicodedata.category(c) not in {"Co", "Cf"}
        ):
            found.append(c)
    return found


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    bits = [bit for bit in "01" if bit in table]
    names = _names(len(bits) + len(table) - 1)
    leaves, nodes = names[: len(bits)], names[len(bits) :]
    # Node k's children are 2k + 1 and 2k + 2, the rows after the last node.
    below = nodes + [leaves[bits.index(row)] for row in table]
    text = (
        "".join(f"N{c}Mb0LDMa{bit}D" for c, bit in zip(leaves, bits, strict=True))
        + "".join(
            f"N{c}Mb{below[2 * k + 2]}LDMa{below[2 * k + 1]}D"
            for k, c in enumerate(nodes)
        )
        + "MR0D"
        + below[0]
        + "$" * n
    )
    # Empty every entry an N or M names but a's Comp one, which holds the
    # answer; then digit d's entry empties both digits' and writes d in a's,
    # and Ra fires a's bit.
    targets = dict.fromkeys(re.findall(r"[NM][^LD]", text))
    targets.pop("Ma")
    clears = "".join(f"{t}D" for t in targets)
    digits = "".join(f"N{d}N0LDN1LDMLa{d}LDD" for d in "01")
    return f"{text}D{clears}{digits}Ra"


def _unshared(table: str) -> tuple[tuple[int, ...], ...]:
    """Number every subtree apart, and none as a constant."""
    ids = count(2)
    levels = range(len(table).bit_length() - 1)
    return (
        *(tuple(next(ids) for _ in range(1 << level)) for level in levels),
        tuple(map(int, table)),
    )


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": ("essential_inputs", lambda _, n: tuple(range(n))),
    "shared subtrees": ("subtree_ids", _unshared),
    "stored table": ("_stored", None),
    "two-answer blocks": ("_HELD", (2,)),
    "state walk": ("_walked", None),
    "named parts": ("_named", lambda units: units),
    "one-entry symbols": ("_ONE_ENTRY", False),
    "digits in Comp entries": ("_DIGIT_HELPERS", False),
    "chained clears": ("_CHAIN", False),
}
