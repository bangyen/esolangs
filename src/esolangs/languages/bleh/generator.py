"""Bleh Boolean program generator: a decision diagram under a lazy selector.

``s`` reads an input and returns one of its two arguments.  Arguments are
evaluated when forced, so a node of the reduced diagram is the expression
``s(zero,one)`` and only the chosen half runs; ``q`` reads two inputs and
``o`` one the table ignores.  Nodes reached more than once are functions
where that is shorter.  Every input is read once and in order, and a
character other than ``0`` or ``1``, or EOF, stops the run.  For AND:

    ^:std::io=z;s:x,y=u(z::next(),x,y);u:"0",x,_=x:"1",_,x=x;
    main:=z::debug s(s(0,0),s(0,1));

From four inputs literals of four answers a byte, nested in the same
selectors, race the diagram (:func:`packed`).  Where two inputs
interchange, one literal of answers by class count races both
(:func:`_counted`): majority at n=12 605 -> 121 chars.
Where the leading inputs leave only two tables, one diagram's bit stands for
the first read of another (:func:`_split`).  A table that few states
answer (:mod:`esolangs.generation.machine`) passes a state through one
transition an input (:func:`_walk`; n=12 two adjacent ones: 144 chars against
356).  Two numbers' bits go in step, the first one's held in a bitstring
(:func:`_walk_halves`): a < b on six bits each, 1,384 -> 228 chars.

Size:
    O(T) text: the packed lookup caps the diagram;
    n=8 constant zero: 97 chars; n=4 parity: 97 chars, n=10 random 1847: 567 chars.
"""

from collections import Counter
from collections.abc import Sequence
from string import ascii_letters

from esolangs.generation.decision import decision_layers
from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.machine import Machine, halves_machine, machine, pairs
from esolangs.generation.projection import (
    SignedSum,
    WeightedLookup,
    essential_inputs,
    input_weights,
    signed_sums,
    split_tables,
)
from esolangs.generation.reflow import balance_program
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.wrap import balance_score
from esolangs.languages.bleh.packed import (
    GIVEN,
    HEADER,
    IGNORE,
    QUAD,
    assemble,
    block_bits,
    packed,
)
from esolangs.runtime._program import Program


def _constant(n: int, bit: str) -> str:
    """Force all inputs in one short-call block, then print the fixed bit."""
    # The flat block avoids retaining a continuation per remaining read.
    header = '^:std::io=a;2:=3 a::next();3:"0"="0":"1"="1";'
    return f'{header}main:={{{"2();" * n}a::print"{bit}"}};'


def _codes(answers: Sequence[bool | None]) -> list[str]:
    """Return a short bitstring a state, ending in its answer."""
    held = [0, 0]
    codes = []
    for answer in map(bool, answers):
        held[answer] += 1
        codes.append(f"{held[answer]:b}"[1:] + "01"[answer])
    return codes


def _walk(found: Machine, n: int) -> str:
    """Return the program passing a state through one transition an input.

    A state is a short bitstring ending in its answer.  Matching the state
    forces the reads before it, and matching the bit, ``[..]`` where both go
    one way, forces its own.
    """
    codes = _codes(found.answers)
    branches = []
    for state, (zero, one) in enumerate(zip(*found.moves, strict=True)):
        if zero == one or None in (zero, one):
            to = zero if one is None else one
            if to is not None:
                branches.append(f":{codes[state]},[..]={codes[to]}")
        else:
            assert zero is not None
            assert one is not None
            branches.append(f':{codes[state]},"0"={codes[zero]}')
            branches.append(f':{codes[state]},"1"={codes[one]}')
    call = codes[found.start]
    call = "r(" * n + call + ")" * n
    return (
        f"^:std::io=z;t{''.join(branches)};r:s=t(s,z::next());"
        f"w:[..,a]=a;main:=z::debug w({call});"
    )


