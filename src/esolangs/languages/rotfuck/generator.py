"""ROTfuck Boolean program generator: a tape lookup spelled against the rotation.

The strip holds one row a cell, or two or four as windows of one word
(:func:`_windowed`), zero carriers between.  Each input is read on the carrier
the inputs before it lead to and, when it counts, moves the pointer down the
strip (:func:`_moves`): by its place value, or by its weight where inputs the
table cannot tell apart share one
(:func:`~esolangs.generation.projection.signed_sums`).

ROTfuck turns every command one step around its cycle after each executed
command, so a character's meaning depends on how many commands have run.
The generator writes brainfuck and :class:`_Builder` spells each command
against the cycle, which keeps ``[`` and ``]`` adjacent.

No ``]`` ever fires: every bracket pair is an if, whose body clears the cell it
tested or moves onto a zero carrier before its ``]``.  The page leaves open
whether a jump back lands on its ``[`` or one past it, and landing on it runs
that ``[`` one rotation on, as ``.``, printing the loop cell, so a program with
a loop answers under one reading only.  Without one, each command runs at most
once: a move costs a ``<`` a cell, and the ASCII bias of a read and of the
answer 48 commands each.

A bracket seeks its partner before rotating, so an if is sound when its ``[``
and ``]`` execute at the same rotation modulo eight (the *phase*) and nothing
between them reads as a bracket there (:func:`_shows`).  Then a skip and a pass
through both resume one past the phase.  A body is padded to seven modulo eight
with no-op runs (:meth:`_Builder._pad_until`), each command placed to hide from
every open seek, or a run of one command to show it only matched pairs.

Size:
    O(T): a cell and a carrier, two ``>``, and two ``<`` of moves for each one,
    two or four rows, plus about 52 commands an input read;
    n=10 random 1847: 2,908 chars, n=10 and: 652 chars.
    Constants: n+50+b chars and commands, b the answer.

Decisions:
    A repeated block is not shared: a lookup has no subtree to name, and
    without a loop nothing reads a block twice.
"""

from collections import Counter
from collections.abc import Callable, Sequence
from functools import cache
from itertools import pairwise, product

