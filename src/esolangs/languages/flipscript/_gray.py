"""Scan table rows in Gray order, using exact Boolean match flags."""

from collections.abc import Sequence


def _letters(index: int) -> str:
    """Spell an index as letters to avoid numeric suffix rounding."""
    letters = []
    while True:
        index, digit = divmod(index, 26)
        letters.append(chr(ord("A") + digit))
        if not index:
            return "".join(reversed(letters))


def _names(count: int) -> tuple[list[str], list[str]]:
    return (
        ["MATCH" + _letters(i) for i in range(count)],
        ["TAIL" + _letters(i) for i in range(count + 1)],
    )


def gray_lookup(table: str, n: int, used: Sequence[int]) -> str:
    """Track whether each suffix of the row still matches the input."""
    matched, tails = _names(len(used))
    slots = dict(zip(used, reversed(matched), strict=True))
    lines = ["start(0)"]
    for i in range(n):
        if (name := slots.get(i)) is None:
            lines.append("num X=input")
        else:
            lines.extend((f"num {name}=input", f"num {name}=1-{name}"))
    lines.append(f"num {tails[-1]}=1")

    def refresh(top: int) -> None:
        lines.extend(
            f"num {tails[j]}={matched[j]}*{tails[j + 1]}" for j in range(top, -1, -1)
        )

    refresh(len(used) - 1)
    previous = 0
    for i in range(len(table)):
        row = i ^ (i >> 1)
        if i:
            changed = (row ^ previous).bit_length() - 1
            name = matched[changed]
            lines.append(f"num {name}=1-{name}")
            refresh(changed)
        lines.extend(("up stop", f'up output("{table[row]}")', "flip(TAILA==1)"))
        previous = row
    return "\n".join(lines)
