"""Inject Boolean program generator: a decision tree of ``skipq`` tests.

The only state is label-blocks and the only test is ``skipq X Y`` (textual
equality).  Each bit is read up front (one ``readto``); at depth ``d`` the node
tests input ``d`` with ``skipq INPUT ZERO``, which
skips the ``1``-subtree block when the bit is ``0``.  A leaf sends the zero or
one block and escapes.  The only forward jump is ``skip``'s first clause (a
bare ``skip`` inside a block loops back), so every escape is a ``skip``-family
command then a label opening a block.  A guarded block is entered by drifting
in, so each leaf jumps over an escape block spanning every remaining
executable line (the clause-1 landing line executes) into the inert tail;
blocks may overlap, so each leaf has its own escape label.  Above n=1
the shared tree races a loop that halves the table string by each input
(:func:`_inject_loop`), and from n=5 a halving with one ``inject`` pair a
level, which projects ignored inputs; all build in O(T).  A table symmetric
in all its inputs races that loop without the halving, a one dropping the
first of its answers by count (:func:`_inject_counted`), or its class's
weight in them (:func:`_inject_classes`).  Where the leading inputs leave
only two tables, the loop finds which and takes that answer for the second's
first input (:func:`_inject_split`).  A table that at most 127 states answer
races a loop that moves a state letter (:func:`_inject_walk`; two adjacent
ones at n=12: 830 -> 141 chars), and one that moves it by a bit of each half
(:func:`_inject_step`; a shared bit: 699 -> 194).

Size:
    At most T + 92 characters from n=2 (the loop), and from n=8 several rows
    a symbol;
    n=8 constant zero: 92 chars; n=8 parity: 101 chars, n=8 and: 101 chars;
    n=4 random 1847: 108 chars,
    n=10 random 1847: 480 chars, n=12 random 1847: 1,023 chars.

Decisions:
    A subtree repeated at its level is written once, at its last occurrence,
    and each earlier one is a ``skip`` over a block closing just before it
    (jumps run forward only): n=4, all 65,536 tables, none longer
    ([ablations.subtree_sharing]).  The tree, which folds constant and
    repeated subtrees, wins structured ones ([ablations.shared_tree_race_20261203]);
    the loop wins random ones from n=2 ([ablations.input_loop_20261217]).
    A node whose halves agree is passed over.
    Counted regex repetition uses the spec-permitted optional Python feature
    ([ablations.counted_repetition]).
"""

import string
from collections.abc import Iterator