def _walk_halves(found: Machine, n: int) -> str:
    """Return :func:`_walk` over two halves in step, the first one read whole.

    ``r`` takes the last bit of each character held and leaves the rest to the
    next round.  The transitions nest, so matching the last forces the first.
    """
    paired = pairs(found)
    codes = _codes(paired.answers)
    branches = ""
    for state, code in enumerate(codes):
        to = [[codes[half[state]] for half in first] for first in paired.moves]
        held = (("_", to[0]),) if to[0] == to[1] else (("0", to[0]), ("1", to[1]))
        for bit, (low, high) in held:
            if low == high:
                branches += f":{code},{bit},[..]={low}"
            else:
                branches += f':{code},{bit},"0"={low}:{code},{bit},"1"={high}'
    reads = ",".join(["z::next()"] * (n // 2))
    return (
        f"^:std::io=z;t{branches};w:[..,a]=a;"
        "r:s,[_,_,_,_,_,_,_,a,b..]=r(t(s,a,z::next()),b):s,_=z::debug w s;"
        f"main:=r({codes[0]},[{reads}]);"
    )


def bleh(truth_table: str) -> str:
    """Build a Bleh program printing ``truth_table[row]`` for the inputs."""
    n = _validate_truth_table(truth_table)
    if truth_table.count(truth_table[0]) == len(truth_table):
        return _constant(n, truth_table[0])
    plans = [
        _Diagram(truth_table, quads, skips) for quads in (0, 1) for skips in (0, 1)
    ]
    diagram = min(plans, key=lambda plan: plan.size)
    best = diagram.emit()
    if n >= 4:
        lookup = packed(truth_table, n)
        if len(lookup) < diagram.size:
            best = lookup
    counted = _counted(truth_table, n)
    if counted is not None and len(counted) < len(best):
        best = counted
    split = [
        _split(bit, rest, n - m + 1) for m, bit, rest in split_tables(truth_table, n)
    ]
    if (found := machine(truth_table)) is not None:
        split.append(_walk(found, n))
    if (found := halves_machine(truth_table, n)) is not None:
        split.append(_walk_halves(found, n))
    return min([best, *split], key=len)


#: Where one diagram's names start when another program holds the short ones.
_APART = 26


def _split(bit: str, rest: str, k: int) -> str:
    """Return the program dispatching on ``bit``'s answer and then ``rest``.

    ``bit``'s diagram is forced before either of ``rest``'s halves, so the
    inputs are still read in order.
    """
    first = min(
        (_Diagram(bit, quads, 0, start=_APART) for quads in (0, 1)),
        key=lambda plan: plan.size,
    )
    given = first.reference()
    shared = first.rules()
    programs = []
    for quads, skips in ((0, 0), (0, 1), (1, 0), (1, 1)):
        second = _Diagram(rest, quads, skips)
        rules = second.rules()
        main = f"main:=z::debug {second.dispatch(given)};"
        programs.append(assemble(GIVEN + main + shared + rules))
    if k >= 4 and block_bits(len(essential_inputs(rest, k))) < len(
        essential_inputs(rest, k)
    ):
        lookup = packed(rest, k, given=given)
        programs.append(lookup.replace("main:=", GIVEN + shared + "main:=", 1))
    return min(programs, key=len)


def _counted(truth_table: str, n: int) -> str | None:
    """Drop one answer from a bitstring for each set input of a class, or None.

    The literal is :func:`counted_lookup`'s table.  A reader passes it on a
    ``0`` and on a ``1`` matches off its input's weight in bits, a reader and
    a dropper a weight; an ignored input is read in a block.  ``h`` takes
    the first bit left.  A call forces its read before its argument, so the
    leftmost reader takes the first input.
    """
    summed = signed_sums(WeightedLookup(*input_weights(truth_table, n)))
    programs = [program for s in summed if (program := _summed(s)) is not None]
    return min(programs, key=len, default=None)


def _summed(counted: SignedSum) -> str | None:
    """Drop a weight in answers for each set input, or clear at a negative one."""
    letters = "abcdefgijklmnpqrstuvwxy"
    if 2 * len(set(counted.weights)) > len(letters):
        # Two rule names a weight; a narrow table at n=14 has more classes.
        return None
    names = iter(letters)
    rules = ["^:std::io=z;"]
    reader = {}
    for weight in sorted(set(counted.weights)):
        if weight == 0:
            reader[0] = "o"
            rules.append("o:x={z::next();x};")
            continue
        reader[weight], dropper = next(names), next(names)
        keep, drop = "01" if weight > 0 else "10"
        rules.append(
            f"{reader[weight]}:x={dropper}(z::next(),x);"
            f'{dropper}:"{keep}",x=x:"{drop}",[{"_," * abs(weight)}r..]=r;'
        )
    reads = " ".join(reader[weight] for weight in counted.weights)
    rules.append(f"h:[b,..]=b;main:=z::debug h {reads} {counted.outputs};")
    return "".join(rules)


#: Letters free for node names: the selectors and ``io`` hold the others.
_LETTERS = "".join(c for c in ascii_letters if c not in "oqsuz")


def _name(index: int) -> str:
    """Return the ``index``-th shortest function name, from 0."""
    letters = []
    index += 1
    while index:
        index, digit = divmod(index - 1, len(_LETTERS))
        letters.append(_LETTERS[digit])
    name = "".join(reversed(letters))
    return "mai0" if name == "main" else name


class _Diagram:
    """Nested selectors over the reduced diagram, priced before emission.

    ``quads`` spells two levels by ``q`` and ``skips`` an ignored input by
    ``o``; each is worth its definition only on some tables.
    """

    def __init__(self, table: str, quads: int, skips: int, *, start: int = 0) -> None:
        layers = decision_layers(table)
        self.kids, self.root = layers.children, (0, layers.root)
        self.quads, self.skips = quads, skips
        uses = Counter({self.root: 1})
        for level, layer in enumerate(self.kids):
            for lo, hi in layer.values():
                uses[level + 1, lo] += 1
                if lo != hi or not skips:
                    uses[level + 1, hi] += 1
        self.names: dict[tuple[int, int], str] = {}
        #: Nodes spelled ``q`` over their four grandchildren.
        self.fused: set[tuple[int, int]] = set()
        # Length of a reference to each node.
        refs: dict[tuple[int, int], int] = dict.fromkeys(
            ((len(self.kids), leaf) for leaf in (0, 1)), 1
        )
        self.size = len(HEADER) + len("main:=z::debug ;")
        for level in reversed(range(len(self.kids))):
            for node, (lo, hi) in self.kids[level].items():
                key = level, node
                zero, one = refs[level + 1, lo], refs[level + 1, hi]
                if lo == hi and skips:
                    size = 2 + zero
                else:
                    size = 4 + zero + one
                    if self._can_fuse(level, lo, hi):
                        below = self.kids[level + 1]
                        parts = (*below[lo], *below[hi])
                        fused = 6 + sum(refs[level + 2, part] for part in parts)
                        if fused < size:
                            self.fused.add(key)
                            size = fused
                refs[key] = size
                count, name = uses[key], _name(start + len(self.names))
                named = count * (len(name) + 2) + len(name) + 3 + size
                if named < count * size:
                    self.names[key] = name
                    refs[key] = len(name) + 2
                    self.size += len(name) + 3 + size
        self.size += refs[self.root]
        self.size += len(QUAD) * quads + len(IGNORE) * skips

    def _can_fuse(self, level: int, lo: int, hi: int) -> bool:
        """Return whether both halves are unnamed selectors to fuse."""
        if not self.quads or lo == hi or level + 1 == len(self.kids):
            return False
        return all(
            (level + 1, half) not in self.names
            and len(set(self.kids[level + 1][half])) == 2
            for half in (lo, hi)
        )

    def _text(self, level: int, node: int) -> str:
        lo, hi = self.kids[level][node]
        below = level + 1
        if lo == hi and self.skips:
            return "o " + self._ref(below, lo)
        if (level, node) in self.fused:
            parts = [*self.kids[below][lo], *self.kids[below][hi]]
            return f"q({','.join(self._ref(level + 2, part) for part in parts)})"
        return f"s({self._ref(below, lo)},{self._ref(below, hi)})"

    def _ref(self, level: int, node: int) -> str:
        if level == len(self.kids):
            return str(node)
        name = self.names.get((level, node))
        return f"{name}()" if name else self._text(level, node)

    def reference(self) -> str:
        """Return the expression for the whole diagram."""
        return self._ref(*self.root)

    def rules(self) -> str:
        """Return the named nodes' definitions."""
        named = self.names.items()
        return "".join(f"{name}:={self._text(*key)};" for key, name in named)

    def dispatch(self, given: str) -> str:
        """Return the root with ``given`` in place of the first input's read."""
        lo, hi = self.kids[0][self.root[1]]
        return f"v({given},{self._ref(1, lo)},{self._ref(1, hi)})"

    def emit(self) -> str:
        """Return the program; one unused selector definition may drop out."""
        return assemble(f"main:=z::debug {self.reference()};{self.rules()}")


def bleh_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return bleh(request.table)


def bleh_balance_request(request: BalanceRequest) -> Program:
    """The squarest layout of the default or a lookup of shorter literals.

    A literal cannot wrap and spans ``block_bits`` inputs, 128 characters
    from n=12: the default's balanced side there was 130 against 102 before
    the lookup shipped (T**1.85 from n=10 to 12).
    """
    default = request.text_source()
    table = request.table
    candidates = [default]
    n = _validate_truth_table(table)
    if n >= 4 and table.count(table[0]) != len(table):
        count = len(essential_inputs(table, n))
        candidates += [packed(table, n, bits) for bits in range(2, block_bits(count))]
    return min(
        (balance_program(text, "bleh") for text in candidates), key=balance_score
    )
