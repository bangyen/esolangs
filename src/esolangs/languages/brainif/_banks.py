"""Store an input prefix as a cell value and dispatch into shared suffix words."""

from collections import Counter

from esolangs.languages.brainif._assembly import _climb, _resolve


def bank_widths(n: int) -> tuple[int, int]:
    """Selector and suffix widths for a table with at least eight inputs.

    A suffix of ``s`` inputs costs a dictionary of ``2^2^s`` words, which pays
    once every word may stand for eight others.  The selector then widens as
    groups outnumber words: each group saves its fork, each word reads once
    more a rank.  A rank must stay below 48, the first input byte.
    """
    suffix = n.bit_length() - 1
    while (1 << suffix) + 2 * suffix > n:
        suffix -= 1
    spare = n - (1 << suffix) - 2 * suffix
    return min(5, min(3, suffix) + (spare + 1) // 3), suffix


def _output_lines() -> list[str]:
    return [
        "if 0 goto @selector",
        "@w0_0",
        "if 49 move right",
        *_climb(),
        "if 48 output",
        "if 48 goto @done",
        "@w0_1",
        "if 48 increment",
        "if 49 output",
        "if 49 goto @done",
    ]


def bank_program(table: str, selector: int, suffix: int) -> str:
    """Use a saved selector to choose one suffix word at each prefix leaf."""
    n = len(table).bit_length() - 1
    choices = 1 << selector
    width = 1 << suffix
    words = [int(table[i : i + width], 2) for i in range(0, len(table), width)]
    counts = Counter(words)
    levels = [sorted(counts, key=lambda word: (-counts[word], word))]
    for height in range(suffix, 1, -1):
        divisor = 1 << (1 << (height - 1))
        levels.append(
            sorted({half for word in levels[-1] for half in divmod(word, divisor)})
        )

    out = _output_lines()
    for height, entries in enumerate(reversed(levels), 1):
        for word in entries:
            zero, one = divmod(word, 1 << (1 << (height - 1)))
            out.append(f"@w{height}_{word}")
            if height == suffix:
                # The selector is below 48. The first matching read replaces it
                # with ASCII 48 or 49, skipping every remaining read guard.
                out.extend(f"if {rank} input" for rank in range(choices))
            else:
                out.extend(("if 48 increment", "if 49 input"))
            out.extend(
                (
                    f"if 48 goto @w{height - 1}_{zero}",
                    f"if 49 goto @w{height - 1}_{one}",
                )
            )

    groups = len(words) // choices

    def tree(height: int, slot: int, *, selecting: bool) -> None:
        if height:
            if selecting and height == selector:
                out.append("if 0 input")
            else:
                out.extend(("if 48 increment", "if 49 input"))
            right = f"right{int(selecting)}_{height}_{slot}"
            out.append(f"if 49 goto @{right}")
            tree(height - 1, 2 * slot, selecting=selecting)
            out.append("@" + right)
            tree(height - 1, 2 * slot + 1, selecting=selecting)
            return
        bit = 48 + slot % 2
        out.append(f"if {bit} move right")
        if selecting:
            out.extend(f"if {rank} increment" for rank in range(slot))
            out.extend((f"if {slot} move left", f"if {bit} goto @prefix"))
        else:
            out.extend(
                f"if {rank} goto @w{suffix}_{words[rank * groups + slot]}"
                for rank in range(choices)
            )

    out.append("@selector")
    tree(selector, 0, selecting=True)
    out.append("@prefix")
    tree(n - selector - suffix, 0, selecting=False)
    out.append("@done")
    return _resolve(out)