from esolangs.generation.grid import grid_width
from esolangs.generation.helpers import _validate_truth_table, short_name, subtree_ids
from esolangs.generation.lookup import symmetric_outputs
from esolangs.generation.machine import Machine, paired
from esolangs.generation.projection import (
    SignedSum,
    WeightedLookup,
    essential_inputs,
    input_weights,
    read_at,
    signed_sums,
    split_tables,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.tape_walk import walks
from esolangs.generation.wrap import balance_score
from esolangs.runtime._program import Program

__all__ = ["inject"]


_ALPHABET = string.ascii_letters
_CONSTANTS = {"o", "t", "z"}


class _Names:
    """Hand out globally unique short labels and retain escape order."""

    def __init__(self, n: int) -> None:
        self.next = 0
        self.inputs = [self.fresh() for _ in range(n)]
        self.escapes: list[str] = []

    def fresh(self) -> str:
        """Return the next label not reserved for an answer constant."""
        while (name := short_name(self.next, _ALPHABET)) in _CONSTANTS:
            self.next += 1
        self.next += 1
        return name


def _leaf(bit: str, escape: str) -> list[str]:
    """Emit a leaf: send the answer's constant block, then jump clear.

    ``skip`` then ``escape``'s opening delimiter carries control past its close.
    """
    return [f"send {'o' if bit == '1' else 'z'}", "skip", f"{escape};"]


def _tree(table: str, depth: int, n: int, names: _Names) -> list[str]:
    """Emit the decision tree for ``table``, testing input ``depth`` first.

    ``names`` records escape labels, closing order.
    A subtree repeated at its level is written at its last occurrence in the
    text; each earlier one is a ``skip`` over a block that closes just before
    it.  A constant subtree is a leaf, and a node whose halves agree is passed
    over for its zero half.
    """
    ids = subtree_ids(table)

    def canonical(level: int, block: int) -> tuple[int, int]:
        while (
            level < n
            and ids[level][block] >= 2
            and ids[level + 1][2 * block] == ids[level + 1][2 * block + 1]
        ):
            level, block = level + 1, 2 * block
        return level, block

    # Text order is the node, its one-subtree, then its zero-subtree.
    last: dict[int, tuple[int, int]] = {}

    def scan(level: int, block: int) -> None:
        level, block = canonical(level, block)
        last[ids[level][block]] = (level, block)
        if ids[level][block] >= 2:
            scan(level + 1, 2 * block + 1)
            scan(level + 1, 2 * block)

    scan(depth, 0)
    closes: dict[int, list[str]] = {}

    def walk(level: int, block: int) -> list[str]:
        level, block = canonical(level, block)
        key = ids[level][block]
        if last[key] != (level, block):
            label = names.fresh()
            closes.setdefault(key, []).append(f"{label};")
            return ["skip", f"{label};"]
        lines = closes.get(key, [])
        if key < 2:
            escape = names.fresh()
            names.escapes.append(escape)
            return [*lines, *_leaf(str(key), escape)]
        label = names.fresh()
        ones = walk(level + 1, 2 * block + 1)
        zeros = walk(level + 1, 2 * block)
        return [
            *lines,
            f"skipq {names.inputs[level]} z",
            f"{label};",
            *ones,
            f"{label};",
            *zeros,
        ]

    return walk(depth, 0)


def _reads(names: _Names) -> list[str]:
    """One ``readto`` per input."""
    return [f"readto {name}" for name in names.inputs]


def _data(names: _Names, table_line: str | None) -> list[str]:
    """Table ``t`` (unless ``None``), constants ``z``/``o``, input blocks: inert tail.

    Every block that ``readto``/``inject`` resizes sits after all executed
    code, so the pointer is unaffected whether or not it moves with resized
    text (the wiki is silent).
    """
    lines = [] if table_line is None else ["t;", table_line, "t;"]
    lines += ["z;", "0", "z;", "o;", "1", "o;"]
    return lines + [f"{name};\n{name};" for name in names.inputs]


def _half_pattern(half: int) -> str:
    """Match exactly half characters without overflowing Python's repeat count."""
    # Python's repeat count is unsigned 32-bit; its maximum is reserved.
    # Split at the largest representable power of two instead of capping arity.
    chunk = 1 << 31
    full, tail = divmod(half, chunk)
    pattern = f".{{{chunk}}}" * full
    if tail:
        counted = f".{{{tail}}}"
        pattern += counted if len(counted) < tail else "." * tail
    return pattern


def _halve(names: _Names, halvings: list[tuple[int, str]]) -> list[str]:
    """Narrow ``t`` by each ``(half, input name)``: a zero keeps the front half."""
    lines: list[str] = []
    for half, input_name in halvings:
        one = names.fresh()
        zero = names.fresh()
        # Counted repetition is licensed as an optional regex feature; Python
        # supports it. Keep literal dots where their spelling is shorter.
        pattern = _half_pattern(half)
        # A zero skips the prefix deletion; a one skips the suffix deletion.
        lines += [
            f"skipq {input_name} z",
            f"{one};",
            "inject t=^" + pattern + "/",
            f"{one};",
            f"skipq {input_name} o",
            f"{zero};",
            "inject t=" + pattern + "$/",
            f"{zero};",
        ]
    return lines


def inject(truth_table: str, width: int | None = None) -> str:
    """Build an Inject program computing ``truth_table``.

    Reads ``n`` lines and writes the entry plus a newline.  The split order
    is input order (the greedy order never departs from identity at n=4,
    so no reorder saving arises).
    Width selects a chunked lookup with an O(n) floor; complete commands
    never split.
    """
    return _program(truth_table, width)


def _program(
    truth_table: str, width: int | None = None, *, balance: bool = False
) -> str:
    """Race the walk of a state machine, if one answers, against the rest."""
    program = _routed(truth_table, width, balance=balance)
    if truth_table.count(truth_table[0]) == len(truth_table):
        return program
    n = len(truth_table).bit_length() - 1
    for walk in _walks(truth_table, n):
        if balance:
            program = min(program, walk, key=balance_score)
        elif width is None or grid_width(walk) <= width:
            program = min(program, walk, key=len)
    return program


def _routed(truth_table: str, width: int | None, *, balance: bool) -> str:
    n = _validate_truth_table(truth_table)
    constant = truth_table.count(truth_table[0]) == len(truth_table)
    lookup = None
    if constant:
        # [ablations.constant_table_audit_20261101]: one scratch block, inert tail.
        program = "readto a\n" * n + f"send z\nz;\n{truth_table[0]}\nz;\na;\na;"
    elif len(truth_table) <= 16:
        program = min(
            _inject_ordered(truth_table, n), _inject_loop(truth_table), key=len
        )
        if (counted := _inject_counted(truth_table, n)) is not None:
            program = min(program, counted, key=len)
    else:
        lookup = input_weights(truth_table, n)
        halving = _inject_halving(lookup)
        # The shared tree folds constant and repeated subtrees; it builds
        # in O(T) and wins on structured tables, the loop on random, the
        # halving where projecting ignored inputs outweighs its tests.
        program = min(
            halving,
            _inject_loop(truth_table),
            _inject_ordered(truth_table, n),
            key=len,
        )
        if (counted := _inject_counted(truth_table, n)) is not None:
            program = min(program, counted, key=len)
        summed = map(_inject_classes, signed_sums(lookup))
        program = min([program, *summed], key=len)
        for split in _inject_split(truth_table, n):
            fits = width is None or grid_width(split) <= width
            if fits and len(split) < len(program):
                program = split
        if balance:
            # The loop is already square: n=5 table 10011111...0101 ships
            # side 32 by default and 130 through the halving.
            return _balance(lookup, program, halving)
    if balance:
        return _balance(lookup or input_weights(truth_table, n), program)
    if width is None or constant:
        return program
    widest = grid_width(program)
    if widest <= width:
        return program
    banded = _inject_banded(lookup or input_weights(truth_table, n))
    return banded if grid_width(banded) < widest else program


def _inject_banded(lookup: WeightedLookup, *, square: bool = False) -> str:
    """Select an O(m)-bit chunk of the ``m`` essential inputs, then halve it.

    ``square`` sizes the chunk to ``2**((m + 4) // 2)`` characters, so chunk
    width and the tree's line count both grow as ``sqrt(T)``.
    Ignored inputs are read and never tested (see :func:`_inject_halving`).
    """
    weights, table = lookup
    n = len(weights)
    essential = [i for i, weight in enumerate(weights) if weight]
    m = len(essential)
    # >= m rows per chunk amortize O(m)-letter unique labels over the table.
    low = min(m, (m - 1).bit_length())
    if square:
        low = min(m, (m + 4) // 2)
    high = m - low
    names = _Names(n)
    lines = _reads(names)

    def walk(start: int, stop: int, level: int) -> None:
        if level == high:
            escape = names.fresh()
            names.escapes.append(escape)
            lines.extend(["inject t=^.*$/" + table[start:stop], "skip", f"{escape};"])
            return
        middle = (start + stop) // 2
        block = names.fresh()
        lines.extend([f"skipq {names.inputs[essential[level]]} z", f"{block};"])
        walk(middle, stop, level + 1)
        lines.append(f"{block};")
        walk(start, middle, level + 1)

    # Every leaf escapes the remaining tree to the same low-input postlude.
    walk(0, len(table), 0)
    lines.extend(f"{escape};" for escape in names.escapes)
    lines += _halve(
        names,
        [(1 << (m - d - 1), names.inputs[essential[d]]) for d in range(high, m)],
    )
    lines.append("send t")
    return "\n".join([*lines, *_data(names, "0")])


def _inject_halving(lookup: WeightedLookup) -> str:
    """Select one table character with linear total regex text.

    An input's halving is its weight; an ignored input, weight 0, is read
    and never tested, and the table is indexed by the rest.
    """
    weights, projected = lookup
    names = _Names(len(weights))
    lines, text = _packed(projected)
    lines += _reads(names)
    lines += _halve(
        names, [(h, i) for h, i in zip(weights, names.inputs, strict=True) if h]
    )
    lines.append("send t")
    return "\n".join([*lines, *_data(names, text)])


#: Most rows a symbol stands for: a packed literal carries at most 8 bits.  Up
#: to five rows the characters from ``_`` to ``~`` do; U+4E00 starts a longer
#: run of assigned letters.
_WIDEST = 8


def _gray_class(bits: int, at: int, first: int) -> str:
    """Return the symbols whose Gray code has bit ``at``, as a regex class body.

    Symbol v stands for ``v ^ v >> 1``, whose bit ``at`` is set on one run of
    ``2**(at + 1)`` in each ``2**(at + 2)``: half the runs of a binary code.
    """
    run, size = 2 << at, 1 << bits
    parts = []
    for start in range(run // 2, size, 2 * run):
        stop = min(start + run, size) - 1
        low, high = chr(first + start), chr(first + stop)
        parts.append(low + "-" * (stop - start > 1) + high * (stop > start))
    return "".join(parts)


def _packed(bits: str, size: int = 0) -> tuple[list[str], str]:
    """Return lines that expand block ``t``, and its text at ``size`` bits a symbol.

    The default size is the shortest.
    Every symbol, a non-digit, gets ``size`` zeros in front, then one line a
    bit turns its zero into a one.  Bits past the last whole symbol stay.
    """
    size = size or min(
        range(1, _WIDEST + 1), key=lambda size: _packed_length(len(bits), size)
    )
    if size == 1:
        return [], bits
    first = ord("_") if size <= 5 else 0x4E00
    lines = [rf"inject t=(\D)/{'0' * size}\1"]
    lines += [
        rf"inject t=0({'.' * at}[{_gray_class(size, at, first)}])/1\1"
        for at in range(size - 1, -1, -1)
    ]
    lines.append(r"inject t=\D/")
    whole = len(bits) - len(bits) % size
    text = []
    for start in range(0, whole, size):
        # Undo ``v ^ v >> 1`` from the top bit down.
        value = 0
        for bit in bits[start : start + size]:
            value = 2 * value + (int(bit) ^ value & 1)
        text.append(chr(first + value))
    return lines, "".join(text) + bits[whole:]


def _packed_length(rows: int, size: int) -> int:
    """Return the characters ``rows`` take at ``size`` a symbol, expansion included."""
    lines, _ = _packed("", size)
    return rows // size + rows % size + sum(len(line) + 1 for line in lines)


def _inject_loop(truth_table: str) -> str:
    """One loop reads every input and halves ``t`` by it, until EOF.

    ``readto c`` fills block ``c`` with the bit, which ``inject`` rewrites
    into the command ``inject t=^.{bit}/``; run in place, it drops the
    first character on a one, then ``(.).?`` keeps every other character.
    So the first input picks the low position bit: ``t`` holds row ``r`` at
    ``r``'s bit reversal.  The read past the last input empties ``c``, the
    command with it, and ``skipif c`` falls out of the loop to ``send t``.
    Symbols of several rows each are expanded first ([ablations.packed_rows]).
    """
    lines, text = _packed(_bit_reversed(truth_table))
    return "\n".join(
        [
            *lines,
            "L;",
            "readto c",
            r"inject c=(.+)/inject t=^.{\1}/",
            "c;",
            "c;",
            r"inject t=(.).?/\1",
            "skipif c",
            "L;",
            "send t",
            "t;",
            text,
            "t;",
        ]
    )


def _bit_reversed(table: str) -> str:
    """Return ``table`` with each row at its index's bit reversal."""
    n = len(table).bit_length() - 1
    return "".join(table[int(format(p, f"0{n}b")[::-1], 2)] for p in range(1 << n))


def _inject_split(truth_table: str, n: int) -> list[str]:
    r"""Return the loops that look two halves up in turn.

    ``t`` holds the second table, a comma and the first
    (:func:`~esolangs.generation.projection.split_tables`), and the loop of
    :func:`_inject_loop` halves what follows the comma, or all of ``t``
    once it is gone.  When one character follows it, that answer halves the
    second table as an input would, and leaves with the comma.
    """
    programs = []
    for _m, bit, rest in split_tables(truth_table, n):
        first = _bit_reversed(bit)
        lines, text = _packed(_bit_reversed(rest) + first)
        programs.append(
            "\n".join(
                [
                    *lines,
                    f"inject t=(?=.{{{len(first)}}}$)/,",
                    "L;",
                    "readto c",
                    r"inject c=(.+)/inject t=(?<![^,]).{\1}(?!.*,)/",
                    "c;",
                    "c;",
                    r"inject t=(\d)\d(?!\d*,)/\1",
                    "inject t=^.(?=.*,1$)/",
                    r"inject t=(\d)\d(?=\d*,\d$)|,\d$/\1",
                    "skipif c",
                    "L;",
                    "send t",
                    "t;",
                    text,
                    "t;",
                ]
            )
        )
    return programs


def _inject_classes(counted: SignedSum) -> str:
    r"""Return the counting loop over inputs that interchange within classes.

    ``t`` is a letter an input naming its class, a mark, and the answers by
    weighted sum.  Each pass takes a letter off, and a one takes the class's
    weight in answers off as well.  A negative weight's go on a zero: the
    mark is then a 0 for a lookbehind.  The first left is sent.  Two classes
    of six at n=12: 1,023 -> 185 chars.
    """
    weights, _, table = counted
    letters = {w: _ALPHABET[at] for at, w in enumerate(dict.fromkeys(weights))}
    mark, front = ("0", ".*?0") if min(weights) < 0 else (",", ".*,")
    arms, kept, group = [], "", 1
    for weight, letter in letters.items():
        kept += rf"\\{group}"
        arm, group = f"^{letter}({front})", group + 1
        if weight < 0:
            arm += rf"(?:(?<=\1).{{{-weight}}}|)"
        elif weight == 1:
            arm += r".{\1}"
        elif weight:
            arm, group = arm + rf"(.{{{weight}}}){{\1}}", group + 1
        arms.append(arm)
    return "\n".join(
        [
            "L;",
            "readto c",
            rf"inject c=(.+)/inject t={'|'.join(arms)}/{kept}",
            "c;",
            "c;",
            "skipif c",
            "L;",
            rf"inject t={mark}(.).*/\1",
            "send t",
            "t;",
            "".join(letters[weight] for weight in weights) + mark + table,
            "t;",
        ]
    )


def _inject_counted(truth_table: str, n: int) -> str | None:
    """One loop drops an answer by count for each one read, or None.

    The loop of :func:`_inject_loop` without its halving: ``t`` holds the
    answers by count, a one drops the first, and the first left is sent.
    The loop reads every input alike, so the table must be symmetric in all
    of them.  Majority at n=12: 1,023 -> 99 chars.
    """
    counts = symmetric_outputs(truth_table, n)
    if counts is None or n < 2:
        return None
    return "\n".join(
        [
            "L;",
            "readto c",
            r"inject c=(.+)/inject t=^.{\1}/",
            "c;",
            "c;",
            "skipif c",
            "L;",
            r"inject t=(.).*/\1",
            "send t",
            "t;",
            counts,
            "t;",
        ]
    )


def _walks(table: str, n: int) -> Iterator[str]:
    """Yield walks an input a move, then one an input of each half."""
    for found, used in walks(table, n):
        # The loop runs to the end of input, so only leading reads can be dropped.
        if used == set(range(n - len(used), n)):
            yield _inject_walk(found, n - len(used))
    first = essential_inputs(table, n)[0]
    left = n - first
    if left % 2 or left < 4:
        return
    if joined := paired(read_at(table, list(range(first, n)), n), left):
        yield _inject_step(joined, left // 2, first)


def _inject_step(found: Machine, half: int, dropped: int) -> str:
    r"""One loop moves a state on two inputs, the first read ``half`` reads ago.

    The line ``t`` is the state, a queue of the last ``half + 1`` inputs, at
    first dashes, and ``abst`` where inputs ``a`` and ``b`` move ``s`` to ``t``.
    A pass moves the state by the queue's ends, drops its first and reads one
    more.  A state that stays put needs no entry, nor do the dashes.
    """
    names = _state_names(found)
    entries = [
        f"{pair:02b}{name}{names[to]}"
        for pair, moves in enumerate(found.moves)
        for name, to in zip(names, moves, strict=True)
        if to is not None and names[to] != name
    ]
    return "\n".join(
        [
            *["readto c"] * dropped,
            "L;",
            rf"inject t=^(.)(.)(?=.{{{half - 1}}}(.).*?\2\3\1(.))/\4\2",
            r"inject t=^(.)./\1",
            "readto c",
            rf"inject c=(.+)/inject t=^.{{{half + 1}}}/\\g<0>\1",
            *_LOOP_END,
            names[found.start] + "-" * (half + 1) + "".join(entries) + _answers(found),
            "t;",
        ]
    )


#: Runs the command written from the input while there is one, then shows the
#: state's answer.  The block ``t`` starts on the line after.
_LOOP_END = [
    "c;",
    "c;",
    "skipif c",
    "L;",
    r"inject t=^(.)(?=.*?=\1(.)).*/\2",
    "send t",
    "t;",
]


def _state_names(found: Machine) -> list[str]:
    """Name each state: a letter, then any but a digit, ``=`` or a line break."""
    return [
        _ALPHABET[at] if at < len(_ALPHABET) else chr(0x100 + at)
        for at in range(len(found.answers))
    ]


def _answers(found: Machine) -> str:
    """Return ``=sa`` for each state ``s`` of answer ``a``."""
    return "".join(
        f"={name}{int(answer)}"
        for name, answer in zip(_state_names(found), found.answers, strict=True)
        if answer is not None
    )


def _inject_walk(found: Machine, dropped: int = 0) -> str:
    r"""One loop reads every input and moves a state, the first letter of ``t``.

    Behind it, ``0sx`` and ``1sy`` are state ``s``'s moves and ``=sa`` its
    answer; a state that stays put needs no entry, as no match leaves ``t``.
    """
    names = _state_names(found)
    entries = [
        f"{bit}{name}{names[to]}"
        for bit, moves in enumerate(found.moves)
        for name, to in zip(names, moves, strict=True)
        if to is not None and names[to] != name
    ]
    return "\n".join(
        [
            *["readto c"] * dropped,
            "L;",
            "readto c",
            r"inject c=(.+)/inject t=^(.)(?=.*?\1\\1(.))/\\2",
            *_LOOP_END,
            names[found.start] + "".join(entries) + _answers(found),
            "t;",
        ]
    )


def _inject_ordered(truth_table: str, n: int) -> str:
    """Emit the input-order Inject program; see :func:`inject`."""
    names = _Names(n)
    body = [f"readto {names.inputs[d]}" for d in range(n)]
    body += _tree(truth_table, 0, n, names)

    # Each escape block spans every later executable line, so the closes
    # follow the tree, in order of issue, ahead of the constants.
    tail = [f"{escape};" for escape in names.escapes]

    # ``z`` is also every node's comparison operand; after the closes, so no
    # escape lands inside the constants.  The input blocks start empty:
    # ``readto`` fills them.
    return "\n".join([*body, *tail, *_data(names, None)])


def _balance(lookup: WeightedLookup, *defaults: str) -> str:
    """Race both banded lookups against the default by area.

    The narrow chunk wins at n=3..4 (``[ablations.balance_banded]``); the
    square one keeps balanced area O(T) (``[ablations.balance_square_chunk]``).
    """
    return min(
        *defaults,
        _inject_banded(lookup),
        _inject_banded(lookup, square=True),
        key=balance_score,
    )


def inject_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return _program(request.table, request.width, balance=request.balance)
