"""Write a word of two-answer codes, then select a pair with the suffix inputs."""

from esolangs.generation.helpers import _ASCII_ZERO, move_text
from esolangs.generation.one_way import one_way_tree
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.two_counters import CHUNK_BITS, ONE, READ, ZERO


def suffix_bits(inputs: int) -> int:
    """Fit a power-of-two word of at most 12n cells under two prefix bits.

    Two prefix bits keep the n=3/4 worst sizes
    ([ablations.wider_suffix_20261217]).
    """
    return max(1, min(inputs - 2, (3 * inputs).bit_length() + 1))


def counter_widths(inputs: int) -> tuple[int, int, int]:
    """Return the inputs that fork, count chunks and pick a chunk's cell.

    The last input picks a row of the cell.  The cap keeps the tape, and so
    the workspace, polynomial in n.
    """
    cell = min(6, (inputs - 2) // 2)
    chunk = min(CHUNK_BITS, inputs - 1 - cell)
    return inputs - 1 - cell - chunk, chunk, cell


def _reader(gaps: list[int], high: int) -> str:
    # The first test starts on its guard at cell 1.
    if not high:
        return ""
    reads = ">>".join("," * gap + READ for gap in gaps[:high])
    return reads + move_text(2 * (high - 1), 1, ">", "<")


def _decoder(gaps: list[int], high: int, k: int, *, inverted: bool) -> str:
    code: list[str] = []
    for rank in range(k - 1):
        distance = 1 << (k - 1 - rank)
        code.extend(("," * gaps[high + rank], READ, "[", ">" * distance, "]"))
    # The selected code, less one, is at S+1. Consume its three units,
    # writing its high and low bits at S and S+4. Inverting the initial
    # bits and the updates keeps both cells in {0,1} on both polarities.
    toggle, undo = ("-", "+") if inverted else ("+", "-")
    code.extend(
        (
            "+>>>>+<<<+" if inverted else ">+",
            "[->>>",
            toggle,
            "<<<[-<",
            toggle,
            ">>>>",
            undo,
            "<<<[->>>",
            toggle,
            "<<<]]]",
            ">",
            "," * gaps[-2],
            READ,
            "[>>>>]",
            "," * gaps[-1],
            "<<",
            "+" * _ASCII_ZERO,
            ".",
        )
    )
    return "".join(code)


def _tour(table: str, n: int, k: int, *, inverted: bool) -> str:
    """Write the prefix's word as pair codes from cell 1 and return to its base.

    A code is the pair's two rows as a number (three less it, ``inverted``)
    less one, which the decoder adds back.  The word is walked back once, not
    once a word ([ablations.one_way_words]).
    """
    forks, width = n - k, 1 << k
    words = []
    for start in range(0, len(table), width):
        pairs = (int(table[i : i + 2], 2) for i in range(start, start + width, 2))
        words.append([(2 - v if inverted else v - 1) for v in pairs])
    span = 2 + 2 * max(i for word in words for i, v in enumerate(word) if v or not i)

    def leaf(index: int) -> str:
        pos = 0
        out: list[str] = []
        for i, value in enumerate(words[index]):
            if value:
                dest = 2 * i + 1
                out.append(">" * (dest - pos))
                out.append("+" * value if value > 0 else "-")
                pos = dest
        out.append(">" * (span - pos))
        return "".join(out)

    tree = one_way_tree(table, forks, leaf, one=ONE, zero=ZERO, fold=">>")
    # The reader ends on the root guard, not on the root bit.
    return tree[forks > 0 :] + "<" * (span + forks)


def shorter_lookup(table: str, n: int, incumbent: str) -> str:
    """Race the word of codes, in both polarities, against ``incumbent``."""
    kept = essential_inputs(table, n)
    gaps = [b - a - 1 for a, b in zip([-1, *kept], [*kept, n], strict=True)]
    k = suffix_bits(len(kept))
    high = len(kept) - k
    reader = _reader(gaps, high)
    table = read_at(table, kept, n)
    best = incumbent
    for inverted in (False, True):
        decoder = _decoder(gaps, high, k, inverted=inverted)
        if len(reader) + len(decoder) < len(best):
            word = _tour(table, len(kept), k, inverted=inverted)
            best = min(best, reader + word + decoder, key=len)
    return best
