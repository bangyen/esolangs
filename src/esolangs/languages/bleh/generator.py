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
selectors, race the diagram (:func:`packed`).

Size:
    O(T) text: the packed lookup caps the diagram;
    n=8 constant zero: 97 chars; n=4 parity: 137 chars, n=10 random 1847: 567 chars.
"""

from collections import Counter
from string import ascii_letters

from esolangs.generation.decision import decision_layers
from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.projection import essential_inputs
from esolangs.generation.reflow import balance_program
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.wrap import balance_score
from esolangs.languages.bleh.packed import (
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


def bleh(truth_table: str) -> str:
    """Build a Bleh program printing ``truth_table[row]`` for the inputs."""
    n = _validate_truth_table(truth_table)
    if truth_table.count(truth_table[0]) == len(truth_table):
        return _constant(n, truth_table[0])
    plans = [
        _Diagram(truth_table, quads, skips) for quads in (0, 1) for skips in (0, 1)
    ]
    diagram = min(plans, key=lambda plan: plan.size)
    if n >= 4:
        lookup = packed(truth_table, n)
        if len(lookup) < diagram.size:
            return lookup
    return diagram.emit()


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

    def __init__(self, table: str, quads: int, skips: int) -> None:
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
                count, name = uses[key], _name(len(self.names))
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

    def emit(self) -> str:
        """Return the program; one unused selector definition may drop out."""
        rules = [f"main:=z::debug {self._ref(*self.root)};"]
        rules += [f"{name}:={self._text(*key)};" for key, name in self.names.items()]
        return assemble("".join(rules))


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
