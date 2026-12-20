"""Fixed-size Stisp lookups: nested lists of answers under shared selectors."""

from collections.abc import Iterator
from dataclasses import dataclass
from string import ascii_lowercase, ascii_uppercase, digits

from esolangs.generation.template import (
    InputSlot,
    TemplateLayout,
    TemplateToken,
    layout_fragments,
)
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


def _select(bits: int) -> str:
    """Equations picking one of ``2**bits`` list elements by a frame's bits."""
    names = ascii_lowercase[: 1 << bits]
    pattern = " ".join(names)
    return "".join(
        f"({pattern})->s[{','.join(f'{i:0{bits}b}')}]={name};"
        for i, name in enumerate(names)
    )


def _nest(heads: list[str], levels: tuple[int, ...]) -> list[str]:
    """Group into nested lists, the last level innermost; only atoms need spaces."""
    for bits in reversed(levels):
        step = 1 << bits
        space = "" if heads[0].startswith("(") else " "
        heads = [
            f"({space.join(heads[i : i + step])})" for i in range(0, len(heads), step)
        ]
    return heads


@dataclass(frozen=True)
class NestedLookup:
    """One equation a prefix holds a nested list of answer words.

    Frames select down to a word, halve it to four answers, spell those as a
    list and select the last time.
    """

    prefix: int
    levels: tuple[int, ...]
    halvings: int

    @classmethod
    def plan(cls, n: int) -> "NestedLookup":
        """Widen words where their dictionary pays; a tile holds 16n of them."""
        halvings = (n >= 15) + (n >= 23)
        free = n - 2 - halvings
        if n < 12:
            levels = (2,) * min(free // 2, 4)
        else:
            levels = (2, 2, 3, 3)
            while 1 << sum(levels) < 16 * n:
                levels = (3, *levels)
        return cls(free - sum(levels), levels, halvings)

    def _selectors(self) -> str:
        """The list selectors, then four answers for each last-level atom."""
        widths = sorted({*self.levels, 2, *([1] if self.halvings else [])})
        masks = (f"{_FIRST[v]}->m[]=({' '.join(f'{v:04b}')});" for v in range(16))
        return "".join((*map(_select, widths), *masks))

    def _halves(self) -> Iterator[str]:
        """Yield each word's equation, its two halves in a list."""
        for level in range(self.halvings, 0, -1):
            bits = 4 << level
            half, width = bits // 2, _width(bits)
            small = _width(half)
            for value in range(1 << bits):
                high, low = divmod(value, 1 << half)
                pair = f"({_atom(high, small)} {_atom(low, small)})"
                yield f"{_atom(value, width)}->h[]={pair};"

    def _frames(self) -> tuple[TemplateToken, ...]:
        def choose(bits: int) -> tuple[TemplateToken, ...]:
            return ("->s[", *(_BIT, ",") * (bits - 1), _BIT, "]")

        lists = (part for bits in self.levels for part in choose(bits))
        halves = ("->h[]", *choose(1)) * self.halvings
        return (*lists, *halves, "->m[]", *choose(2))

    def size(self) -> int:
        """Count the characters, the same for every table."""
        word, tiles = _width(4 << self.halvings), 1 << self.prefix
        lists, count = 0, tiles
        for bits in self.levels:
            lists += 2 * count
            count <<= bits
        spaces = count - (count >> self.levels[-1])
        keys = tiles * (8 + max(2 * self.prefix - 3, 0)) if self.prefix else 0
        frames = sum(5 + 2 * bits - 1 for bits in (*self.levels, 2))
        frames += 5 + 11 * self.halvings
        if self.prefix:
            frames += 6 + max(2 * self.prefix - 3, 0)
        halves = sum(
            (1 << bits) * (_width(bits) + 2 * _width(bits // 2) + 10)
            for bits in (4 << level for level in range(1, self.halvings + 1))
        )
        shared = len(self._selectors()) + halves
        return shared + keys + lists + spaces + count * word + frames

    def atoms(self) -> int:
        """Count the atom characters of one list and of every frame."""
        words = _width(4 << self.halvings) << sum(self.levels)
        frames = sum(1 + bits for bits in (*self.levels, 2))
        return words + self.prefix + frames + 1 + 3 * self.halvings

    def emit(self, table: str) -> TemplateLayout:
        bits = 4 << self.halvings
        width = _width(bits)
        words = [
            _atom(int(table[j : j + bits], 2), width)
            for j in range(0, len(table), bits)
        ]
        heads = _nest(words, self.levels)
        shared = self._selectors() + "".join(self._halves())
        if not self.prefix:
            return layout_fragments((shared, heads[0], *self._frames()))
        keys = (f"{i:0{self.prefix}b}" for i in range(len(heads)))
        tiles = "".join(
            f"{key[0]}->p[{','.join(key[1:])}]={head};"
            for key, head in zip(keys, heads, strict=True)
        )
        tail = [token for _ in range(self.prefix - 1) for token in (_BIT, ",")][:-1]
        return layout_fragments(
            (shared + tiles, _BIT, "->p[", *tail, "]", *self._frames())
        )


def small_lookup(table: str, n: int) -> TemplateLayout:
    """At six and seven inputs, select a unary map, then apply the last input."""
    prefix = n - 4
    rules = ["I->c[x]=x;N->c[0]=1;N->c[1]=0;x->c[y]=x;(a b)->b[0]=a;(a b)->b[1]=b;"]
    heads = ["0IN1"[int(table[j : j + 2], 2)] for j in range(0, len(table), 2)]
    heads = _nest(heads, (1, 1, 1))
    for index, head in enumerate(heads):
        key = (
            "(" + " ".join(f"{index:0{prefix}b}") + ")"
            if index + 1 < len(heads)
            else "x"
        )
        rules.append(f"{key}->a[]={head};")
    return layout_fragments(
        (
            "".join(rules),
            "(",
            *(_BIT, " ") * (prefix - 1),
            _BIT,
            ")->a[]",
            *("->b[", _BIT, "]") * 3,
            "->c[",
            _BIT,
            "]",
        )
    )