from esolangs.generation.helpers import (
    _ASCII_ZERO,
    _validate_truth_table,
)
from esolangs.generation.lookup import constant_output
from esolangs.generation.projection import (
    SignedSum,
    input_weights,
    read_at,
    readings,
    signed_sums,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.rotfuck.cycle import CYCLE
from esolangs.runtime._program import Program

__all__ = ["rotfuck"]

#: Two net-zero pairs a rotation.  The second command follows the first in the cycle,
#: so a seek that would see one as a bracket sees both, and no seek sees both pairs.
_PAIRS = ("-+", "<>")

#: Add 48 to the entry left of a zero carrier and print it.
_PRINT = "<" + "+" * _ASCII_ZERO + "."

#: A tree of brainfuck: commands, and nested lists for if bodies.
type _Tree = list[str | _Tree]


def _rotfuck_rot(char: str, steps: int) -> str:
    """Advance ``char`` ``steps`` steps along the ROTfuck rotation cycle."""
    index = CYCLE.index(char)
    return CYCLE[(index + steps) % 8]


def _shows(cmd: str, seek: int, rot: int) -> bool:
    """Whether ``cmd``, executing at ``rot``, reads as a bracket at ``seek``.

    A seek reads the whole program at one rotation, so a command that
    executes ``d`` steps after it shows there as ``rot^-d`` of itself.
    """
    return _rotfuck_rot(cmd, seek - rot) in "[]"


class _UnplaceableError(Exception):
    """Open seeks leave no admissible padding."""


def _parse(text: str) -> _Tree:
    """Return balanced brainfuck ``text`` as a tree of loops."""
    stack: list[_Tree] = [[]]
    for char in text:
        if char == "[":
            stack.append([])
        elif char == "]":
            body = stack.pop()
            stack[-1].append(body)
        else:
            stack[-1].append(char)
    return stack[0]


class _Builder:
    """Emitted source, the rotation it has reached, and the open seeks' phases."""

    def __init__(self) -> None:
        """Start empty, at rotation zero, inside no loop."""
        self.src: list[str] = []
        self.rot = 0
        self._seeks: list[int] = []

    def _hidden(self, cmd: str, rot: int) -> bool:
        """Whether ``cmd``, executing at ``rot``, shows as no bracket."""
        return not any(_shows(cmd, seek, rot) for seek in self._seeks)

    def _put(self, cmd: str) -> None:
        """Append the character that reads as ``cmd`` at the current rotation."""
        self.src.append(_rotfuck_rot(cmd, -self.rot))
        self.rot = (self.rot + 1) % 8

    def _pair(self, rot: int) -> str | None:
        """The pair for ``rot``: the first unless a seek sees it, then the second."""
        steps, moves = _PAIRS
        if self._hidden(steps[0], rot):
            return steps
        return moves if self._hidden(moves[0], rot) else None

    def _wrapped(self) -> str:
        """The pair for one command on, inside the other reversed."""
        inner = self._pair(self.rot + 1)
        first, second = _PAIRS
        outer = second if inner == first else first
        if inner is None or not all(
            self._hidden(cmd, self.rot + at)
            for cmd, at in ((outer[1], 0), (outer[0], 3))
        ):
            raise _UnplaceableError("no neutral pad is hidden from every open seek")
        return outer[1] + inner + outer[0]

    def _pad_until(self, done: Callable[[int], bool]) -> None:
        """Emit the shortest hidden padding after which ``done(rot)`` holds.

        A pair at a time.  Two seeks an odd distance apart leave one rotation in eight
        where neither pair is hidden, which four commands cross from there or from two
        before; what two would reach from there takes ten.
        """
        length = 0
        while not done(self.rot):
            if length > 8:
                raise _UnplaceableError("no neutral pad reaches the target rotation")
            piece = self._pair(self.rot)
            onward = (self.rot + 2) % 8
            if piece is None or not (done(onward) or self._pair(onward)):
                piece = self._wrapped()
            for char in piece:
                self._put(char)
            length += len(piece)

    def _command(self, cmd: str) -> None:
        """Emit ``cmd``, padded past rotations at which it shows as a bracket."""
        self._pad_until(lambda rot: self._hidden(cmd, rot))
        self._put(cmd)

    def _loop(self, body: _Tree) -> None:
        """Emit ``[body]`` with both brackets at one phase.

        The new loop's brackets must show to each open seek as a matched pair
        (the same phase) or as nothing (two to six apart); one apart, one of
        them reads as the other bracket.  Two apart is out too: two seeks
        that far apart ban all of ``+-><`` at one rotation, which no pad
        crosses.  The body pads to seven
        modulo eight, so its parity has to be odd: a body with an even item
        count opens with a ``[`` that cannot fire, because the cell that
        entered the loop is nonzero and the pads before it preserve that cell.
        """
        self._pad_until(
            lambda rot: all((seek - rot) % 8 in (0, 3, 4, 5) for seek in self._seeks)
        )
        phase = self.rot
        self._put("[")
        self._seeks.append(phase)
        if len(body) % 2 == 0:
            self._command("[")
        self.emit(body)
        self._pad_until(lambda rot: rot == phase)
        self._seeks.pop()
        self._put("]")

    def emit(self, tree: _Tree) -> None:
        """Emit a brainfuck tree: an item is a command or a loop body.

        Each item, pads aside (all even), advances the rotation by one
        modulo two -- a loop by one modulo eight -- which is the parity
        :meth:`_loop` counts.
        """
        at = 0
        while at < len(tree):
            item = tree[at]
            if isinstance(item, list):
                self._loop(item)
                at += 1
                continue
            end = at + 1
            while end < len(tree) and tree[end] == item:
                end += 1
            self._run(item, end - at)
            at = end

    def _run(self, cmd: str, count: int) -> None:
        """Emit ``count`` copies of ``cmd``, padded only at the run's two ends.

        To a seek, one command shows as ``[`` at one rotation and as ``]`` at the
        next (:func:`_shows`), so a run shows matched pairs, which a seek passes,
        unless it starts on a ``]`` or ends on a ``[``.  Where no pad reaches a
        start that avoids both, the run goes a command at a time.
        """
        opens = [(seek + CYCLE.index(cmd) - 2) % 8 for seek in self._seeks]

        def whole(rot: int) -> bool:
            return all(
                (rot - 1 - at) % 8 and (rot + count - 1 - at) % 8 for at in opens
            )

        if count > 1:
            try:
                self._pad_until(whole)
            except _UnplaceableError:
                pass
            else:
                for _ in range(count):
                    self._put(cmd)
                return
        for _ in range(count):
            self._command(cmd)

    def text(self) -> str:
        """Return the finished, rotated source."""
        return "".join(self.src)


def _strip(cells: Sequence[str]) -> str:
    """Brainfuck writing the cells from the last down, a zero carrier above each.

    The pointer ends on the carrier of cell 0.
    """
    text = "".join(cells[at] + ">>" for at in reversed(range(len(cells))))
    return text[:-1].lstrip(">")


def _units(table: str) -> list[str]:
    """One cell a row: an increment for a one."""
    return ["+" if bit == "1" else "" for bit in table]


def _moves(weights: Sequence[int], stride: int = 2) -> str:
    """Read an input a weight, moving ``stride`` cells down a unit of weight.

    An input of weight ``w > 0`` is read on the carrier, unbiased to 0 or 1, and a 1
    is cleared and moves ``w`` units down; one of ``w < 0`` unbiased to -1 or 0, and
    a 0 (-1) cleared and moves ``-w`` down.  Either ``]`` meets a zero carrier, so
    none fires.  A weight of 0 is read on the entry just above, passed for good:
    every move is down.
    """
    out = []
    for weight in weights:
        if weight > 0:
            out.append("," + "-" * _ASCII_ZERO + "[-" + "<" * (stride * weight) + "]")
        elif weight < 0:
            out.append(
                "," + "-" * (_ASCII_ZERO + 1) + "[+" + "<" * (stride * -weight) + "]"
            )
        else:
            out.append(">,<")
    return "".join(out)


def _place_values(n: int, used: list[int]) -> list[int]:
    """Each of ``n`` inputs' weight in the row index over ``used``, 0 if unused."""
    weights = [0] * n
    for rank, at in enumerate(reversed(used)):
        weights[at] = 1 << rank
    return weights


def _windowed(n: int, used: list[int], table: str, low: int) -> str:
    """Brainfuck holding ``2**low`` rows a cell, as windows of one word.

    A cell's rows are the window at its value of a word holding every such
    window once, so the last ``low`` inputs read their row by adding their place
    value to the cell the others select (:func:`_decode`).
    """
    cells, word, shift = _window_cells(table, 1 << low)
    high, reads = used[:-low], used[-low:]
    return (
        _strip(cells)
        + _moves(_place_values(reads[0], high))
        + _decode(n, reads, word, shift)
    )


@cache
def _words(width: int) -> tuple[str, ...]:
    """Every binary word holding each ``width``-bit window exactly once."""
    size = (1 << width) + width - 1
    found = []

    def grow(word: str, seen: frozenset[str]) -> None:
        if len(word) == size:
            found.append(word)
            return
        for bit in "01":
            window = (word + bit)[-width:]
            if window not in seen:
                grow(word + bit, seen | {window})

    for start in product("01", repeat=width):
        head = "".join(start)
        grow(head, frozenset({head}))
    return tuple(found)


def _window_cells(table: str, width: int) -> tuple[list[str], str, int]:
    """``width`` rows a cell, each its window's place in a word less a shift.

    Of the words holding every window once, and the shifts, the one spelling
    the cells, the answer's first bit and its walk's pads in the fewest
    characters wins.
    """
    counts = Counter(table[at : at + width] for at in range(0, len(table), width))
    best: tuple[int, str, int] | None = None
    for word in _words(width):
        place = {word[at : at + width]: at for at in range(len(word) - width + 1)}
        for shift in range(len(place)):
            cost = (
                _walk_pads(word)
                + shift
                + int(word[0])
                + sum(
                    abs(place[rows] - shift) * count for rows, count in counts.items()
                )
            )
            if best is None or cost < best[0]:
                best = (cost, word, shift)
    assert best is not None
    _, word, shift = best
    place = {word[at : at + width]: at for at in range(len(word) - width + 1)}
    cells = []
    for at in range(0, len(table), width):
        value = place[table[at : at + width]] - shift
        cells.append(("+" if value > 0 else "-") * abs(value))
    return cells, word, shift


@cache
def _walk_pads(word: str) -> int:
    """The pads :func:`_decode`'s walk over ``word`` takes, spelled from rotation 0.

    Its nested ifs pad each body to seven modulo eight; a flip is a body's odd
    three commands, so the words differ by up to a seventh (447 to 512 chars at
    four rows a cell).
    """
    walk = _walk(word)
    out = _Builder()
    out.emit(_parse(walk))
    return len(out.text()) - len(walk)


def _walk(word: str) -> str:
    """Nested ifs on the cell, each flipping the answer above to the word's next bit."""
    flips = ("" if a == b else ">+<" if b == "1" else ">-<" for a, b in pairwise(word))
    return "".join("[-" + flip for flip in flips) + "]" * (len(word) - 1)


def _decode(n: int, reads: list[int], word: str, shift: int) -> str:
    """Read inputs ``reads`` onto the selected cell, decode it by ``word``, print.

    The pointer is on the zero carrier above the selected cell.  Each read is
    unbiased there and a 1 adds its place value to the cell below; the carrier
    then takes the answer's bias, and the cell, back up by ``shift`` to its
    window's place plus the row's, enters that many nested ifs, each
    decrementing it and flipping the answer to the word's next bit, so every
    ``]`` meets a zero.  Inputs between and after ``reads`` are read and ignored.
    """
    out = []
    for rank, at in enumerate(reads):
        place = 1 << (len(reads) - 1 - rank)
        out.append("," + "-" * _ASCII_ZERO + "[-<" + "+" * place + ">]")
        stop = reads[rank + 1] if rank + 1 < len(reads) else n
        out.append(">,<" * (stop - at - 1))
    answer = "+" * (_ASCII_ZERO + int(word[0])) + "<" + "+" * shift + _walk(word) + ">"
    return "".join(out) + answer + "."


def _summed(lookup: SignedSum) -> str:
    """Move by each input's weight, a negative one on its zero, from ``-low`` on.

    ``sum - low`` is what the weights' sizes add to where a negative one counts
    its input's zero, so the start sits that far from entry 0: the negative
    weights' sum, less ``low``.
    """
    start = sum(weight for weight in lookup.weights if weight < 0) - lookup.low
    shift = "<" * (2 * start) if start > 0 else ">" * (-2 * start)
    return shift + _moves(lookup.weights)


def rotfuck(truth_table: str) -> str:
    """Return a ROTfuck program for ``truth_table`` (MSB first)."""
    return _program(truth_table)


def _program(truth_table: str) -> str:
    """Build the rotated lookup, including a one-entry constant table."""
    n = _validate_truth_table(truth_table)

    if (bit := constant_output(truth_table)) is not None:
        # Raw reads share cell zero; the next cell takes the answer.
        texts = ["," * n + ">" + "+" * (_ASCII_ZERO + int(bit)) + "."]
    else:
        texts = []
    # An input left out is still read but does not enter the index.
    for used in readings(truth_table, n) if not texts else ():
        table = read_at(truth_table, used, n)
        texts.append(_strip(_units(table)) + _moves(_place_values(n, used)) + _PRINT)
        texts += [_windowed(n, used, table, low) for low in (1, 2) if len(used) > low]
        texts += [
            _strip(_units(summed.outputs)) + _summed(summed) + _PRINT
            for summed in signed_sums(input_weights(truth_table, n, essential=used))
        ]
    programs = []
    for text in texts:
        out = _Builder()
        out.emit(_parse(text))
        programs.append(out.text())
    return min(programs, key=len)


def rotfuck_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return rotfuck(request.table)
