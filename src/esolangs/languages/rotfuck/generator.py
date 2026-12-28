"""ROTfuck Boolean program generator: a tape lookup spelled against the rotation.

The strip holds one row a cell, or two (:func:`_paired`), which balanced tables
ship from n = 4; from ten inputs several cells share the zero one beside them
(:func:`_shared`; n=12 random 1847: 7,371 -> 5,865 chars, 2026-12-26).  An input
steps past half the strip left (:func:`_steps`), or, beside two rows a cell, up
to eight add up to one byte that walks once (:func:`_byte`).  Where at most eight
inputs matter, the strip can drop its carriers (:func:`_free`): all but the last
add up by signed doublings, and a walk that clears the cell below as it goes
lands on a zero above the selected cell (random n=8 0.790, 2026-12-28).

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
two 6-bit numbers sharing a bit: 6,072 -> 387 chars, 2026-12-26).

Size:
    O(T): one or two ``>`` and on average one ``+`` or ``-`` per pair of rows, the
    rest O(n) plus walk strides; n=10 random 1847: 1,503 chars, n=10 and:
    291 chars.
    Constants: n+26+b chars, n+106+b commands in either rotation, b the answer.

Decisions:
    A repeated block is not shared: a brainfuck copy is at least 19 commands
    a cell against 2.5 for an entry.
"""

from collections import Counter
from collections.abc import Callable, Sequence
from contextlib import suppress
from functools import cache
from itertools import pairwise, product

from esolangs.generation.held_walk import held_walks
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
from esolangs.generation.tape_walk import cancelled
from esolangs.languages.rotfuck.dialect import (
    ROTFUCK_CYCLES,
    validate_rotation,
)
from esolangs.runtime._program import Program

__all__ = ["rotfuck"]

#: Two net-zero pairs a rotation.  The second command follows the first in the cycle,
#: so a seek that would see one as a bracket sees both, and no seek sees both pairs.
_PAIRS = {
    ROTFUCK_CYCLES["backward"]: ("-+", "<>"),
    ROTFUCK_CYCLES["forward"]: ("+-", "><"),
}

#: Add 48 to the entry left of a zero carrier and print it.
_PRINT = "++++++[<++++++++>-]<."

#: Trip sizes :func:`_unbias` races, sixteen first so a tie keeps it.  Twenty and
#: 28 were raced too and win no change from -128 to 127.
_TRIPS = (16, 4, 12)

#: Clears a cell of the free strip, -1 to 2, in at most three trips, where a bare
#: ``[-]`` takes 255 on a -1.
_CLEAR = "+[-]"

#: The most inputs :func:`_free` indexes in one byte, as :func:`_byte_picks` caps.
_FREE = 7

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

    def _pair(self, rot: int) -> str | None:
        """The pair for ``rot``: the first unless a seek sees it, then the second."""
        steps, moves = _PAIRS[self.cycle]
        if self._hidden(steps[0], rot):
            return steps
        return moves if self._hidden(moves[0], rot) else None

    def _wrapped(self) -> str:
        """The pair for one command on, inside the other reversed."""
        inner = self._pair(self.rot + 1)
        first, second = _PAIRS[self.cycle]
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


