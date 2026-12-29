"""Flipscript Boolean program generator: a shared decision diagram.

Each distinct subtable (the quasi-reduced diagram, ``subtree_ids``) is one
node of two lines, ``num X = input`` then ``jump X*A+B``: the input bit
picks the jump length, landing on the zero or one child's first line.
Nodes are laid out root first, a level at a time, so every child lies below
its parent and every jump runs down.  A constant answer is a run of
``num X = input`` lines ending in its ``output``: a constant child lands as
many lines into the run as inputs remain, so every input is read once.

Four programs race it.  A packed lookup, from five essential inputs, selects a
bank of 512 answers and extracts one bit from a 48-bit numeric word
(:func:`_packed`); smaller tables keep a word a line, read as ``T(Y)``
(:func:`_arrayed`).  Sums of the inputs multiply ``D`` by a power of two an input
and divide the answers by it (:func:`_counted`).  A table few states answer
looks up the next state in a table of numbers (:func:`_walk`).

Lines repeated an input run in a loop between two flips, counted by the lower
one's ``decay`` (:func:`_rolled`).  Raced against all of these, one loop reads
the word array's or packed lookup's inputs, the ``D`` inputs first, its ``D``
line ended by a ``decay`` (:func:`_one_loop`).  Two more loops race last: long
division of the row by a fixed ``M``, the word ``T(R%M)`` and ``D`` 2 to the
quotient (:func:`_long_division`), and, to n=10, a clock ``D = 2^I`` whose
residues name the word and the bit (:func:`_clocked`).

Beyond the direct jump range, a Gray scan tracks exact Boolean match flags and
finds the answer in a forward pass.

Size:
    O(T) characters for the diagram, direct banks or the Gray scan.
    n=4 parity: 109 chars, n=10 random 1847: 669 chars

Decisions:
    The screening probe's tree (zero child down, one child up through a
    flip) cannot share a subtree: its two entry directions fix one parent
    side.  Downward computed jumps let any parent reach a shared node.
    The clock holds powers of two up to 2^1023 exactly, which rests on the
    interpreter's Decision that a num is an IEEE double.
"""

import math
from collections.abc import Iterable, Iterator, Sequence
from itertools import count, pairwise

