"""Bleh lookups: literals of four answers a byte under a lazy selector."""

from itertools import pairwise

from esolangs.generation.projection import essential_inputs, read_at

#: ``s`` reads an input and gives its first argument for a 0.  Arguments are
#: evaluated when forced, so the other one never runs.
HEADER = '^:std::io=z;s:x,y=u(z::next(),x,y);u:"0",x,_=x:"1",_,x=x;'
#: ``q`` reads two inputs.
QUAD = "q:a,b,c,d=s(s(a,b),s(c,d));"
#: ``o`` reads an input the table ignores.
IGNORE = "o:x=s(x,x);"

#: Function names left to the stages and skips.
_NAMES = "abcdefghijklmnprtvwxyABCDEFGHIJKLMNOPQRSTUVWXYZ"


def block_bits(n: int) -> int:
    """Return the inputs a literal spans, at most O(n) bits of it."""
    return min(max(2, n - 3), (32 * n - 1).bit_length())


def _groups(first: int, last: int, gaps: list[int]) -> list[tuple[int, int]]:
    """Cover levels ``first`` to ``last`` by pairs and singles, ``(level, size)``.

    A pair's second level has no ignored input before it.
    """
    groups = []
    level = last
    while level > first:
        size = 2 if level - 2 >= first and not gaps[level - 1] else 1
        level -= size
        groups.append((level, size))
    return groups[::-1]


def _choose(level: int, gaps: list[int], items: list[str]) -> str:
    """Select among two or four items after the ignored inputs before ``level``."""
    name = "s" if len(items) == 2 else "q"
    return "o " * gaps[level] + f"{name}({','.join(items)})"


def _decoder(
    count: int, gaps: list[int], trailing: int, span: int | None = None
) -> tuple[str, str]:
    """Return the rules that halve a literal and print, and the first's name."""
    prefix = count - (block_bits(count) if span is None else span)
    stages = _groups(prefix, count - 2, gaps)
    names = _NAMES[: len(stages) + 1]
    skips = _NAMES[len(names) : len(names) + count - 2 - prefix]
    rules = [f"{skips[0]}:[{'_,' * 8}t..]=t;"] if skips else []
    rules.extend(f"{b}:t={a} {a} t;" for a, b in pairwise(skips))
    for (level, size), name, after in zip(stages, names, names[1:], strict=False):
        far = skips[count - 3 - level]
        items = ["t", f"{far} t"]
        if size == 2:
            near = skips[count - 4 - level]
            items = ["t", f"{near} t", f"{far} t", f"{far} {near} t"]
        rules.append(f"{name}:[t..]={after} {_choose(level, gaps, items)};")
    # Trailing ignored inputs go inside each item, read before the print.
    bits = ["o " * trailing + bit for bit in "abcd"]
    if gaps[-1]:
        bits = [_choose(count - 1, gaps, bits[i : i + 2]) for i in (0, 2)]
    answer = _choose(count - 2, gaps, bits)
    rules.append(f"{names[-1]}:[_,_,_,_,a,b,c,d,..]=z::debug {answer};")
    return "".join(rules), names[0]


#: ``v`` takes the first argument for the bit 0 a node returns.
GIVEN = "v:0,x,_=x:1,_,x=x;"


def packed_size(n: int) -> int:
    """Price the lookup over ``n`` essential inputs, the same for every table."""
    prefix = n - block_bits(n)
    leaves = 1 << prefix
    # A character holds four answers; a literal adds its quotes.  ``q(,,,)``
    # joins four items and ``s(,)`` the last two when the levels are odd.
    heads = (1 << (n - 2)) + 2 * leaves + 6 * ((leaves - 1) // 3) + 4 * (prefix % 2)
    fixed = len(HEADER) + len(QUAD) + len("main:=a ;")
    return fixed + heads + len(_decoder(n, [0] * n, 0)[0])


def packed(table: str, n: int, bits: int | None = None, given: str = "") -> str:
    """Select a literal by the leading inputs, halve it, then spell a nibble.

    A stage forces the text chosen so far, so the inputs are read in order,
    and keeps it or what follows its first half.  ``bits`` (2 up to
    :func:`block_bits`) sets the inputs a literal spans; balance races
    shorter literals, since a literal cannot wrap.  ``given`` is an
    expression for the first input's bit, taken by ``v`` in place of a read.
    """
    kept = essential_inputs(table, n)
    count = len(kept)
    gaps = [b - a - 1 for a, b in pairwise((-1, *kept))]
    table = read_at(table, kept, n)
    if bits is None:
        bits = block_bits(count)
    prefix = count - bits
    width = 1 << bits
    heads = []
    for at in range(0, len(table), width):
        nibbles = (int(table[i : i + 4], 2) for i in range(at, at + width, 4))
        heads.append('"' + "".join(chr(64 + v) for v in nibbles) + '"')
    for level, size in reversed(_groups(0, prefix, gaps)):
        step = 1 << size
        if given and not level:
            heads = [_dispatch(given, heads)]
            continue
        heads = [
            _choose(level, gaps, heads[i : i + step])
            for i in range(0, len(heads), step)
        ]
    rules, first = _decoder(count, gaps, n - 1 - kept[-1], bits)
    return assemble(f"{rules}main:={first} {heads[0]};")


def _dispatch(given: str, items: list[str]) -> str:
    """Select among two or four items, ``given`` choosing the half."""
    if len(items) == 4:
        items = [f"s({items[0]},{items[1]})", f"s({items[2]},{items[3]})"]
    return f"v({given},{items[0]},{items[1]})"


def assemble(rules: str) -> str:
    """Prefix the header and the shared selectors ``rules`` use."""
    parts = [HEADER]
    if "q(" in rules:
        parts.append(QUAD)
    if "o " in rules:
        parts.append(IGNORE)
    return "".join((*parts, rules))
