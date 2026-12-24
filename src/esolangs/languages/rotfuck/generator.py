"""ROTfuck Boolean program generator: a tape lookup spelled against the rotation.

The strip holds one row a cell, or two (:func:`_paired`), which balanced tables
ship from n = 4.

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

A symmetric table sums its bits on the carrier and walks n + 1 entries
([ablations.symmetric_count]); inputs the table cannot tell apart otherwise
share a weight, each bit added that much over, and the walk is over a count a
class while the index fits a byte ([ablations.class_weights]).  From n = 7 the
inputs are read raw and the ASCII bias leaves once per digit
([ablations.raw_digits]). Full symmetric tables multiply bias and output
constants on zero carriers ([ablations.constant_runs_by_multiplication]). Raw
lookup digits use five bits ([ablations.raw_five_execution_20261103]);
normalized digits retain six. While a leading input has a constant-zero side,
only the rest is stripped: that side indexes past the strip's bottom (a side-0
input reads negated) onto zero cells the tape grows on the left, when shorter;
a constant-zero quarter under the next two inputs, each read as matching its
side, indexes past the other three the same way.  Where the leading inputs
leave only two tables, one lookup finds which and a second, left of it, reads
that bit first, and so on down a chain (three random 5-input tables xored:
6,465 -> 1,727 chars). A table that at most 63 states answer races a loop over
the inputs (:func:`_walked`; two adjacent ones at n=12: 5,744 -> 294 chars), and one
over inputs already read, their halves in step
(:mod:`~esolangs.generation.held_walk`; two 6-bit numbers sharing a bit:
6,096 -> 387 chars).

Size:
    O(T): two ``>`` and on average one ``+`` or ``-`` per pair of rows, the
    rest O(n) plus walk strides; n=10 random 1847: 2,148 chars, n=10 and:
    281 chars.
    Constants: n+26+b chars, n+106+b commands in either rotation, b the answer.
    At n=16 a zero half takes 61,256 chars against 110,136 unfolded, a
    zero first quarter 85,865.

Decisions:
    A repeated block is not shared: a brainfuck copy is at least 19 commands
    a cell against 2.5 for an entry.
"""

from collections import Counter
from collections.abc import Callable, Sequence
from contextlib import suppress
from itertools import pairwise, product
from math import isqrt

