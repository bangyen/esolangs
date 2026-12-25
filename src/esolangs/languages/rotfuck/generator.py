"""ROTfuck Boolean program generator: a tape lookup spelled against the rotation.

The strip holds one row a cell, or two (:func:`_paired`), which balanced tables
ship from n = 4; from ten inputs several cells share the zero one beside them
(:func:`_shared`; n=12 random: 7,364 -> 5,858 chars).  An input steps past half
the strip left (:func:`_steps`), or five at a time add up to a digit that walks
(:func:`_digits`).

ROTfuck turns every command one step around its cycle after each executed
command, so a character's meaning depends on how many commands have run.
The generator writes brainfuck and :class:`_Builder` spells each command
against the cycle in force, backward by default or forward by ``rotation``.
The two cycles read the eight commands in opposite directions, each keeping
``[`` and ``]`` adjacent, so the phase arithmetic is the same for both.

A bracket seeks its partner before rotating, so a loop is sound when its ``[``
and ``]`` execute at the same rotation modulo eight (the *phase*) and nothing
between them reads as a bracket there (:func:`_shows`).  Then every trip
leaves the rotation where it found it, and a skip, an exit and a jump back all
resume one past the phase.  A body is padded to seven modulo eight with
no-op runs (:meth:`_Builder._pad`), each command placed to hide from every open
seek.

Inputs the table cannot tell apart share a weight, each bit added that much
over, and the walk is over the answers by sum while the index fits a byte
([ablations.class_weights]).  A table that few states answer races a loop over
inputs already read, their halves in step (:mod:`~esolangs.generation.held_walk`;
two 6-bit numbers sharing a bit: 6,072 -> 387 chars).

Size:
    O(T): one or two ``>`` and on average one ``+`` or ``-`` per pair of rows, the
    rest O(n) plus walk strides; n=10 random 1847: 1,960 chars, n=10 and:
    291 chars.
    Constants: n+26+b chars, n+106+b commands in either rotation, b the answer.

Decisions:
    A repeated block is not shared: a brainfuck copy is at least 19 commands
    a cell against 2.5 for an entry.
"""

from collections import Counter
from collections.abc import Callable, Sequence
from contextlib import suppress
from itertools import pairwise

