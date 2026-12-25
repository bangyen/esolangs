"""Bitdeque lookup: a tree over most inputs, into a dictionary of four-row words.

The first four inputs become a run of flags, one of them raised.  Each leaf of
the tree over the next inputs tests the flags in turn, a jump a flag, to the
word its four rows hold; the word's two bits answer.
"""

from collections import Counter
from collections.abc import Callable

from esolangs.generation.template import InputSlot, TemplateToken

#: Inputs that pick a flag, and inputs that a word holds.
_FLAGS, _WORD = 4, 2


def bank(table: str, setter: InputSlot) -> list[TemplateToken] | None:
    """Return the bank of a table read in load order, or None below seven inputs."""
    n = len(table).bit_length() - 1
    height = n - _FLAGS - _WORD
    if height < 1:
        return None
    words = [table[at : at + 4] for at in range(0, len(table), 4)]
    out: list[TemplateToken] = []
    marks: dict[str, int] = {}

    def mark(name: str) -> None:
        # Commands count from 1, and each slot of the load is two.
        marks[name] = 1 + len(out) + n * ("load" in marks)

    def tree(name: str, bits: int, leaf: Callable[[int], list[str]], at: int) -> None:
        """Eject ``bits`` more inputs, then write the leaf they pick."""
        if not bits:
            out.extend(leaf(at))
            return
        out.extend(["EJECT", f"GOTO @{name}{bits}_{2 * at + 1}"])
        tree(name, bits - 1, leaf, 2 * at)
        mark(f"{name}{bits}_{2 * at + 1}")
        tree(name, bits - 1, leaf, 2 * at + 1)

    def raised(rank: int) -> list[str]:
        """Push the raised flag under ``rank`` others."""
        lead = ["PUSH"] if rank % 2 else ["INVERT", "PUSH"]
        flags = ["INVERT", *["PUSH"] * rank, "INVERT"] if rank else []
        return [*lead, *flags, "GOTO @prefix"]

    def tested(group: int) -> list[str]:
        """Drop a flag, and jump if it is raised."""
        picked = words[group :: 1 << height]
        return [part for word in picked for part in ("POP", f"GOTO @{word}")]

    # The four answers of a last bit come first, their addresses one digit.
    out += ["INVERT", "GOTO @load", "GOTO @end", "GOTO @flip", "INVERT", "PUSH"]
    out += ["EJECT", "GOTO @end", "INVERT", "GOTO @end"]
    marks |= {"00": 5, "01": 3, "10": 4, "11": 6}
    for word, _ in Counter(words).most_common():
        mark(word)
        if word[:2] == word[2:]:
            # The register, one here, is kept around the dropped input.
            out += ["PUSH", "EJECT", "POP"]
        else:
            out += ["EJECT", f"GOTO @{word[2:]}", "INVERT"]
        out.append(f"GOTO @{word[:2]}")
    mark("load")
    out += ["INVERT", *[setter] * n]
    tree("flag", _FLAGS, raised, 0)
    mark("prefix")
    tree("group", height, tested, 0)
    mark("flip")
    out += ["POP", "INVERT", "PUSH"]
    mark("end")
    out.append("INVERT")
    return [
        f"GOTO {marks[token[6:]]}"
        if isinstance(token, str) and token.startswith("GOTO @")
        else token
        for token in out
    ]
