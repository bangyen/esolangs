"""Fargo lookup trees with fixed-width mask names."""

from collections.abc import Iterator
from string import ascii_lowercase

from esolangs.generation.helpers import constant_span_test

# Truth-table order 00,01,10,11. C and E read the bits, J and L invert them.
_FOUR = "0ABCDEFGHIJKLMN1"
_BASE = (
    "C @ 1",
    "E @ 0",
    "J ^ 1 E",
    "L ^ 1 C",
    "A & C E",
    "B & C J",
    "D & L E",
    "F ^ C E",
    "G | C E",
    "H & L J",
    "I ^ C J",
    "K | C J",
    "M | L E",
    "N | L J",
)


# Two Latin-1 characters encode 15 data bits. Reserve prior function names,
# delimiters, binary literals, and the prefixes of level-specific selectors.
_DIGITS = "".join(
    chr(i) for i in (*range(33, 127), *range(161, 256)) if chr(i) not in ":#01Sz["
)
_SIGNS = "".join(
    c for c in _DIGITS if c not in _FOUR + ascii_lowercase[:16] + "&|^%$@<>"
)[:128]


def _pair(value: int) -> str:
    high, low = divmod(value, len(_DIGITS))
    return _DIGITS[high] + _DIGITS[low]


def _byte(mask: int) -> str:
    """Name an eight-row mask: U+0100.. spells no delimiter, literal or built-in."""
    return chr(0x100 + mask)


def _mask_name(bits: int, mask: int) -> str:
    return _FOUR[mask] if bits == 4 else _byte(mask)


def _selectors(n: int) -> Iterator[str]:
    for index in range(2, n):
        yield f"S{index} p q ^ p & @ {index:b} ^ p q"


def _mux(index: int, values: list[str]) -> str:
    while len(values) > 1:
        values = [
            f"S{index} {lo} {hi}"
            for lo, hi in zip(values[::2], values[1::2], strict=True)
        ]
        index += 1
    return values[0]


def _groups(n: int, bits: int) -> Iterator[tuple[int, int, str]]:
    for index in range(bits.bit_length() - 1, n, 4):
        depth = min(n - index, 4)
        args = ascii_lowercase[: 1 << depth]
        yield index, len(args), f"z{index} {' '.join(args)} {_mux(index, list(args))}"


def lookup_size(n: int, bits: int) -> int:
    """Count characters with one separator per token in the final call."""
    if bits == 16:
        return _signed_size(n)
    masks = (1 << n) // bits
    size = sum(len(line) + 1 for line in (*_BASE, *_selectors(n))) + 2 * masks + 5
    if bits == 8:
        size += 9 * 256
    for index, arity, line in _groups(n, bits):
        masks //= arity
        size += len(line) + 1 + masks * (len(f"z{index}") + 1)
    return size


def best_lookup(n: int) -> tuple[int, int]:
    """Return the shortest fixed lookup length and its mask width."""
    return min((lookup_size(n, bits), bits) for bits in (4, 8, 16))


def lookup(table: str, n: int, bits: int) -> str:
    """Define each half-mask once, then call the selectors in prefix order.

    A constant subtree above the masks is its literal bit, so a constant half
    or quarter costs one token; :func:`lookup_size` counts none folded.
    """
    if bits == 16:
        return _signed_lookup(table, n)
    lines = [*_BASE, *_selectors(n)]
    if bits == 8:
        lines.extend(_byte_rules())
    groups = list(_groups(n, bits))
    lines.extend(line for _, _, line in groups)
    tokens = ["%", "0"]
    constant = constant_span_test(table)

    def select(level: int, start: int) -> None:
        if level < 0:
            tokens.append(_mask_name(bits, int(table[start : start + bits], 2)))
            return
        index, arity, _ = groups[level]
        if constant(start, start + (arity << index)):
            # A constant subtree is its literal bit, a selector's equal arms.
            tokens.append(table[start])
            return
        tokens.append(f"z{index}")
        for offset in range(arity):
            select(level - 1, start + (offset << index))

    select(len(groups) - 1, 0)
    return "\n".join([*lines, " ".join(tokens), "$"])


def _byte_rules() -> Iterator[str]:
    for mask in range(256):
        lo, hi = divmod(mask, 16)
        yield f"{_byte(mask)} S2 {_FOUR[lo]} {_FOUR[hi]}"


def _signed_levels(n: int) -> Iterator[tuple[int, int]]:
    for index in range(4, n, 3):
        yield index, 1 << min(n - index, 3)


def _sign_name(index: int, signature: int) -> str:
    symbol = _SIGNS[signature]
    if index == 4:
        return symbol
    if index == 7:
        return "z" + symbol
    return f"z{index}" + symbol


def _signed_rules(index: int, arity: int) -> Iterator[str]:
    args = ascii_lowercase[:arity]
    for signature in range(1 << (arity - 1)):
        values = [
            f"^ 1 {v}" if signature & (1 << i) else v for i, v in enumerate(args[1:])
        ]
        values.insert(0, args[0])
        yield f"{_sign_name(index, signature)} {' '.join(args)} {_mux(index, values)}"


def _signed_size(n: int) -> int:
    count = (1 << n) // 16
    # Each normalized 16-bit mask has a two-char name and two one-char halves.
    size = (
        sum(len(line) + 1 for line in (*_BASE, *_selectors(n))) + 9 * 256 + 10 * 32768
    )
    size += 3 * count + 9  # % 0 ^ sign, space-prefixed leaves, newline, $
    for index, arity in _signed_levels(n):
        count //= arity
        # Across all signatures each of the last arity-1 arguments is
        # complemented in exactly half the definitions, adding four chars.
        plain = next(_signed_rules(index, arity))
        size += (1 << (arity - 1)) * (len(plain) + 1 + 2 * (arity - 1))
        size += (len(_sign_name(index, 0)) + 1) * count
    return size


def _signed_lookup(table: str, n: int) -> str:
    """Carry each subtree's first bit into its parent as a complement flag."""
    lines = [*_BASE, *_selectors(n)]
    lines.extend(_byte_rules())
    for mask in range(32768):
        lo, hi = divmod(mask, 256)
        lines.append(f"{_pair(mask)} S3 {_byte(lo)} {_byte(hi)}")
    levels = list(_signed_levels(n))
    for index, arity in levels:
        lines.extend(_signed_rules(index, arity))
    tokens = ["%", "0", "^", table[0]]

    def select(level: int, start: int) -> None:
        if level < 0:
            mask = int(table[start : start + 16], 2)
            if table[start] == "1":
                mask ^= 65535
            tokens.append(_pair(mask))
            return
        index, arity = levels[level]
        signature = sum(
            (table[start + (i << index)] != table[start]) << (i - 1)
            for i in range(1, arity)
        )
        tokens.append(_sign_name(index, signature))
        for i in range(arity):
            select(level - 1, start + (i << index))

    select(len(levels) - 1, 0)
    return "\n".join([*lines, " ".join(tokens), "$"])
