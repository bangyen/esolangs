"""Fixed-size Stisp lookup with a shared dictionary of binary mask halves."""

from dataclasses import dataclass
from string import ascii_lowercase, ascii_uppercase, digits

from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.languages.stisp.descriptor import PAIR

_FIRST = digits + ascii_uppercase
_DIGITS = _FIRST + ascii_lowercase
_BIT = InputSlot(1, PAIR)


def _width(bits: int) -> int:
    capacity = len(_FIRST)
    width = 1
    while capacity < 1 << bits:
        width += 1
        capacity *= len(_DIGITS)
    return width


def _atom(value: int, width: int) -> str:
    suffix = []
    for _ in range(width - 1):
        value, remainder = divmod(value, len(_DIGITS))
        suffix.append(_DIGITS[remainder])
    return _FIRST[value] + "".join(reversed(suffix))


@dataclass(frozen=True)
class PackedLookup:
    """A prefix equation selects a key, then a tile, a mask, and its bit."""

    n: int
    mask: int
    column: int
    group: int

    @classmethod
    def tail(cls, n: int) -> "PackedLookup":
        if n <= 20:
            return cls(n, 4 if n < 15 else 8, 3 if n <= 11 else 4, 3)
        mask = 8 if n < 24 else 16
        group = n.bit_length() - 1
        # Head and frame peaks together fit in 4n ASCII bytes. Each decoder
        # frame carries one block-name byte and one argument byte.
        free = 4 * n - group - 3 - 2 * (mask.bit_length() - 1)
        width = _width(mask)
        column = (free // width).bit_length() - 1
        if width * (1 << column) + column > free:
            column -= 1
        return cls(n, mask, column, group)

    @property
    def prefix(self) -> int:
        return self.n - (self.mask.bit_length() - 1) - self.column - self.group

    def size(self) -> int:
        """Count literal characters, input slots and fixed-width mask names."""
        a, b, k = self.prefix, self.group, self.column
        keys, groups, words = 1 << a, 1 << b, 1 << k
        key, word = _width(a), _width(self.mask)
        prefixes = keys * (2 * a + 8 + key)
        tiles = keys * groups * (key + 2 * b + 7 + (word + 1) * words)
        names = sum(len(f"v{i}") for i in range(words))
        selectors = words * (names + words + 2 * k + 7) + names
        depth = self.mask.bit_length() - 1
        decoder = sum(
            2 * (1 << bits) * (_width(bits) + 8 + _width(bits // 2))
            for level in range(1, depth + 1)
            for bits in (1 << level,)
        )
        # Parenthesized input list, empty key frame, two argument frames,
        # and one unary frame per mask level.
        stack = 2 * (a + b + k) + 14 + 6 * depth
        return prefixes + tiles + selectors + decoder + stack

    def emit(self, table: str) -> TemplateLayout:
        rules = []
        prefix, group, column = self.prefix, self.group, self.column
        count = 1 << column
        width = _width(self.mask)
        key_width = _width(prefix)
        for high in range(1 << prefix):
            key = _atom(high, key_width)
            head = " ".join(f"{high:0{prefix}b}")
            rules.append(f"({head})->a[]={key};")
            for low in range(1 << group):
                args = ",".join(f"{low:0{group}b}")
                start = ((high << group) + low) * count * self.mask
                words = [
                    _atom(int(table[j : j + self.mask], 2), width)
                    for j in range(start, start + count * self.mask, self.mask)
                ]
                rules.append(f"{key}->b[{args}]=({' '.join(words)});")

        variables = [f"v{i}" for i in range(count)]
        pattern = " ".join(variables)
        for index, var in enumerate(variables):
            args = ",".join(f"{index:0{column}b}")
            rules.append(f"({pattern})->s[{args}]={var};")

        depth = self.mask.bit_length() - 1
        blocks = ascii_lowercase[4 : 4 + depth][::-1]
        for level, block in zip(range(depth, 0, -1), blocks, strict=True):
            bits = 1 << level
            half = bits // 2
            for value in range(1 << bits):
                key = _atom(value, _width(bits))
                for side, child in enumerate(divmod(value, 1 << half)):
                    rhs = _atom(child, _width(half))
                    rules.append(f"{key}->{block}[{side}]={rhs};")

        return layout_fragments(
            (
                "".join(rules),
                "(",
                *(_BIT, " ") * (prefix - 1),
                _BIT,
                ")->a[]->b[",
                *(_BIT, ",") * (group - 1),
                _BIT,
                "]->s[",
                *(_BIT, ",") * (column - 1),
                _BIT,
                "]",
                *(part for block in blocks for part in (f"->{block}[", _BIT, "]")),
            )
        )


def small_lookup(table: str, n: int) -> TemplateLayout:
    """Select a unary map from a nested list, then apply the last input."""
    bits = 1 if n <= 7 else 2
    levels = 3 if n <= 7 else 2
    prefix = n - levels * bits - 1
    rules = ["I->c[x]=x;N->c[0]=1;N->c[1]=0;x->c[y]=x;"]
    variables = ascii_lowercase[: 1 << bits]
    for index, var in enumerate(variables):
        args = ",".join(f"{index:0{bits}b}")
        rules.append(f"({' '.join(variables)})->b[{args}]={var};")
    heads = ["0IN1"[int(table[j : j + 2], 2)] for j in range(0, len(table), 2)]
    for _ in range(levels):
        step = len(variables)
        heads = [
            "(" + " ".join(heads[i : i + step]) + ")"
            for i in range(0, len(heads), step)
        ]
    for index, head in enumerate(heads):
        key = (
            "(" + " ".join(f"{index:0{prefix}b}") + ")"
            if index + 1 < len(heads)
            else "x"
        )
        rules.append(f"{key}->a[]={head};")
    frame = ("->b[", *(_BIT, ",") * (bits - 1), _BIT, "]")
    return layout_fragments(
        (
            "".join(rules),
            "(",
            *(_BIT, " ") * (prefix - 1),
            _BIT,
            ")->a[]",
            *frame * levels,
            "->c[",
            _BIT,
            "]",
        )
    )
