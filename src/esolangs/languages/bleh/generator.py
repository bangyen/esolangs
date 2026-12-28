"""Bleh Boolean program generator: a decision tree under a lazy selector.

``s`` reads an input and returns one of its two arguments.  Arguments are
evaluated when forced, so a node of the reduced diagram is the expression
``s(zero,one)`` and only the chosen half runs; ``o`` reads an input the table
ignores.  Nodes reached more than once are functions where that is shorter.
Every input is read once and in order, and a character other than ``0`` or
``1``, or EOF, stops the run.  For AND:

    ^:std::io=z;s:x,y=u(z::next(),x,y);u:"0",x,_=x:"1",_,x=x;
    main:=z::debug s(s(0,0),s(0,1));

From four essential inputs literals of six answers a character, or seven
where Latin-1 letters spell a seventh, nested in the same selectors, race the
tree (:func:`packed`; random n=14 0.887 of the size at seven, 2026-12-27).
One loop that reads an input a pass and halves the literal races them
(:func:`looped`; random n=10 0.883, 2026-12-27).
A table that few states answer (:mod:`esolangs.generation.machine`) passes a
state through one transition an input (:func:`_walk`; n=12 two adjacent
ones: 144 chars against 356, 2026-12-26).

Size:
    O(T) text: the packed lookup caps the tree;
    n=8 constant zero: 97 chars; n=4 parity: 108 chars, n=10 random 1847: 468 chars.
"""

from collections import Counter
from collections.abc import Sequence

from esolangs.generation.decision import decision_layers
from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import Machine, copied, machine
from esolangs.generation.projection import essential_inputs
from esolangs.generation.reflow import balance_program
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.wrap import balance_score
from esolangs.languages.bleh.packed import (
    LETTERS,
    assemble,
    block_bits,
    looped,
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
    for state, (zero, one) in enumerate(copied(found)):
        if zero is None or one is None:
            continue
        if zero == one:
            branches.append(f":{codes[state]},[..]={codes[one]}")
        else:
            branches.append(f':{codes[state]},"0"={codes[zero]}')
            branches.append(f':{codes[state]},"1"={codes[one]}')
    call = codes[found.start]
    call = "r(" * n + call + ")" * n
    return (
        f"^:std::io=z;t{''.join(branches)};r:s=t(s,z::next());"
        f"w:[..,a]=a;main:=z::debug w({call});"
    )


def _name(index: int) -> str:
    """Return the ``index``-th shortest function name, from 0."""
    letters = []
    index += 1
    while index:
        index, digit = divmod(index - 1, len(LETTERS))
        letters.append(LETTERS[digit])
    name = "".join(reversed(letters))
    return "mai0" if name == "main" else name


#: Whether ``o`` spells an ignored input; its definition pays on some tables.
_SKIPS = (False, True)

#: Answers a literal character holds: seven saves from n=12, its decoder's 28
#: characters cost below.
_PER = (6, 7)


def _tree(table: str, *, skips: bool) -> str:
    """Return nested selectors over the reduced diagram."""
    layers = decision_layers(table)
    leaves = len(layers.children)
    uses: Counter[tuple[int, int]] = Counter()
    for level, layer in enumerate(layers.children):
        for lo, hi in layer.values():
            uses[level + 1, lo] += 1
            uses[level + 1, hi] += lo != hi or not skips
    names = 0
    rules = []
    below = {0: "0", 1: "1"}
    for level in reversed(range(leaves)):
        texts = {}
        for node, (lo, hi) in layers.children[level].items():
            zero, one = below[lo], below[hi]
            text = "o " + zero if skips and lo == hi else f"s({zero},{one})"
            count, name = uses[level, node], _name(names)
            if len(f"{name}:=;") + len(text) < count * (len(text) - len(name) - 2):
                names += 1
                rules.append(f"{name}:={text};")
                text = f"{name}()"
            texts[node] = text
        below = texts
    return assemble(f"main:=z::debug {below[layers.root]};{''.join(rules)}")


def bleh(truth_table: str) -> str:
    """Build a Bleh program printing ``truth_table[row]`` for the inputs."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        return _constant(n, bit)
    programs = [_tree(truth_table, skips=skips) for skips in _SKIPS]
    programs += filter(None, (packed(truth_table, n, per=per) for per in _PER))
    if (found := machine(truth_table)) is not None:
        programs.append(_walk(found, n))
    programs += filter(None, (looped(truth_table, n, per=per) for per in _PER))
    return min(programs, key=len)


def bleh_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return bleh(request.table)


def bleh_balance_request(request: BalanceRequest) -> Program:
    """The squarest layout of the default or a lookup of shorter literals.

    A literal cannot wrap and spans ``block_bits`` inputs, 128 characters
    from n=12: the default's balanced side there was 130 against 102 before
    the lookup shipped (T**1.85 from n=10 to 12).
    """
    table = request.table
    candidates = [request.text_source()]
    n = _validate_truth_table(table)
    spans = range(2, block_bits(len(essential_inputs(table, n))))
    candidates += filter(None, (packed(table, n, bits) for bits in spans))
    return min(
        (balance_program(text, "bleh") for text in candidates), key=balance_score
    )
