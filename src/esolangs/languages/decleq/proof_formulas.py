"""Source, command-image and written memory prices for Decleq."""

from decimal import Decimal

from esolangs.languages.decleq.lookup import Lookup, dictionary
from esolangs.runtime.memory import format_integer, parse_int_memory


def _bits(value: int) -> int:
    return (value.bit_length() or 1) + (value < 0)


def _lookup_growth(
    layout: Lookup, cells: list[int], retained: int, n_inputs: int
) -> int:
    """Price the two live addresses before word fetch and after bit selection."""
    groups = layout.groups
    high = groups.bit_length() - 1
    maximum = 0
    for group in range(groups):
        # Every patched operand starts at zero (one bit). The first entry
        # changes cell zero to -1; each retained ASCII read adds five bits.
        common = 1 + 5 * retained
        for depth in range(1, high):
            index = group >> (high - depth)
            address = layout.root + (1 << depth) - 1 + index
            common += address.bit_length() - 1
        if high:
            common += (layout.root + groups - 1 + group).bit_length() - 1
        lo = layout.payload + group * layout.page
        for address in range(lo, lo + layout.page):
            word = cells[address]
            # At offset zero both dictionary addresses are largest; the
            # final jump changes -1 to -2, adding one more sign-magnitude bit.
            fetch = (address + 1).bit_length() - 1
            if layout.page == groups == 1 and retained < n_inputs:
                fetch += 5  # No guard has cleared the ignored ASCII byte.
            output = (word - 1).bit_length() + (word - 2).bit_length() - 1
            maximum = max(
                maximum, common + address.bit_length() - 1 + max(fetch, output)
            )
    return maximum


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """Price the memory peak separately from the terminal PC and input cursor."""
    cells = parse_int_memory(program)
    base = sum(map(_bits, cells))
    if cells[0] == -1:
        growth = 6
    elif cells[3] == -2:
        growth = 5 * n + 5
    else:
        start = cells[2]
        inputs = [i for i in range(n) if cells[start + 3 * i + 1] != 4]
        # The dictionary's length names the word width.
        width = next(w for w in (4, 8, 16) if len(dictionary(w)[0]) == start - 5)
        layout = Lookup(n, inputs, width)
        growth = _lookup_growth(layout, cells, len(inputs), n)
    return {"W": base + growth + len(cells).bit_length() + n.bit_length()}


def _pointer_chars(run: range) -> int:
    """Count digits and separators at each decimal threshold in a progression."""
    count = (run.stop - run.start) // run.step
    size = 2 * count
    threshold = 10
    while threshold <= run[-1]:
        size += count - max(0, (threshold - run.start + run.step - 1) // run.step)
        threshold *= 10
    return size


def source_terms(n: int, _program: str) -> dict[str, int]:
    """Price the fixed decoder, directory runs and widest possible word pointers."""
    if n < 8:
        return {"D": (396, 606, 900)[n - 5] if n >= 5 else 0}
    layout = Lookup(n, range(n))
    size = (
        sum(
            len(format_integer(v)) + 1
            for v in (*layout.entry, *layout.code, *layout.exit)
        )
        - 1
    )
    size += 2 * (layout.start - len(layout.entry))
    size += sum(map(_pointer_chars, layout.directory()))
    width = layout.width
    digits = Decimal((1 << width) + width + 5).adjusted() + 1
    return {"D": size + ((1 << n) // width) * (1 + digits)}