from esolangs.generation.held_walk import held_walks
from esolangs.generation.helpers import (
    _ASCII_ZERO,
    _validate_truth_table,
    constant_span_test,
)
from esolangs.generation.lookup import constant_output, symmetric_outputs
from esolangs.generation.machine import Machine
from esolangs.generation.projection import (
    essential_inputs,
    input_weights,
    read_at,
    signed_sums,
    split_chains,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.tape_walk import (
    cancelled,
    walk_answer,
    walk_loop,
    walk_passes,
    walks,
)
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

#: Bits per digit of the index.  A digit's walk takes ``count**2 / 2`` moves,
#: so wider digits trade shorter walk text for quadratic run time.
_RADIX_BITS = 6

#: From this arity digits sum raw characters and shed the ASCII bias once per
#: digit.  The raw Horner doubles up to 255 a bit, so below it the proved
#: execution bound (n = 2..6) would break (n = 3 parity: 4,413 against 896).
_RAW_FROM = 7

#: The most states tried: padding a walk of 95 takes 6 s, and it loses.
_STATES = 63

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

    def emit_shortest(self, texts: tuple[str, ...]) -> None:
        """Emit the shortest fixed spelling at a boundary with no open seek."""
        assert not self._seeks
        options = []
        for text in texts:
            other = _Builder(self.cycle)
            other.rot = self.rot
            other.emit(_parse(text))
            options.append(other)
        best = min(options, key=lambda option: len(option.src))
        # A global rotation offset shifts every later seek and opcode equally,
        # so this boundary's new phase cannot change subsequent padding length.
        self.src.extend(best.src)
        self.rot = best.rot


def _constant(out: _Builder, run: str) -> None:
    """Add ``run`` using a zero carrier two cells above, leaving it zero."""
    if not run:
        return
    forms = [run]
    amount, op = len(run), run[0]
    if amount >= 16:
        root = isqrt(amount)
        for a, b in ((root, amount // root), (amount // 16, 16)):
            remainder = amount - a * b
            forms.append(">>" + "+" * a + "[<<" + op * b + ">>-]<<" + op * remainder)
    out.emit_shortest(tuple(forms))


def _groups(width: int, *, raw: bool = False) -> list[int]:
    """Bit counts of normalized base64 or raw base32 digits, lowest first.

    The short digit goes lowest: a digit's walk text is four strides, and
    its stride doubles per bit below it, so the former six-bit top digit spent 512
    characters on a 128-cell stride at n = 7 ([ablations.short_digit_low]).
    """
    # [ablations.raw_five_execution_20261103]: raw byte carries cost more
    # than their text; five-bit digits halve the triangular walk count.
    radix = 5 if raw else _RADIX_BITS
    short = [width % radix] if width % radix else []
    return short + [radix] * (width // radix)


def _strides(groups: list[int]) -> list[int]:
    """How far each digit's walk steps, in cells, lowest digit first."""
    out = []
    shift = 0
    for width in groups:
        out.append(2 << shift)
        shift += width
    return out


def _walk(stride: int, toward: str = "<", back: str = ">") -> str:
    """Brainfuck carrying the count under the pointer ``stride`` cells left per unit.

    Each step moves the count to the next carrier down and drops one, so it
    leaves the pointer ``stride * count`` cells lower on a zero carrier.
    """
    left, right = toward * stride, back * stride
    return f"[[-{left}+{right}]{left}-]"


def _strip(cells: Sequence[str]) -> str:
    """Brainfuck writing the cells two apart, ending past the last slot.

    Cell ``e`` sits at ``2 * (size - 1 - e)`` with a zero carrier above it;
    the pointer starts on cell 0's carrier.
    """
    size = len(cells)
    out = []
    at = 0  # the cell the pointer stands on
    for slot in range(size):
        if run := cells[size - 1 - slot]:
            out.append(">" * (2 * slot - at) + run)
            at = 2 * slot
    out.append(">" * (2 * size - 1 - at))
    return "".join(out)


def _units(table: str) -> list[str]:
    """One cell a row: an increment for a one."""
    return ["+" if bit == "1" else "" for bit in table]


def _paired(
    n: int,
    used: list[int],
    table: str,
    *,
    raw: bool,
    negated: frozenset[int] | None = None,
    carried: bool = False,
) -> str:
    """Brainfuck holding two rows a cell, as -1, 0, 1 or 2.

    A pair is the window at v + 1 of a de Bruijn word, so the last input
    reads the second answer by adding one to the cell the others select.
    Four nested loops then walk the word, flipping the answer on the carrier.
    A fold (``negated`` given) walks past the strip onto zeros, so there 00
    must be the pair at v = 0.
    """
    rows = [table[i : i + 2] for i in range(0, len(table), 2)]
    counts = Counter(rows)
    words = ("10011",) if negated is not None else ("00110", "01100", "11001", "10011")
    options = []
    for word in words:
        cell = dict(
            zip(map("".join, pairwise(word)), ("-", "", "+", "++"), strict=True)
        )
        cost = sum(len(cell[pair]) * count for pair, count in counts.items())
        options.append((cost + int(word[0]), word, cell))
    _, word, cell = min(options, key=lambda option: option[:2])
    *high, last = used
    groups = _groups(len(high), raw=raw)
    select = _select(
        last,
        high,
        groups,
        raw=raw,
        negated=negated or frozenset(),
        carried=carried,
    )
    # Six trips move the read's ASCII bias from the cell to the answer.
    unbias = ">>++++++[<<++++++++<-------->>>-]<<"
    flips = ("" if a == b else ">+<" if b == "1" else ">-<" for a, b in pairwise(word))
    walk = "".join("[-" + flip for flip in flips) + "]" * 4
    answer = "+" * int(word[0]) + "<+" + walk + ">."
    return (
        _strip([cell[row] for row in rows])
        + select
        + ",[-<+>]"
        + unbias
        + answer
        + ">,<" * (n - 1 - last)
    )


def _unbias(weight: int, *, raw: bool, low: int = 0) -> str:
    """The run correcting ``weight`` ASCII biases, or ``""`` when ``raw`` is off.

    Raw characters sum to ``48 * weight`` extra, mod 256: ``2**width - 1`` for a
    Horner digit, the input count for a plain sum. One shortest ``+``/``-``
    run per digit replaces the 48 ``-`` after every read ([ablations.raw_digits]).
    """
    if not (raw or low):
        return ""
    back = (-_ASCII_ZERO * weight * raw - low) % 256
    return "+" * back if back <= 128 else "-" * (256 - back)


def _read(*, raw: bool) -> str:
    """One input read, its bias removed unless the digit's run does it."""
    return "," if raw else "," + "-" * _ASCII_ZERO


#: One input read leaving its complement, ``49 - char``, on the carrier.
#: The cell above, beyond every entry the walk reads, holds the negation;
#: the bias goes here, so a raw digit's run skips this bit's weight.
_NEGATED_READ = ",[->-<]>" + "+" * (_ASCII_ZERO + 1) + "[-<+>]<"


def _select(
    n: int,
    used: list[int],
    groups: list[int],
    *,
    raw: bool,
    negated: frozenset[int] = frozenset(),
    carried: bool = False,
) -> str:
    """Brainfuck reading the inputs and walking to the entry they select.

    One digit at a time, highest first, accumulated by Horner's rule on the
    carrier under the pointer with the carrier above as scratch; each
    digit's walk runs before the next is read, so the reads need no pointer
    arithmetic.  An ignored input lands on the entry cell just above, which
    the pointer has passed for good.  The walks step ``2 * index`` cells down
    in total; the caller's one ``<`` reads the entry.
    """
    chosen = set(used)
    out = []
    cursor = 0
    for width, stride in zip(reversed(groups), reversed(_strides(groups)), strict=True):
        taken = 0
        biased = (1 << width) - 1
        while taken < width:
            if cursor not in chosen:
                out.append(">,<")
                cursor += 1
                continue
            read = "" if carried and not cursor else _read(raw=raw)
            if cursor in negated:
                read = _NEGATED_READ
                biased -= 1 << (width - 1 - taken)
            out.append(read if taken == 0 else f"[->>++<<]{read}>>[-<<+>>]<<")
            taken += 1
            cursor += 1
        out.append(_unbias(biased, raw=raw) + _walk(stride))
    out.append(">,<" * (n - cursor))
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
    raw = n >= _RAW_FROM
    # At one input the lookup already is the sum reader.
    plain = _unbias(len(used), raw=raw)
    lookups: list[tuple[str, str, str | None]] = [
        (
            table,
            _select(n, used, _groups(len(used), raw=raw), raw=raw),
            plain if n == 1 else None,
        )
    ]
    if (
        len(used) >= 2
        and (symmetric := symmetric_outputs(table, len(used))) is not None
    ):
        lookups.append((symmetric, _count(n, used, raw=raw), plain))
    else:
        for classed in signed_sums(input_weights(truth_table, n)):
            if len(classed.outputs) > 256:
                continue
            # Interchangeable inputs share a weight; the index must fit a byte.
            weights = [weight for weight in classed.weights if weight]
            lookups.append(
                (
                    classed.outputs,
                    _count(n, used, raw=raw, weights=weights, low=classed.low),
                    _unbias(sum(weights), raw=raw, low=classed.low),
                )
            )
    texts = []
    for entries, select, bias in lookups:
        out = _Builder(cycle)
        out.emit(_parse(_strip(_units(entries))))
        if bias is not None:
            # A count, also over the essential inputs alone, writes its bias
            # by multiplication ([ablations.constant_runs_by_multiplication]);
            # the generic lookup retains its separately admitted reader.
            walk = _walk(2)
            assert select.endswith(bias + walk)
            out.emit(_parse(select[: -(len(bias) + len(walk))]))
            _constant(out, bias)
            out.emit(_parse(walk))
            # The walk leaves a zero carrier above the selected bit.
            out.emit_shortest(("<" + "+" * _ASCII_ZERO + ".", "++++++[<++++++++>-]<."))
        else:
            out.emit(_parse(select + "<" + "+" * _ASCII_ZERO + "."))
        texts.append(out.text())
    if len(used) >= 2:
        out = _Builder(cycle)
        out.emit(_parse(_paired(n, used, table, raw=raw)))
        texts.append(out.text())
    texts += filter(
        None, (_folded(truth_table, cycle, quarter=q) for q in (False, True))
    )
    for text in _split(truth_table, n):
        out = _Builder(cycle)
        out.emit(_parse(text))
        texts.append(out.text())
    walked = [
        text
        for found, moved in walks(truth_table, n, _STATES)
        for text in _walked(found, moved, n)
    ]
    walked += [
        cancelled(f"{walk}>++++++[<++++++++>-]<.")
        for flat in (False, True)
        for numbered in held_walks(truth_table, n, states=_STATES, flat=flat)
        for walk in numbered
    ]
    best = min(map(len, texts))
    for text in walked:
        # Placing only pads: a walk already past the best cannot win.
        if len(text) >= best:
            continue
        out = _Builder(cycle)
        # A walk no padding places is left out of the race.
        with suppress(_UnplaceableError):
            out.emit(_parse(text))
            texts.append(out.text())
            best = min(best, len(texts[-1]))
    return min(texts, key=len)


def _walked(found: Machine, used: set[int], n: int) -> list[str]:
    """Brainfuck running a state machine, looped over the inputs and unrolled.

    The cells are :func:`~esolangs.generation.tape_walk.walk_loop`'s,
    ``"0"`` built in the first.  Unrolled, the loop's body is written ``n``
    times, for a machine whose loop no padding places.
    """
    loop = walk_loop(found)
    zero, count = ">++++++[<++++++++>-]<", ">>>>"
    answer = walk_answer(found) + "."
    texts = [zero + count + walk_passes(found, used, n) + answer]
    # An ignored input is read into the byte's cell, three left of the count.
    blocks = (loop[1:-1] if at in used else "<<<,>>>" for at in range(n))
    texts.append(zero + count + "".join(blocks) + answer)
    return [cancelled(text) for text in texts]


def _split(truth_table: str, n: int) -> list[str]:
    """Brainfuck looking up a bit, then each later table by the one before.

    Each lookup is laid out left of all the ones before wrote, and the one
    before's answer is moved to where it would read its first input
    (:func:`~esolangs.generation.projection.split_chains`).
    """
    raw = n >= _RAW_FROM
    programs = []
    for tables in split_chains(truth_table, n):
        stages = [
            _stages(
                table,
                len(table).bit_length() - 1,
                raw=raw,
                carried=at > 0,
                printed=at == len(tables) - 1,
            )
            for at, table in enumerate(tables)
        ]
        for first, *later in product(*stages):
            slots, code = first
            for other, text in later:
                # Past both strips: the walk's and the print's carriers.
                away = 2 * (slots + other) + 6
                carry = away - (2 * other - 1)
                move = "[-" + "<" * carry + "+" + ">" * carry + "]"
                code += move + "<" * away + text
                slots = other
            programs.append(code)
    return programs


def _stages(
    table: str, n: int, *, raw: bool, carried: bool, printed: bool
) -> list[tuple[int, str]]:
    """Return each lookup's strip size and brainfuck.

    Unless ``printed`` it stops with its answer under the pointer, as the next
    read would leave it: the digit where ``raw``, else the bit.
    """
    used = essential_inputs(table, n)
    values = read_at(table, used, n)
    select = _select(n, used, _groups(len(used), raw=raw), raw=raw, carried=carried)
    text = _strip(_units(values)) + select + "<"
    text += "+" * _ASCII_ZERO + "." if printed else "+" * (_ASCII_ZERO * raw)
    found = [(len(values), text)]
    if len(used) >= 2:
        text = _paired(n, used, values, raw=raw, carried=carried)
        if not printed:
            head, _, tail = text.rpartition(".")
            text = head + tail + "-" * (_ASCII_ZERO * (not raw))
        found.append((len(values) // 2, text))
    return found


def _folded(truth_table: str, cycle: str, *, quarter: bool = False) -> str | None:
    """Strip only the rows past each leading input's zero side.

    While one half of the span is constant zero, its input indexes with the
    zero side high (a side-0 input reads negated), so that side walks past
    the strip's bottom onto cells the tape grows on the left, all zero.  The
    rest's rows are the strip.  ``quarter`` then drops a constant-zero quarter
    of the rest under its next two inputs, each read as matching its side,
    so it indexes past the other three.  None when nothing folds.
    """
    n = _validate_truth_table(truth_table)
    constant = constant_span_test(truth_table)
    start, stop = 0, len(truth_table)
    negated: set[int] = set()
    depth = 0
    while not constant(start, stop):
        mid = (start + stop) // 2
        if constant(start, mid) and truth_table[start] == "0":
            negated.add(depth)
            start = mid
        elif constant(mid, stop) and truth_table[mid] == "0":
            stop = mid
        else:
            break
        depth += 1
    rest = truth_table[start:stop]
    if quarter:
        found = _zero_quarter(rest, n - depth)
        if found is None:
            return None
        entries, kept, sides = found
        negated |= {depth + j for j, side in enumerate(sides) if side == 0}
    elif not depth:
        return None
    else:
        kept = essential_inputs(rest, n - depth)
        entries = read_at(rest, kept, n - depth)
    used = [*range(depth), *(depth + k for k in kept)]
    raw = n >= _RAW_FROM
    groups = _groups(len(used), raw=raw)
    select = _select(n, used, groups, raw=raw, negated=frozenset(negated))
    programs = [_strip(_units(entries)) + select + "<" + "+" * _ASCII_ZERO + "."]
    # The last input must index the strip's rows, not a fold.
    if used[-1] > depth - 1 + 2 * quarter:
        programs.append(_paired(n, used, entries, raw=raw, negated=frozenset(negated)))
    texts = []
    for program in programs:
        out = _Builder(cycle)
        out.emit(_parse(program))
        texts.append(out.text())
    return min(texts, key=len)


def _zero_quarter(span: str, m: int) -> tuple[str, list[int], tuple[int, int]] | None:
    """Strip ``span`` without a constant-zero quarter under its first two inputs.

    Returns the other quarters' rows, ordered by whether each input matches
    that quarter's side, the inputs indexed (the two first), and the sides.
    """
    size = len(span) // 4
    constant = constant_span_test(span)
    if m < 3:
        return None
    for q in range(4):
        if span[q * size] == "0" and constant(q * size, (q + 1) * size):
            s, t = divmod(q, 2)
            order = sorted(range(4), key=lambda k: (k >> 1 == s, k & 1 == t))
            quarters = [span[k * size : (k + 1) * size] for k in order]
            # The fourth repeats the first, so it adds no essential input.
            filled = "".join([*quarters[:3], quarters[0]])
            kept = [0, 1, *(e for e in essential_inputs(filled, m) if e >= 2)]
            rows = read_at(filled, kept, m)
            return rows[: 3 * len(rows) // 4], kept, (s, t)
    return None


def _count(
    n: int,
    used: list[int],
    *,
    raw: bool,
    weights: list[int] | None = None,
    low: int = 0,
) -> str:
    """Brainfuck summing the essential bits on the carrier, then one walk.

    A symmetric table is indexed by that count ([ablations.symmetric_count]);
    an ignored input lands above, as in :func:`_select`.  ``weights`` adds
    each bit its weight over, for the answers from the sum ``low``.
    """
    weight = dict(zip(used, weights or [1] * len(used), strict=True))
    out = []
    for cursor in range(n):
        if cursor not in weight:
            out.append(">,<")
        elif cursor == used[0] and weight[cursor] == 1:
            out.append(_read(raw=raw))
        else:
            step = ("+" if weight[cursor] > 0 else "-") * abs(weight[cursor])
            out.append(f">{_read(raw=raw)}[-<{step}>]<")
    return "".join(out) + _unbias(sum(weight.values()), raw=raw, low=low) + _walk(2)


def rotfuck_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return rotfuck(request.table, rotation=request.options.text("rotation"))