from esolangs.generation.helpers import _validate_truth_table, subtree_ids
from esolangs.generation.machine import Machine, machine
from esolangs.generation.projection import (
    SignedSum,
    essential_inputs,
    input_weights,
    read_at,
    signed_sums,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

from ._gray import gray_lookup


def _jump(zero: int, one: int) -> str:
    """Return ``jump`` landing ``zero`` lines on for X=0 and ``one`` for X=1."""
    if one > zero:
        return f"jump X*{one - zero}+{zero}"
    return f"jump 0-{zero - one}*X+{zero}"


_EXACT_LINES = 1 << 53


_READ = "num X=input"

# Bit log2(D) of W: of a negative, ``%`` is the remainder negated.
_ANSWER = "output(0-W%D+W/D%2)"

# The last flip is met once a pass, and a line met on the way back is guarded.
_TOP = "up flip(0<1)"


def _bottom(times: int) -> str:
    """Return the line under ``_TOP`` that turns back all but the last pass."""
    return f"down decay({times - 1}) flip(0<1)"


def _rolled(lines: list[str]) -> list[str]:
    """Return straight-line code with repeated runs looped where that is shorter.

    A loop is about 40 characters and 5 a line, however many times it runs.
    """
    out: list[str] = []
    at = 0
    while at < len(lines):
        best, saved, end = [lines[at]], 0, at + 1
        for period in range(1, 4):
            body = lines[at : at + period]
            times = 1
            while lines[at + times * period : at + (times + 1) * period] == body:
                times += 1
            if times == 1:
                continue
            loop = [_TOP, *(f"down {line}" for line in body), _bottom(times)]
            gain = times * _length(body) - _length(loop)
            if gain > saved:
                best, saved, end = loop, gain, at + times * period
        out += best
        at = end
    return out


def _length(lines: list[str]) -> int:
    return sum(len(line) + 1 for line in lines)


def _diagram(truth_table: str, n: int) -> str | None:
    """Emit shared nodes in first-encounter order at each input.

    A constant answer is a run of the reads it skips, then its ``output``.
    """
    ids = subtree_ids(truth_table)
    # Diagram nodes in layout order: their depth and children.
    nodes: list[tuple[int, int, int]] = []
    entry: dict[int, int] = {}
    # Reads each constant answer's run must still supply, at most.
    owed = {key: n for key in ids[0] if key < 2}
    for depth in range(n):
        below = ids[depth + 1]
        for block, key in enumerate(ids[depth]):
            if key >= 2 and key not in entry:
                entry[key] = 1 + 2 * len(nodes)
                zero, one = below[2 * block], below[2 * block + 1]
                nodes.append((depth, zero, one))
                for child in (zero, one):
                    if child < 2:
                        owed[child] = max(owed.get(child, 0), n - depth - 1)
    run = {}  # constant -> its run's first line
    line = 1 + 2 * len(nodes)
    for key in sorted(owed):
        run[key] = line
        # The first run ends in an output and a stop.
        line += owed[key] + 2

    if nodes and line > _EXACT_LINES:
        return None

    def land(child: int, depth: int) -> int:
        if child >= 2:
            return entry[child]
        return run[child] + owed[child] - (n - depth - 1)

    lines = ["start(0)"]
    for ind, (depth, zero, one) in enumerate(nodes):
        at = 2 + 2 * ind
        lines += [_READ, _jump(land(zero, depth) - at, land(one, depth) - at)]
    for key in sorted(owed):
        reads = [_READ] * owed[key]
        # A jump lands among the reads, so only a constant table may loop them.
        lines += [*(reads if nodes else _rolled(reads)), f'output("{key}")', "stop"]
    # Below the last output the program ends by itself.
    return "\n".join(lines[:-1])


# H, J, Y, R, D, N, M, W and X already have roles in the decoder.
_FLAGS = "ABCEFGIKLO"
_BANK_BITS = 9
_MAX_HIGH_BITS = 48


def _word_line(bank: str) -> str:
    """Telescope adjacent word differences after the selected word index.

    Math runs left to right: a flag multiplies every term before it, and the
    later half are 0 or -1.
    """
    words = [int(bank[i : i + 48][::-1], 2) for i in range(0, len(bank), 48)]
    last = len(words) - 1
    terms = []
    for at, (left, right) in enumerate(pairwise(words)):
        sign = (-1) ** (last - max(at, last // 2))
        terms.append(f"{(left - right) * sign:+d}*{_FLAGS[at]}")
    expr = "".join([*terms, f"+{words[-1]}"]).removeprefix("+")
    return "num W=" + ("0" if expr.startswith("-") else "") + expr


# The quadratic is 65536 to the R.
_SPREAD = ["num R=Y%3", "num D=R*2147418112.5-2147352577.5*R+1*D"]


def _reads(
    n: int, kept: Sequence[int], names: str, *, one_loop: bool = False
) -> list[str]:
    """Read every input into the kept inputs' names; ``D`` becomes 2 to its bits."""
    if one_loop:
        return _one_loop_reads(n, kept, names)
    # Each name's inputs, an ignored one after the last name read before it.
    parts: dict[str, list[str]] = {name: [] for name in names}
    name = names[0]
    for position in range(n):
        if position not in kept:
            parts[name].append(_READ)
            continue
        name, names = names[0], names[1:]
        step = "num D=D*X+D*D" if name == "D" else f"num {name}={name}*2+X"
        parts[name] += [_READ, step]
    lines = ["start(0)"]
    for name, steps in parts.items():
        lines += [f"num {name}={int(name == 'D')}", *_rolled(steps)]
    return lines


def _one_loop_reads(n: int, kept: Sequence[int], names: str) -> list[str]:
    """Read every input, the kept ones in one loop: the ``D`` inputs first.

    The ``D`` line is met only on its first passes, as ``decay`` counts them;
    the index line keeps the last inputs, so the ``D`` bits shift out, and so
    do inputs ignored between them.  On the way up ``jump`` lands on the top
    flip, so the body lines are met only going down and neither is guarded.
    Inputs ignored before or after the loop are read on lines of their own.
    """
    index = names[0]
    low = names.count("D")
    assert index != "D"
    assert _splits(kept, low)
    body = [
        f"decay({low}) num D=D*X+D*D",
        f"num {index}={index}*2+X%{1 << (len(kept) - low)}",
    ]
    return _looped(n, kept, [f"num {index}=0", "num D=1"], body, "up flip(0<1)")


def _looped(
    n: int, kept: Sequence[int], init: list[str], body: list[str], top: str
) -> list[str]:
    """Read every input, the unbroken run ``kept`` in one loop under ``top``.

    ``up jump`` lands on ``top``, which turns the pass down again; the lower
    flip's ``decay`` counts the passes.
    """
    first, last = kept[0], kept[-1]
    return [
        "start(0)",
        *init,
        *[_READ] * first,
        top,
        _READ,
        *body,
        f"up jump {len(body) + 2}",
        f"decay({last - first}) flip(0<1)",
        *[_READ] * (n - 1 - last),
    ]


def _splits(kept: Sequence[int], low: int) -> bool:
    """Whether the first ``low`` kept inputs and the rest each run unbroken."""
    head, tail = kept[:low], kept[low:]
    return all(b - a == 1 for part in (head, tail) for a, b in pairwise(part))


def _setup(n: int, kept: Sequence[int], *, one_loop: bool = False) -> list[str]:
    """Read every physical bit, then decode one bank using exact binary64 integers."""
    r = len(kept)
    g = min(r, _BANK_BITS)
    high = r - g
    names = ("H" if high else "Y") * (r - 4) + "D" * 4
    lines = _reads(n, kept, names, one_loop=one_loop)
    last = ((1 << g) - 1) // 48
    if high:
        lines += ["num Y=H%32", "num H=H-Y/32"]
    lines += _SPREAD
    if last:
        # N is less the word's index.
        lines.append("num N=R-Y/3")
    if last > 1:
        lines.append(f"num M=0-{last}-N")
    # M is less what the index is short of the last.  Of -x, ``x%c-x/c`` is
    # x // c: 1 from c on, as x stays under 2c.
    for at in range(last):
        low = at < last // 2
        sign, by, end = ("M", last - at, "") if low else ("N", at + 1, "-1")
        lines.append(f"num {_FLAGS[at]}={sign}%{by}-{sign}/{by}{end}")
    if high:
        # Empty lines make both distances even, exact even when H+1 = 2**53.
        lines.append(f"num J={1 << high}-H*2")
    return lines


def _banks(table: str, g: int, high: int) -> Iterator[str]:
    """Lay out the word lines between the entry and return jumps."""
    bank_size = 1 << g
    if high:
        yield "jump H+1*2"
        yield ""
    for offset in range(0, len(table), bank_size):
        yield _word_line(table[offset : offset + bank_size])
        if high:
            yield "jump J"
    if high:
        yield ""


def _packed(table: str, n: int, kept: list[int], *, one_loop: bool = False) -> str:
    g = min(len(kept), _BANK_BITS)
    lines = _setup(n, kept, one_loop=one_loop)
    lines.extend(_banks(table, g, len(kept) - g))
    lines.append(_ANSWER)
    return "\n".join(lines)


def _arrayed(
    table: str,
    n: int,
    kept: Sequence[int],
    low: int,
    *,
    spread: bool,
    one_loop: bool = False,
) -> str:
    """Return the lookup with a word a line, ``num T(k)=word``, read as ``T(Y)``.

    The last ``low`` kept inputs build D; with ``spread`` a word holds three
    times the answers and ``R`` shifts D, the word's index ``(Y-R)/3``.
    """
    r = len(kept)
    lines = _reads(n, kept, "Y" * (r - low) + "D" * low, one_loop=one_loop)
    if spread:
        lines += _SPREAD
    width = (3 if spread else 1) << low
    words = [int(table[i : i + width][::-1], 2) for i in range(0, len(table), width)]
    if len(words) == 1:
        return "\n".join([*lines, _ANSWER.replace("W", str(words[0]))])
    lines += _word_lines(enumerate(words))
    index = "T(Y-R/3)" if spread else "T(Y)"
    return "\n".join([*lines, _ANSWER.replace("W", index)])


def _word_lines(words: Iterable[tuple[int, int]]) -> list[str]:
    """Return ``num T(k)=word`` lines; a repeat names its first line if shorter."""
    lines = []
    first: dict[int, int] = {}
    for k, word in words:
        at = first.setdefault(word, k)
        text = str(word) if at == k else min(str(word), f"T({at})", key=len)
        lines.append(f"num T({k})={text}")
    return lines


def _counted(truth_table: str, n: int) -> str | None:
    """Return the program dividing the answers by sum by two to the sum.

    Math runs left to right, so ``D*X+D`` is ``D(X+1)``.  The answers are one
    exact integer up to 53 of them.
    """
    kept = essential_inputs(truth_table, n)
    if not kept:
        return None
    summed = signed_sums(input_weights(truth_table, n, essential=kept))
    programs = [_divided(lookup) for lookup in summed if len(lookup.outputs) <= 53]
    return min(programs, key=len, default=None)


def _divided(lookup: SignedSum) -> str:
    """Divide the answers by two to the sum, which starts at ``-low``."""
    weights, low, counts = lookup
    lines = []
    for weight in weights:
        lines.append(_READ)
        if weight:
            # A set input multiplies D by 2**weight: exact in binary below 1 too.
            gain = abs(2.0**weight - 1)
            scale = "" if gain == 1 else f"*{gain:.17g}"
            lines.append(f"num D={'0-' if weight < 0 else ''}D*X{scale}+D")
    word = str(int(counts[::-1], 2))
    ends = min([f"num W={word}", _ANSWER], [_ANSWER.replace("W", word)], key=_length)
    return "\n".join(["start(0)", f"num D={1 << -low}", *_rolled(lines), *ends])


def _walk(found: Machine, n: int) -> str:
    """Return the walk over the inputs in order, a state in ``S``.

    ``T(S+X)`` is the next state, so states stand two apart, and ``S/2`` is odd
    where the state answers 1.
    """
    pools = {bit: count(2 * bit, 4) for bit in (0, 1)}
    code = [next(pools[bool(answer)]) for answer in found.answers]
    moves = [
        f"num T({code[state] + bit})={code[to]}"
        for bit, half in enumerate(found.moves)
        for state, to in enumerate(half)
        if to is not None
    ]
    steps = _rolled([_READ, "num S=T(S+X)"] * n)
    start = f"num S={code[found.start]}"
    return "\n".join(["start(0)", *moves, start, *steps, "output(S%4/2)"])


def _first_inputs_last(table: str, n: int, low: int) -> str:
    """Return ``table`` with its first ``low`` inputs moved last, read into ``D``."""
    high = n - low
    mask = (1 << low) - 1
    return "".join(table[(row & mask) << high | row >> low] for row in range(1 << n))


def _one_loop(truth_table: str, n: int) -> str | None:
    """Return the shortest lookup whose one loop reads the index's inputs.

    The same fixed widths as the word array, and the packed lookup, with every
    input in the index or only those the table reads, where the first ``low``
    of them and the rest each run unbroken.  The ``D`` inputs are read first,
    so the table is permuted to put them last.
    """
    if n > _BANK_BITS + _MAX_HIGH_BITS:
        return None
    programs: list[str | None] = []
    kept = essential_inputs(truth_table, n)
    every = list(range(n))
    for chosen in [every] if kept == every else [every, kept]:
        r = len(chosen)
        table = read_at(truth_table, chosen, n)
        programs += [
            _arrayed(
                _first_inputs_last(table, r, low),
                n,
                chosen,
                low,
                spread=spread,
                one_loop=True,
            )
            for low, spread in ((3, False), (4, False), (5, False), (4, True))
            if low + 2 * spread <= r and r - low >= 1 and _splits(chosen, low)
        ]
        if r >= 5 and _splits(chosen, 4):
            moved = _first_inputs_last(table, r, 4)
            programs.append(_packed(moved, n, chosen, one_loop=True))
    return min(filter(None, programs), key=len, default=None)


def _index_sets(truth_table: str, n: int) -> list[list[int]]:
    """Every input, then the inputs the table reads if they run unbroken."""
    kept = essential_inputs(truth_table, n)
    sets = [list(range(n))]
    if kept and kept != sets[0] and all(b - a == 1 for a, b in pairwise(kept)):
        sets.append(kept)
    return sets


# Bit q of word k answers row q*M+k: a 52-bit word, or 53.
_QUOTIENT_BITS = (52, 53)


def _long_division(truth_table: str, n: int) -> str | None:
    """Return the shortest lookup dividing the row by ``M`` as the loop reads it.

    ``R`` is the partial remainder, left unreduced below ``2M``, and ``D`` is
    2 to the quotient so far: the quotient bit ``(R - R%M)/M``, with
    ``0-R%M+R`` the left-to-right floor, doubles D's exponent and adds to it.
    Word ``R%M`` holds the rows of its remainder, a bit a quotient, under 2^53.
    The clock's unguarded top flip, here ``R`` starting at ``2M`` under
    ``flip(R<2M)``, is one character longer once ``2M`` has three digits
    (n=12 to 14 prime), so the top flip stays guarded.
    """
    programs = []
    for chosen in _index_sets(truth_table, n):
        r = len(chosen)
        if r > _BANK_BITS + _MAX_HIGH_BITS:
            continue
        table = read_at(truth_table, chosen, n)
        for width in _QUOTIENT_BITS:
            m = -(-(1 << r) // width)
            if m < 2:
                continue
            words = [(k, int(table[k::m][::-1], 2)) for k in range(m)]
            body = [f"num R=R%{m}*2+X", f"num D=0-R%{m}+R/{m}*D+D*D"]
            init = ["num R=0", "num D=1"]
            lines = _looped(n, chosen, init, body, "up flip(0<1)")
            word = f"T(R%{m})"
            lines += [*_word_lines(words), _ANSWER.replace("W", word)]
            programs.append("\n".join(lines))
    return min(programs, key=len, default=None)


# (q, N) with ord_N(2) = q: ``D%N`` names one of q words.  A fixed list,
# hand-picked by round 27's helpers (notes/size-round-27/flipscript); 25 and
# 41 both have order 20, and the names they give differ in length.
_CLOCKS = ((3, 7), (5, 31), (6, 9), (10, 11), (20, 25), (20, 41))
# The loop starts D at 2^s, which rotates the rows among words and bits.
_CLOCK_STARTS = 4
# The largest exponent of a finite binary64 power of two.
_MAX_EXPONENT = 1023
_CLOCK_INPUTS = 10


def _clocked(truth_table: str, n: int) -> str | None:
    """Return the shortest lookup naming its word and bit by two residues of ``D``.

    The loop makes ``D = 2^I``, ``I = s*2^r + Y`` for the row ``Y``.  Word
    ``D%N = 2^(I mod q) mod N`` holds bit ``I mod p`` of ``E = D%(2^p-1) =
    2^(I mod p)``; with gcd(p, q) = 1 and pq >= 2^r the pair names every row
    once.  Exactness rests on the interpreter's Decision that a num is an
    IEEE double: D is a power of 2 and every product ``(D*X+D)*D`` a power of
    2 no larger than the last, all within the exponent range (``I <=
    _MAX_EXPONENT``), so exact;
    ``%`` is ``fmod``, exact in IEEE 754 for any operands, and ``2^p-1`` with
    ``p <= 53`` and the words under ``2^p`` are exact integers.  So only
    r <= 10 retained inputs fit.  From ``s >= 1`` the top flip is unguarded:
    D starts at 2^s and is at least 2^(2s) after a pass.
    """
    # Offered to n=10 only, where every row of every program was checked.
    if n > _CLOCK_INPUTS:
        return None
    programs = []
    for chosen in _index_sets(truth_table, n):
        rows = 1 << len(chosen)
        table = read_at(truth_table, chosen, n)
        for q, name in _CLOCKS:
            low = -(-rows // q)
            p = next((p for p in range(low, 54) if math.gcd(p, q) == 1), None)
            if p is None or q > rows:
                continue
            for s in range(_CLOCK_STARTS):
                if s * rows + rows - 1 > _MAX_EXPONENT:
                    continue
                words: dict[int, int] = {}
                for y in range(rows):
                    i = s * rows + y
                    at = pow(2, i % q, name)
                    words[at] = words.get(at, 0) | int(table[y]) << i % p
                top = f"flip(D>{1 << s})" if s else "up flip(0<1)"
                lines = _looped(n, chosen, [f"num D={1 << s}"], ["num D=D*X+D*D"], top)
                lines += [
                    f"num E=D%{(1 << p) - 1}",
                    *_word_lines(sorted(words.items())),
                ]
                word = f"T(D%{name})"
                lines.append(f"output(0-{word}%E+{word}/E%2)")
                programs.append("\n".join(lines))
    return min(programs, key=len, default=None)


# Race the one-loop reads, then long division and the clock, against the
# shipped routes; ties keep the earlier.
_ONE_LOOP = True
_DIVIDED = True
_CLOCKED = True


def flipscript(truth_table: str) -> str:
    """Build a program consuming every input line and printing the selected bit."""
    n = _validate_truth_table(truth_table)
    best = _shipped(truth_table, n)
    looped = _one_loop(truth_table, n) if _ONE_LOOP else None
    if looped is not None and len(looped) < len(best):
        best = looped
    raced = [
        _long_division(truth_table, n) if _DIVIDED else None,
        _clocked(truth_table, n) if _CLOCKED else None,
    ]
    new = min(filter(None, raced), key=len, default=None)
    return best if new is None or len(new) >= len(best) else new


def _shipped(truth_table: str, n: int) -> str:
    """Return the shortest program of the routes before the one-loop reads."""
    programs = [_diagram(truth_table, n), _counted(truth_table, n)]
    if (found := machine(truth_table)) is not None:
        programs.append(_walk(found, n))
    kept = essential_inputs(truth_table, n)
    # The decoder needs four divisor bits and a word-selector bit.
    if 5 <= len(kept) <= _BANK_BITS + _MAX_HIGH_BITS:
        programs.append(_packed(read_at(truth_table, kept, n), n, kept))
    # A fixed list of word widths: 8, 16 and 32 answers, or 48 spread.
    # Every input read into the index can be shorter: its words may repeat.
    for chosen in (kept, list(range(n))):
        for low, spread in ((3, False), (4, False), (5, False), (4, True)):
            if low + 2 * spread <= len(chosen) <= _BANK_BITS + _MAX_HIGH_BITS:
                table = read_at(truth_table, chosen, n)
                programs.append(_arrayed(table, n, chosen, low, spread=spread))
    shortest = min(filter(None, programs), key=len, default=None)
    # Each scanned row costs at least three lines.
    if len(kept) <= _BANK_BITS + _MAX_HIGH_BITS or (
        shortest is not None and len(shortest) <= 30 * (1 << len(kept))
    ):
        assert shortest is not None
        return shortest
    scanned = gray_lookup(read_at(truth_table, kept, n), n, kept)
    return min(filter(None, (shortest, scanned)), key=len)


def flipscript_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return flipscript(request.table)