from esolangs.generation.held_walk import held_walks
from esolangs.generation.helpers import (
    _ASCII_ZERO,
    _validate_truth_table,
)
from esolangs.generation.lookup import constant_output
from esolangs.generation.projection import (
    SignedSum,
    essential_inputs,
    input_weights,
    read_at,
    signed_sums,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.tape_walk import cancelled
from esolangs.languages.rotfuck.dialect import (
    ROTFUCK_CYCLES,
    validate_rotation,
)
from esolangs.runtime._program import Program

__all__ = ["rotfuck"]

#: Net-zero pairs, tried in this order.  Every pad is a chain of these, a pair
#: wrapped in its own inverse move or cell step, so a pad is net zero by
#: construction.
_UNITS = ("+-", "-+", "<>", "><")

#: What undoes a pad command.
_INVERSE = {"+": "-", "-": "+", "<": ">", ">": "<"}

#: Inputs a digit of the index holds.
_DIGIT = 5

#: Add 48 to the entry left of a zero carrier and print it.
_PRINT = "++++++[<++++++++>-]<."

#: The most states tried: padding a walk of 95 takes 6 s, and it loses.
_STATES = 63

#: Reads all ``n`` inputs and moves from the carrier of entry 0 to that of the
#: entry the ``used`` ones select, ``stride`` cells left each, passing only zeros
#: on carriers left of it.  An ignored input lands on the entry just above, passed
#: for good.
type _Select = Callable[[int, list[int], int], str]

#: A tree of brainfuck: commands, and nested lists for loop bodies.
type _Tree = list[str | _Tree]


def _rotfuck_rot(char: str, steps: int, cycle: str = ROTFUCK_CYCLES["backward"]) -> str:
    """Advance ``char`` ``steps`` steps along the ROTfuck rotation cycle."""
    index = cycle.index(char)
    return cycle[(index + steps) % 8]


def _shows(
    cmd: str, seek: int, rot: int, cycle: str = ROTFUCK_CYCLES["backward"]
) -> bool:
    """Whether ``cmd``, executing at ``rot``, reads as a bracket at ``seek``.

    A seek reads the whole program at one rotation, so a command that
    executes ``d`` steps after it shows there as ``rot^-d`` of itself.
    """
    return _rotfuck_rot(cmd, seek - rot, cycle) in "[]"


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

    def __init__(self, cycle: str = ROTFUCK_CYCLES["backward"]) -> None:
        """Start empty, at rotation zero, inside no loop, against ``cycle``."""
        self.src: list[str] = []
        self.rot = 0
        self._seeks: list[int] = []
        self.cycle = cycle

    def _hidden(self, cmd: str, rot: int) -> bool:
        """Whether ``cmd``, executing at ``rot``, shows as no bracket."""
        return not any(_shows(cmd, seek, rot, self.cycle) for seek in self._seeks)

    def _put(self, cmd: str) -> None:
        """Append the character that reads as ``cmd`` at the current rotation."""
        self.src.append(_rotfuck_rot(cmd, -self.rot, self.cycle))
        self.rot = (self.rot + 1) % 8

    def _unit(self, rot: int) -> str | None:
        """The first net-zero pair hidden at ``rot`` and ``rot + 1``, if any."""
        return next(
            (
                unit
                for unit in _UNITS
                if self._hidden(unit[0], rot) and self._hidden(unit[1], rot + 1)
            ),
            None,
        )

    def _wrapped(self, rot: int) -> str | None:
        """A pair at ``rot + 1`` inside a step and its inverse, hidden, if any."""
        inner = self._unit(rot + 1)
        return next(
            (
                step + inner + _INVERSE[step]
                for step in "+-<>"
                if inner
                and self._hidden(step, rot)
                and self._hidden(_INVERSE[step], rot + 3)
            ),
            None,
        )

    def _pad(self, length: int) -> str:
        """Return a hidden net-zero run of ``length`` commands from here.

        A chain of pairs.  A pair no unit fits (a start of one residue per
        two-seek set, see :meth:`_pad_until`) is wrapped: its four commands
        are a step, a pair at the odd alignment, which has no such start, and
        the inverse step; ``length - 4`` when the dead pair is the last one.
        """
        wraps = {
            min(at, length - 4)
            for at in range(0, length, 2)
            if self._unit(self.rot + at) is None
        }
        out = ""
        while len(out) < length:
            at = self.rot + len(out)
            wrap = len(out) in wraps
            piece = self._wrapped(at) if wrap else self._unit(at)
            if piece is None:
                raise _UnplaceableError("no neutral pad is hidden from every open seek")
            out += piece
        return out

    def _pad_until(self, done: Callable[[int], bool]) -> None:
        """Emit the shortest hidden padding after which ``done(rot)`` holds.

        Pads are even, and of every even length except one case: a pair start
        where no unit is hidden (two seeks an odd distance apart, one residue
        of eight) cannot take two, and takes ten for what two would reach.
        """
        lengths = (0, 2, 4, 6) if self._unit(self.rot) else (0, 4, 6, 10)
        length = next((n for n in lengths if done((self.rot + n) % 8)), None)
        if length is None:
            raise _UnplaceableError("no neutral pad reaches the target rotation")
        for char in self._pad(length):
            self._put(char)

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
        crosses.  Both cycles keep ``[`` and ``]`` adjacent, so this set of
        phases does not depend on the direction.  The body pads to seven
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
        for item in tree:
            if isinstance(item, list):
                self._loop(item)
            else:
                self._command(item)

    def text(self) -> str:
        """Return the finished, rotated source."""
        return "".join(self.src)


def _walk(stride: int) -> str:
    """Brainfuck carrying the count under the pointer ``stride`` cells left per unit.

    Each step moves the count to the next carrier down and drops one, so it
    leaves the pointer ``stride * count`` cells lower on a zero carrier.
    """
    left, right = "<" * stride, ">" * stride
    return f"[[-{left}+{right}]{left}-]"


def _strip(cells: Sequence[str], shared: int = 1) -> str:
    """Brainfuck writing the cells from the last down, ending past cell 0.

    Each ``shared`` of them have a zero carrier above, and the pointer ends on
    that of cell 0.
    """
    text = "".join(
        cells[at] + (">" if at % shared else ">>") for at in reversed(range(len(cells)))
    )
    return text[:-1].lstrip(">")


def _units(table: str) -> list[str]:
    """One cell a row: an increment for a one."""
    return ["+" if bit == "1" else "" for bit in table]


def _shared(n: int, used: list[int]) -> str:
    """Read ``used`` of ``n`` inputs, each picking half the cells below a carrier.

    A 1 clears the lower half and leaves on its last cell, now a carrier for the
    other half.  The cell above is cleared first and stays zero.
    """
    out = [",[-]"] * n
    for rank, at in enumerate(reversed(used)):
        out[at] = "," + _unbias(1, up=1) + "[-" + "<[-]" * (1 << rank) + "]"
    return ">[-]<" + "".join(out)


def _paired(n: int, used: list[int], table: str, select: _Select) -> str:
    """Brainfuck holding two rows a cell, as -1, 0, 1 or 2.

    A pair is the window at v + 1 of a de Bruijn word, so the last input
    reads the second answer by adding one to the cell the others select.
    Four nested loops then walk the word, flipping the answer on the carrier.
    """
    rows = [table[i : i + 2] for i in range(0, len(table), 2)]
    counts = Counter(rows)
    options = []
    for word in ("00110", "01100", "11001", "10011"):
        cell = dict(
            zip(map("".join, pairwise(word)), ("-", "", "+", "++"), strict=True)
        )
        cost = sum(len(cell[pair]) * count for pair, count in counts.items())
        options.append((cost + int(word[0]), word, cell))
    _, word, cell = min(options, key=lambda option: option[:2])
    *high, last = used
    # Halving the moves pays for longer picks each time the table grows by four.
    picks = max(0, (len(used) - 8) // 2)
    below = high[len(high) - picks :]
    start = below[0] if below else last
    up = 1 if picks else 2
    # Six trips move the read's ASCII bias from the cell to the answer.
    unbias = f"{'>' * up}++++++[{'<' * up}++++++++<-------->{'>' * up}-]{'<' * up}"
    flips = ("" if a == b else ">+<" if b == "1" else ">-<" for a, b in pairwise(word))
    walk = "".join("[-" + flip for flip in flips) + "]" * 4
    answer = "+" * int(word[0]) + "<+" + walk + ">"
    return (
        _strip([cell[row] for row in rows], 1 << picks)
        + select(start, high[: len(high) - picks], (1 << picks) + 1)
        + (_shared(last - start, [at - start for at in below]) if picks else "")
        + ",[-<+>]"
        + unbias
        + answer
        + ">,<" * (n - 1 - last)
        + "."
    )


def _unbias(weight: int, low: int = 0, up: int = 2) -> str:
    """Take ``weight`` ASCII biases and ``low`` off the carrier, mod 256.

    Sixteen a trip, counted on the cell ``up`` above, which is zero.
    """
    change = (-_ASCII_ZERO * weight - low + 128) % 256 - 128
    step = "+" if change > 0 else "-"
    trips, rest = divmod(abs(change), 16)
    there, back = ">" * up, "<" * up
    loop = f"{there}{'+' * trips}[{back}{step * 16}{there}-]{back}" if trips else ""
    return loop + step * rest


def _steps(n: int, used: list[int], stride: int = 2) -> str:
    """Step past the entries of a 0 at each input that is 1."""
    out = [">,<"] * n
    for rank, at in enumerate(reversed(used)):
        out[at] = "," + "-" * _ASCII_ZERO + "[-" + "<" * (stride << rank) + "]"
    return "".join(out)


def _digits(n: int, used: list[int], stride: int = 2) -> str:
    """Add up to five inputs by Horner's rule and walk; the short digit goes last.

    A digit's walk takes ``count**2 / 2`` moves, so wider ones would trade text
    for quadratic run time.  Its bias leaves in one run ([ablations.raw_digits]).
    """
    out = [">,<"] * n
    up, down = ">" * stride, "<" * stride
    for place, at in enumerate(used):
        rank = len(used) - 1 - place
        width = place % _DIGIT + 1
        out[at] = "," if width == 1 else f"[-{up}++{down}],{up}[-{down}+{up}]{down}"
        if width == _DIGIT or not rank:
            out[at] += _unbias((1 << width) - 1, up=stride) + _walk(stride << rank)
    return "".join(out)


def rotfuck(truth_table: str, *, rotation: str = "backward") -> str:
    """Return a ROTfuck program for ``truth_table`` (MSB first) in ``rotation``."""
    return _program(truth_table, rotation=rotation)


def _program(truth_table: str, *, rotation: str = "backward") -> str:
    """Build the rotated lookup, including a one-entry constant table."""
    cycle = ROTFUCK_CYCLES[validate_rotation(rotation)]
    n = _validate_truth_table(truth_table)

    if (bit := constant_output(truth_table)) is not None:
        out = _Builder(cycle)
        # Fresh cells hold the counter and ASCII 48=6*8; raw reads share cell zero.
        text = "," * n + ">++++++[>++++++++<-]>" + ("+" if bit == "1" else "") + "."
        out.emit(_parse(text))
        return out.text()
    # Ignored inputs are still read but do not enter the index.
    used = essential_inputs(truth_table, n)
    table = truth_table if len(used) == n else read_at(truth_table, used, n)
    texts = []
    for select in (_steps, _digits):
        texts.append(_strip(_units(table)) + select(n, used) + _PRINT)
        if len(used) >= 2:
            texts.append(_paired(n, used, table, select))
    texts += [
        _strip(_units(summed.outputs)) + _summed(summed) + _PRINT
        for summed in signed_sums(input_weights(truth_table, n))
        if len(summed.outputs) <= 256  # The index must fit a byte.
    ]
    programs = []
    for text in texts:
        out = _Builder(cycle)
        out.emit(_parse(text))
        programs.append(out.text())
    walked = [
        cancelled(f"{walk}>{_PRINT}")
        for numbered in held_walks(truth_table, n, states=_STATES)
        for walk in numbered
    ]
    best = min(map(len, programs))
    for text in walked:
        # Placing only pads: a walk already past the best cannot win.
        if len(text) >= best:
            continue
        out = _Builder(cycle)
        # A walk no padding places is left out of the race.
        with suppress(_UnplaceableError):
            out.emit(_parse(text))
            programs.append(out.text())
            best = min(best, len(programs[-1]))
    return min(programs, key=len)


def _summed(lookup: SignedSum) -> str:
    """Brainfuck adding each set bit's weight on the carrier, then one walk."""
    out = []
    for weight in lookup.weights:
        step = ("+" if weight > 0 else "-") * abs(weight)
        out.append(f">,[-<{step}>]<" if weight else ">,<")
    return "".join(out) + _unbias(sum(lookup.weights), lookup.low) + _walk(2)


def rotfuck_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return rotfuck(request.table, rotation=request.options.text("rotation"))
