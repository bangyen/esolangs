"""Dispatch a selector register to a shared suffix word at a fixed-width address."""

from dataclasses import dataclass

from esolangs.runtime.memory import format_integer


@dataclass(frozen=True)
class Banks:
    """A positional prefix tree with one decoder inserted after a complete bank."""

    suffix: int
    selectors: int
    height: int
    after: int
    decoder_start: int
    full_decoder_lines: int
    word_digits: int

    @property
    def tree_start(self) -> int:
        return 4 * self.selectors - 1

    @property
    def full_lines(self) -> int:
        return (
            self.tree_start
            + ((self.selectors + 2) << self.height)
            - 2
            + self.full_decoder_lines
        )

    def address(self, depth: int, rank: int, decoder_lines: int) -> int:
        """Start of a prefix node after its earlier leaves and preorder ancestors."""
        first = rank << (self.height - depth)
        internal = first + depth - rank.bit_count()
        return (
            self.tree_start
            + self.selectors * first
            + 2 * internal
            + (decoder_lines if first >= self.after else 0)
        )


def suffix_bits(n: int) -> int:
    """Largest s with 2**s + 2s <= n + [s >= 3], leaving the decoder room.

    From s=3 the wider word wins one input earlier: worst-case prices at
    n=13 are 16,394 chars against 20,384 for s=2, and at n=23 8,248,152
    against 9,804,965 for s=3.  s=2 at n=7 saves nothing on random tables.
    """
    s = n.bit_length() - 1
    while (1 << s) + 2 * s > n + (s >= 3):
        s -= 1
    return s


def bank_layout(n: int, suffix: int) -> Banks:
    # Five selector bits win random tables at n=14..18 (3 lost 8.5% at 18).
    selector_bits = min(5, (n - suffix - 2) // 2)
    selectors = 1 << selector_bits
    height = n - selector_bits - suffix
    lower = 4  # both print/halt pairs
    for level in range(1, suffix):
        children = 1 << (1 << (level - 1))
        lower += 3 * children**2 - children
    children = 1 << (1 << (suffix - 1))
    top = 3 * children**2 - children

    def boundary(done: int) -> int:
        return (
            4 * selectors
            - 1
            + selectors * done
            + 2 * (done - 1 + height - (done - 1).bit_count())
        )

    done = 1
    leaves = 1 << height
    while done <= leaves:
        start = boundary(done)
        first = start + lower
        # The last word has equal halves, hence occupies two instructions.
        digits = len(format_integer(first + top - 2))
        cut = 10 ** (digits - 1)
        if first >= cut:
            return Banks(suffix, selectors, height, done, start, lower + top, digits)
        low, high = done + 1, leaves + 1
        while low < high:
            mid = (low + high) // 2
            if boundary(mid) + lower < cut:
                low = mid + 1
            else:
                high = mid
        done = low
    raise AssertionError("no uniform decimal width for the IEBEL word entries")


def _decoder(words: list[int], layout: Banks) -> tuple[list[str], dict[int, int]]:
    layers = [set(words)]
    for level in range(layout.suffix, 0, -1):
        radix = 1 << (1 << (level - 1))
        layers.append({child for word in layers[-1] for child in divmod(word, radix)})
    lines: list[str] = []
    entries = {}
    for bit in sorted(layers.pop()):
        entries[bit] = layout.decoder_start + len(lines)
        lines.extend(("1 3 -2" if bit else "3 1 -2", "0 0 -1"))
    for level, layer in enumerate(reversed(layers)):
        radix = 1 << (1 << level)
        children, entries = entries, {}
        for word in sorted(layer):
            entries[word] = layout.decoder_start + len(lines)
            left, right = divmod(word, radix)
            lines.append("2 2 -3")
            if left != right:
                lines.append(f"2 1 {children[left]}")
            lines.append(f"1 3 {children[right]}")
    return lines, entries


def selector_lines(selectors: int) -> list[str]:
    """Read the first bits and set the selected register to its own index."""
    lines = ["1 49 0", "3 48 0"]
    depth = selectors.bit_length() - 1
    for rank in range(selectors):
        levels = (rank & -rank).bit_length() - 1 if rank else depth
        for remaining in range(levels, 0, -1):
            right = len(lines) + (2 << remaining)
            lines.extend(("2 2 -3", f"2 3 {right}"))
        lines.append(f"{4 + rank} {4 + rank} 0")
        if rank + 1 < selectors:
            lines.append(f"1 3 {4 * selectors - 1}")
    return lines


def bank_lookup(table: str, layout: Banks) -> str:
    width = 1 << layout.suffix
    words = [int(table[i : i + width], 2) for i in range(0, len(table), width)]
    decoder, entries = _decoder(words, layout)
    lines = selector_lines(layout.selectors)
    groups = 1 << layout.height
    for bank in range(groups):
        levels = (bank & -bank).bit_length() - 1 if bank else layout.height
        for remaining in range(levels, 0, -1):
            right = ((bank >> remaining) << 1) + 1
            target = layout.address(layout.height - remaining + 1, right, len(decoder))
            lines.extend(("2 2 -3", f"2 3 {target}"))
        for selector in range(layout.selectors):
            word = words[selector * groups + bank]
            reg = 4 + selector if selector + 1 < layout.selectors else 1
            lines.append(f"{reg} 0 {entries[word]}")
        if bank + 1 == layout.after:
            lines.extend(decoder)
    return "\n".join(lines)
