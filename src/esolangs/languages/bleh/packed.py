"""Bleh lookups: literals of six answers a byte under a lazy selector."""

from itertools import pairwise

from esolangs.generation.projection import essential_inputs, read_at

#: ``s`` reads an input and gives its first argument for a 0.  Arguments are
#: evaluated when forced, so the other one never runs.
HEADER = '^:std::io=z;s:x,y=u(z::next(),x,y);u:"0",x,_=x:"1",_,x=x;'
#: ``o`` reads an input the table ignores.
IGNORE = "o:x=s(x,x);"
#: ``2`` drops the two high bits of every byte.
_JOIN = "2:[_,_,a,b,c,d,e,f,t..]=[a,b,c,d,e,f,2 t]:x=x;"

#: Letters free for function names: the selectors and ``io`` hold the others.
LETTERS = "abcdefghijklmnpqrtvwxyABCDEFGHIJKLMNOPQRSTUVWXYZ"


def block_bits(n: int) -> int:
    """Return the inputs a literal spans, at most O(n) bits of it."""
    return min(max(2, n - 3), (32 * n - 1).bit_length())


def _literal(answers: str) -> str:
    """Spell six answers a character, below two bits that ``2`` drops."""
    rows = (answers[at : at + 6].ljust(6, "0") for at in range(0, len(answers), 6))
    text = "".join(chr(64 + int(row, 2)) for row in rows)
    return '"' + text.replace("\\", "\\\\").replace("\x7f", "?") + '"'


def packed(table: str, n: int, bits: int | None = None) -> str | None:
    """Select a literal by the leading inputs, halve it, then spell four answers.

    A stage forces the text chosen so far, so the inputs are read in order,
    and keeps it or what follows its first half.  ``bits`` (2 up to
    :func:`block_bits`) sets the inputs a literal spans; balance races
    shorter literals, since a literal cannot wrap.  None under four essential
    inputs.
    """
    kept = essential_inputs(table, n)
    count = len(kept)
    if count < 4:
        return None
    gaps = [b - a - 1 for a, b in pairwise((-1, *kept))]
    table = read_at(table, kept, n)
    bits = bits or block_bits(count)

    def choose(level: int, zero: str, one: str) -> str:
        return "o " * gaps[level] + f"s({zero},{one})"

    width = 1 << bits
    heads = [_literal(table[at : at + width]) for at in range(0, len(table), width)]
    for level in reversed(range(count - bits)):
        halves = zip(heads[::2], heads[1::2], strict=True)
        heads = [choose(level, zero, one) for zero, one in halves]

    # A name halves the literal by each input but the last two, and one skips
    # each half: four answers, then twice the last skip.
    stages = range(count - bits, count - 2)
    names = LETTERS[: len(stages) + 1]
    skips = LETTERS[len(names) : len(names) + len(stages)]
    rules = [f"{skips[0]}:[{'_,' * 4}t..]=t;"] if skips else []
    rules.extend(f"{b}:t={a} {a} t;" for a, b in pairwise(skips))
    for level, name, after, skip in zip(
        stages, names[:-1], names[1:], reversed(skips), strict=True
    ):
        rules.append(f"{name}:[t..]={after} {choose(level, 't', f'{skip} t')};")
    # Trailing ignored inputs go inside each item, read before the print.
    a, b, c, d = ("o " * (n - 1 - kept[-1]) + bit for bit in "abcd")
    pairs = choose(count - 1, a, b), choose(count - 1, c, d)
    answer = choose(count - 2, *pairs)
    rules.append(f"{names[-1]}:[a,b,c,d,..]=z::debug {answer};")
    return assemble(f"{_JOIN}{''.join(rules)}main:={names[0]} 2 {heads[0]};")


def assemble(rules: str) -> str:
    """Prefix the header, and ``o`` where ``rules`` use it."""
    return HEADER + IGNORE * ("o " in rules) + rules
