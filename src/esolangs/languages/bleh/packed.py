"""Bleh lookups: literals of six or seven answers a character under a lazy selector.

:func:`packed` halves a literal by a rule an input; :func:`looped` by one loop.
"""

from itertools import pairwise

from esolangs.generation.projection import essential_inputs, read_at

#: ``s`` reads an input and gives its first argument for a 0.  Arguments are
#: evaluated when forced, so the other one never runs.
HEADER = '^:std::io=z;s:x,y=u(z::next(),x,y);u:"0",x,_=x:"1",_,x=x;'
#: ``o`` reads an input the table ignores.
IGNORE = "o:x=s(x,x);"
#: ``2`` drops the two high bits of every byte.
_JOIN = "2:[_,_,a,b,c,d,e,f,t..]=[a,b,c,d,e,f,2 t]:x=x;"
#: For seven answers ``2`` drops a byte starting 11, the lead byte of U+00C0
#: to U+00FF, and keeps each other byte's first bit and last six.
_JOIN_SEVEN = (
    "2:[1,1,_,_,_,_,_,_,t..]=2 t:[x,_,a,b,c,d,e,f,t..]=[x,a,b,c,d,e,f,2 t]:x=x;"
)

#: Letters free for function names: the selectors and ``io`` hold the others.
LETTERS = "abcdefghijklmnpqrtvwxyABCDEFGHIJKLMNOPQRSTUVWXYZ"


def block_bits(n: int) -> int:
    """Return the inputs a literal spans, at most O(n) bits of it."""
    return min(max(2, n - 3), (32 * n - 1).bit_length())


def _literal(answers: str, per: int) -> str:
    """Spell ``per`` answers a character, six as ``@`` to DEL, seven up to ``ÿ``.

    A seventh answer of 1 moves the character from ASCII to U+00C0 and on,
    whose UTF-8 is ``11000011 10abcdef``.
    """
    rows = (
        answers[at : at + per].ljust(per, "0") for at in range(0, len(answers), per)
    )
    values = (int(row, 2) for row in rows)
    text = "".join(chr(value + 64 + (value & 64)) for value in values)
    return '"' + text.replace("\\", "\\\\").replace("\x7f", "?") + '"'


def packed(table: str, n: int, bits: int | None = None, per: int = 6) -> str | None:
    """Select a literal by the leading inputs, halve it, then spell four answers.

    A stage forces the text chosen so far, so the inputs are read in order,
    and keeps it or what follows its first half.  ``bits`` (2 up to
    :func:`block_bits`) sets the inputs a literal spans; balance races
    shorter literals, since a literal cannot wrap.  ``per`` (6 or 7) sets the
    answers a character.  None under four essential inputs.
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
    heads = [
        _literal(table[at : at + width], per) for at in range(0, len(table), width)
    ]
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
    join = _JOIN_SEVEN if per == 7 else _JOIN
    return assemble(f"{join}{''.join(rules)}main:={names[0]} 2 {heads[0]};")


#: One pass forces ``t``, the text so far, so the inputs are read in order;
#: ``s`` keeps it or ``d`` drops one bit of it a bit of ``w`` (half of it,
#: built once by ``h``); then ``h`` halves ``w``.  When ``w`` is empty the
#: first bit of ``t`` is the answer.
_LOOP = (
    "d:[_,t..],[_,w..]=d(t,w):t,_=t;"
    "h:[_,a,w..]=[a,h w]:_=[];"
    "a:t=b(t,h {pad});"
    "b:[t..],w[_,..]=b(s(t,d(t,w)),h w):[a,..],_=z::debug {tail}a;"
)


def looped(table: str, n: int, per: int = 6) -> str | None:
    """Select a literal by the leading inputs, then halve it in one loop.

    :func:`packed` writes a rule an input the literal spans and a four-answer
    selector; here one rule reads every one of them.  The decoded literal is
    ``per`` bits a character, so the bits past the table's are dropped first.
    None under four essential inputs, or where the table ignores an input
    inside the literal's span.
    """
    kept = essential_inputs(table, n)
    count = len(kept)
    if count < 4:
        return None
    gaps = [b - a - 1 for a, b in pairwise((-1, *kept))]
    table = read_at(table, kept, n)
    bits = block_bits(count)
    if any(gaps[count - bits :]):
        return None

    def choose(level: int, zero: str, one: str) -> str:
        return "o " * gaps[level] + f"s({zero},{one})"

    width = 1 << bits
    heads = [
        _literal(table[at : at + width], per) for at in range(0, len(table), width)
    ]
    for level in reversed(range(count - bits)):
        halves = zip(heads[::2], heads[1::2], strict=True)
        heads = [choose(level, zero, one) for zero, one in halves]
    excess = -width % per
    pad = f"d(t,{'1' * excess})" if excess else "t"
    loop = _LOOP.format(tail="o " * (n - 1 - kept[-1]), pad=pad)
    join = _JOIN_SEVEN if per == 7 else _JOIN
    return assemble(f"{join}{loop}main:=a 2 {heads[0]};")


def assemble(rules: str) -> str:
    """Prefix the header, and ``o`` where ``rules`` use it."""
    return HEADER + IGNORE * ("o " in rules) + rules
