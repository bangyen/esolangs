"""BrainIf lookup: a tree over most inputs, into a dictionary of four-row words.

The first three inputs are kept as a cell's value.  Each leaf of the tree over
the next ones jumps by that value to the word its four rows hold, whose code
reads the last two.
"""

from collections import Counter
from collections.abc import Callable

from esolangs.languages.brainif._assembly import _climb, _resolve

#: Inputs kept as a value, and inputs that a word holds.
_KEPT, _WORD = 3, 2


def bank(table: str) -> str | None:
    """Return the bank of ``table``, or None below six inputs."""
    n = len(table).bit_length() - 1
    height = n - _KEPT - _WORD
    if height < 1:
        return None
    words = [table[at : at + 4] for at in range(0, len(table), 4)]
    out = ["if 0 goto @kept"]
    out += ["@0", "if 49 move right", *_climb(), "if 48 output", "if 48 goto @end"]
    out += ["@1", "if 48 increment", "if 49 output", "if 49 goto @end"]
    read = ["if 48 increment", "if 49 input"]

    def fork(halves: tuple[str, str]) -> list[str]:
        return [f"if {48 + bit} goto @{half}" for bit, half in enumerate(halves)]

    for pair in sorted({word[at : at + 2] for word in words for at in (0, 2)}):
        out += [f"@{pair}", *read, *fork((pair[0], pair[1]))]
    for word, _ in Counter(words).most_common():
        # The kept value is below 48: the first read that matches it leaves a
        # digit, which skips the others.
        out += [f"@{word}", *(f"if {value} input" for value in range(1 << _KEPT))]
        out += fork((word[:2], word[2:]))

    def tree(name: str, bits: int, leaf: Callable[[int], list[str]], at: int) -> None:
        """Test ``bits`` more inputs, the first read already, then write the leaf."""
        if not bits:
            out.extend(leaf(at))
            return
        out.extend([*read, f"if 49 goto @{name}{bits}_{at}"])
        tree(name, bits - 1, leaf, 2 * at)
        out.append(f"@{name}{bits}_{at}")
        tree(name, bits - 1, leaf, 2 * at + 1)

    def keep(value: int) -> list[str]:
        """Count to ``value`` in a fresh cell and go back to the digit."""
        digit = 48 + value % 2
        counted = [f"if {below} increment" for below in range(value)]
        back = [f"if {value} move left", f"if {digit} goto @groups"]
        return [f"if {digit} move right", *counted, *back]

    def picked(group: int) -> list[str]:
        """Go back to the kept value and jump by it."""
        chosen = enumerate(words[group :: 1 << height])
        jumps = [f"if {value} goto @{word}" for value, word in chosen]
        return [f"if {48 + group % 2} move right", *jumps]

    out += ["@kept", "if 0 input"]
    start = len(out)
    tree("kept", _KEPT, keep, 0)
    # The first read is of an empty cell.
    del out[start : start + len(read)]
    out.append("@groups")
    tree("group", height, picked, 0)
    return _resolve([*out, "@end"])