def _paired(
    n: int, used: list[int], table: str, select: _Select, picks: int | None = None
) -> str:
    """Brainfuck holding two rows a cell, as -1, 0, 1 or 2.

    A pair is the window at v + 1 of a de Bruijn word, so the last input
    reads the second answer by adding one to the cell the others select.
    Four nested loops then walk the word, flipping the answer on the carrier.
    """
    cells, word = _pair_cells(table)
    *high, last = used
    if picks is None:
        # Halving the moves pays for longer picks each time the table grows by four.
        picks = max(0, (len(used) - 8) // 2)
    below = high[len(high) - picks :]
    start = below[0] if below else last
    return (
        _strip(cells, 1 << picks)
        + select(start, high[: len(high) - picks], (1 << picks) + 1)
        + (_shared(last - start, [at - start for at in below]) if picks else "")
        + _decode(n, last, 1 if picks else 2, word)
    )


def _pair_cells(table: str) -> tuple[list[str], str]:
    """Two rows a cell, as -1, 0, 1 or 2, and the de Bruijn word they are windows of.

    Of the four words, the one spelling the table in the fewest signs wins.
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
    return [cell[row] for row in rows], word


def _decode(n: int, last: int, up: int, word: str) -> str:
    """Read input ``last`` onto the selected cell, decode it by ``word`` and print.

    The pointer is on the zero above the selected cell, and the cell ``up`` above
    that is zero too.  The inputs after ``last`` are read and ignored.
    """
    # Six trips move the read's ASCII bias from the cell to the answer.
    unbias = f"{'>' * up}++++++[{'<' * up}++++++++<-------->{'>' * up}-]{'<' * up}"
    flips = ("" if a == b else ">+<" if b == "1" else ">-<" for a, b in pairwise(word))
    walk = "".join("[-" + flip for flip in flips) + "]" * 4
    answer = "+" * int(word[0]) + "<+" + walk + ">"
    return ",[-<+>]" + unbias + answer + ">,<" * (n - 1 - last) + "."


def _unbias(weight: int, low: int = 0, up: int = 2) -> str:
    """Take ``weight`` ASCII biases and ``low`` off the carrier, mod 256.

    A loop counted on the cell ``up`` above, which is zero, adds a trip size of
    :data:`_TRIPS` a trip, the rest one at a time; the shortest spelled wins,
    ties to sixteen.  A body of four or twelve pads to seven modulo eight for free.
    """
    change = (-_ASCII_ZERO * weight - low + 128) % 256 - 128
    step = "+" if change > 0 else "-"
    there, back = ">" * up, "<" * up
    texts = []
    for size in _TRIPS:
        trips, rest = divmod(abs(change), size)
        loop = (
            f"{there}{'+' * trips}[{back}{step * size}{there}-]{back}" if trips else ""
        )
        texts.append(loop + step * rest)
    return min(texts, key=_spelled)


def _spelled(text: str) -> int:
    """Characters ``text`` takes spelled from rotation zero."""
    out = _Builder()
    out.emit(_parse(text))
    return len(out.text())


def _steps(n: int, used: list[int], stride: int = 2) -> str:
    """Step past the entries of a 0 at each input that is 1."""
    out = [">,<"] * n
    for rank, at in enumerate(reversed(used)):
        out[at] = "," + "-" * _ASCII_ZERO + "[-" + "<" * (stride << rank) + "]"
    return "".join(out)


def _byte(n: int, used: list[int], stride: int) -> str:
    """Add ``used`` by Horner's rule (:func:`_horner`), unbias the sum and walk once."""
    return (
        _horner(n, used, (1,) * len(used))
        + _unbias((1 << len(used)) - 1, up=1)
        + _walk(stride)
    )


def _horner(n: int, used: list[int], signs: Sequence[int]) -> str:
    """Read ``n`` inputs, adding ``used`` by Horner's rule on the carrier and above.

    Each input after the first is read into the empty one of the two, and
    ``[-`` there ``++`` back ``]`` doubles the sum onto it (``--`` where
    ``signs`` of it and the input before differ): one loop an input, where
    doubling in place and moving back took two.  The first lands so the sum
    ends on the carrier, and an input left out is read three above, which
    nothing reads after.
    """
    cur = (len(used) - 1) % 2
    out: list[str] = []
    ptr = 0

    def go(to: int) -> None:
        nonlocal ptr
        out.append((">" if to > ptr else "<") * abs(to - ptr))
        ptr = to

    place = 0
    for at in range(n):
        if at not in used:
            go(3)
            out.append(",")
            continue
        if place:
            other = 1 - cur
            go(other)
            out.append(",")
            go(cur)
            there, back = (">", "<") if other > cur else ("<", ">")
            double = "++" if signs[place - 1] == signs[place] else "--"
            out.append(f"[-{there}{double}{back}]")
            cur = other
        else:
            go(cur)
            out.append(",")
        place += 1
    go(0)
    return "".join(out)


@cache
def _signs(k: int) -> tuple[tuple[int, ...], str]:
    """Signs of :func:`_horner`'s ``k`` inputs, read order, and the fix after them.

    A sign of -1 counts that input's bit negated, so the strip is laid with its
    index bits flipped.  The cells are 8-bit (the interpreter's tape Decision,
    which :func:`_unbias` already relies on): of the ``2**k`` sign patterns the
    one whose ASCII bias, mod 256, takes the shortest spelled fix wins, then the
    fewest minus signs, then the smaller change, all plus first.  The fix is
    ranked as added before the last input's sign and emitted after it.
    """
    best: tuple[tuple[int, int, int], tuple[int, ...], int] | None = None
    for signs in product((1, -1), repeat=k):
        weights = [sign << (k - 1 - at) for at, sign in enumerate(signs)]
        negated = sum(-weight for weight in weights if weight < 0)
        change = (negated - _ASCII_ZERO * sum(weights) + 128) % 256 - 128
        key = (_spelled(_fix(change)), signs.count(-1), abs(change))
        if best is None or key < best[0]:
            best = (key, signs, change)
    assert best is not None
    _, signs, change = best
    return signs, _fix(change * signs[-1])


def _fix(change: int) -> str:
    """The shortest spelled of ``change`` straight or by :func:`_unbias`'s loops."""
    step = "+" if change > 0 else "-"
    texts = [step * abs(change)]
    for size in _TRIPS:
        trips, rest = divmod(abs(change), size)
        if trips:
            texts.append(f">{'+' * trips}[<{step * size}>-]<" + step * rest)
    return min(texts, key=_spelled)


def _free(n: int, used: list[int], table: str) -> str:
    """Two rows a cell with no carriers, all but the last input in one byte.

    The strip takes one ``>`` a cell.  The high inputs add up by
    :func:`_horner` with the signs of :func:`_signs`, and the walk
    ``[-<+[-]>[-<+>]<]`` (``+`` for ``-`` on a negated count) clears the cell
    below each trip and moves the count onto it.  It ends on a zero with the
    selected cell below and zeros above, as :func:`_decode` needs.
    """
    cells, word = _pair_cells(table)
    *high, last = used
    signs, fix = _signs(len(high))
    mask = sum(1 << (len(high) - 1 - at) for at, sign in enumerate(signs) if sign < 0)
    down, up = ("-", "+") if signs[-1] > 0 else ("+", "-")
    walk = f"[{down}<{_CLEAR}>[{down}<{up}>]<]"
    return (
        _strip([cells[at ^ mask] for at in range(len(cells))], len(cells))
        + _horner(last, high, signs)
        + fix
        + walk
        + _decode(n, last, 1, word)
    )


def _byte_picks(inputs: int) -> int:
    """Inputs ``_shared`` picks beside :func:`_byte`: one more than :func:`_paired`'s.

    At least all but eight: the walk takes ``count**2 / 2`` moves, and an eighth
    index input made steps grow 2.17x an input at n=11 dense (linear allows 2.15);
    seven cost 1.3% at n=12 and 3.5% at n=14 (2026-12-27).
    """
    return max(0, inputs - 8, (inputs - 6) // 2)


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
    # An input left out is still read but does not enter the index.
    texts, unplaced = [], []
    for used in readings(truth_table, n):
        table = read_at(truth_table, used, n)
        texts.append(_strip(_units(table)) + _steps(n, used) + _PRINT)
        if len(used) >= 2:
            texts.append(_paired(n, used, table, _steps))
            unplaced.append(_paired(n, used, table, _byte, _byte_picks(len(used))))
        texts += [
            _strip(_units(summed.outputs)) + _summed(summed) + _PRINT
            for summed in signed_sums(input_weights(truth_table, n, essential=used))
            if len(summed.outputs) <= 256  # The index must fit a byte.
        ]
    programs = []
    for text in texts:
        out = _Builder(cycle)
        out.emit(_parse(text))
        programs.append(out.text())
    for text in unplaced:
        out = _Builder(cycle)
        # A byte route no padding places is left out of the race.
        with suppress(_UnplaceableError):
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
    for used in readings(truth_table, n):
        if not 2 <= len(used) <= _FREE + 1:
            continue
        text = _free(n, used, read_at(truth_table, used, n))
        # Raced last, so a tie keeps the others; pads only lengthen a text.
        if len(text) >= best:
            continue
        out = _Builder(cycle)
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
