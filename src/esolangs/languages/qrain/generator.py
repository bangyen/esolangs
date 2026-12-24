"""Qrain Boolean programs from a flag tree or a word of answer flags.

Input ``k`` is read by ``,`` into cell ``2k`` as the queue ``b,0,0,0,1,1,0,0``
(the ASCII ``0``/``1``, low bit first) and its flag is cell ``2k + 1``; the
result R is cell ``2n``.  With the output queue empty ``+`` enqueues the
negation of the front bit, so a flag is raised by ``+`` on an empty cell and
cleared by ``-``, and ``+-`` flips a one-bit queue (R starts as ``0``, built
by ``++-``).  A node raises its flag, ``[-`` consumes a set bit (the next bit
is 0, so the loop exits) and clears the flag before the one-side; ``[-`` on
the flag runs the zero-side.  Repeated residuals defer through level flags
as in the other flag trees (``esolangs.generation.shared_flag``).

The first byte is read beside R instead (cell ``2n + 1``, Z) and split: its low
bit moves to cell 0 as ``1`` or an empty queue, and Z keeps the seven bits
``0,0,0,1,1,0,0`` either way, through a flag (cell ``2n + 2``).  The answer
byte is R then Z: ``.`` on each completes ``0``/``1``.

The tree races the complement's tree with R started at ``1`` (``+``, two
characters under ``++-``): NAND 412 to 202 characters at n=8.

Inputs the table cannot tell apart share a weight in a counted walk
(:func:`_counted`): each read steps the pointer 3 cells, and 3 more a unit
of its weight on a 1, so the position is a count a class and the output for
it is a fixed step away ([ablations.class_weights]).

Where the leading inputs leave only two tables, a tree finds which and a
second takes that bit for its first input (:func:`_split`).

A table a few states answer also races one loop over the inputs
(:mod:`.walk`; two adjacent ones at n=12: 626 -> 217 chars, contains 01011
1,699 -> 345, longest-run parity 7,675 -> 1,595).  Two numbers' bits are
taken in step from a queue that holds the first (a < b 1,205 -> 497).

Constants drain later bytes into one scratch queue, print a literal low bit,
then complete the answer from the first byte's fixed seven-bit tail.

Size:
    O(T) characters. A prefix can mark one word for a shared suffix to read
    ([ablations.word_flags_20261203]), walked back over once
    ([ablations.one_way_words]); n=4 parity: 95 chars.
    A counted walk over m interchangeable essential inputs is 17m+21
    characters and 2 a zero output; an ignored input is at most 5.
    Constants: n+10-2b characters and commands, b the answer.

Decisions:
    A tree cannot print Z unless its bits are fixed, and the tree consumes
    the first byte's low bit only when it is 1; the split frees that.
"""

from esolangs.generation.helpers import (
    _validate_truth_table,
    move_text,
)
from esolangs.generation.lookup import constant_output
from esolangs.generation.projection import (
    SignedSum,
    input_weights,
    signed_sums,
    split_tables,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.shared_block import repeated_block, repeated_blocks
from esolangs.generation.shared_flag import FlagDialect, flag_tree_body
from esolangs.languages.qrain.lookup import shorter_lookup
from esolangs.languages.qrain.walk import paired_walk, walked
from esolangs.runtime._program import Program


def _command_budget(n: int) -> int:
    """Return the execution ceiling the ledger states; shared bodies stay under it."""
    return 36 * n + 60


def _move(here: int, there: int) -> str:
    return move_text(here, there, ">", "<")


#: ``+`` on an empty flag raises it, ``-`` clears it; a leaf flips R.
_DIALECT = FlagDialect(
    _move, one="+", zero="-", opener="[", closer="]", decrement="-", leaf="+-"
)


def _reads(n: int) -> tuple[str, int]:
    """Read input ``k`` into cell ``2k`` and split the first byte's low bit off."""
    z, g = 2 * n + 1, 2 * n + 2
    parts = [_move(0, z), ","]
    pos = z
    for k in range(1, n):
        parts.append(_move(pos, 2 * k) + ",")
        pos = 2 * k
    # Split Z: G=1; a set bit leaves Z and clears G and raises cell 0; else G pops Z.
    for cell, code in (
        (g, "+"),
        (z, "[-"),
        (g, "-"),
        (0, "+"),
        (z, "]"),
        (g, "[-"),
        (z, "-"),
        (g, "]"),
    ):
        parts.append(_move(pos, cell) + code)
        pos = cell
    return "".join(parts), pos


def _tree(
    table: str, perm: tuple[int, ...], start: int, result: int, budget: int
) -> tuple[str, int]:
    """Return the shortest tree within ``budget``, and its worst command count."""
    shared = repeated_block(table)
    forms = []
    if shared is not None:
        forms.append(
            flag_tree_body(table, perm, start, result, shared=shared, dialect=_DIALECT)
        )
        blocks = repeated_blocks(table)
        if len(blocks) > 1:
            forms.append(
                flag_tree_body(
                    table, perm, start, result, shared_blocks=blocks, dialect=_DIALECT
                )
            )
    # No shared form lost to the plain tree in 65,536 n=4 tables or
    # 920 random n=4..8 tables; an over-budget form still falls back below.
    fits = [form for form in forms if form[1] <= budget]
    if fits:
        return min(fits, key=lambda form: len(form[0]))
    return flag_tree_body(table, perm, start, result, dialect=_DIALECT, fold_zero=True)


def _qrain_ordered(table: str, perm: tuple[int, ...], *, inverted: bool) -> str:
    """Emit the reads, R, the tree and the print.

    ``inverted`` starts R at ``1`` (``+``), so the tree prints ``table``'s complement.
    """
    n = _validate_truth_table(table)
    result, z = 2 * n, 2 * n + 1
    header, pos = _reads(n)
    header += _move(pos, result) + ("+" if inverted else "++-")
    tail = _move(result, z) + "."
    budget = _command_budget(n) - len(header) - len(tail) - 1
    best, cost = _tree(table, perm, result, result, budget)
    if cost > budget:  # pragma: no cover - the plain tree stays under the ceiling
        raise AssertionError("plain tree exceeds the execution ceiling")
    return header + best + "." + tail


def _split(table: str, n: int) -> list[str]:
    """Return the programs that look two halves up in turn.

    One tree leaves its answer in a cell past the reads' and a second tests
    that cell as it does an input's (:func:`~esolangs.generation.projection.
    split_tables`).  One over the execution ceiling is dropped.
    """
    result, z, bit = 2 * n, 2 * n + 1, 2 * n + 4
    tail = _move(result, z) + "."
    programs = []
    for m, first, rest in split_tables(table, n):
        program, pos = _reads(n)
        budget = _command_budget(n) - len(program) - len(tail) - 1
        for stage, perm, cell in (
            (first, tuple(range(m)), bit),
            (rest, (bit // 2, *range(m, n)), result),
        ):
            flipped = stage.translate(str.maketrans("01", "10"))
            forms = []
            for bits, init in ((stage, "++-"), (flipped, "+")):
                head = _move(pos, cell) + init
                body, cost = _tree(bits, perm, cell, cell, budget - len(head))
                forms.append((head + body, cost + len(head)))
            code, cost = min(forms, key=lambda form: len(form[0]))
            program, pos, budget = program + code, cell, budget - cost
        if budget >= 0:
            programs.append(program + "." + tail)
    return programs


def _counted(lookup: SignedSum) -> str:
    """Walk left 3 cells an essential read and 3 more a unit of a 1's weight.

    Three tracks: each read takes a fresh queue on the first, so the walk
    of a 1 ends on an empty one; the table sits on the second, its last
    entry at cell 0 and one index fewer every 3 cells; the third holds the
    last read's flag and, two cells right of a read, the ignored bytes
    before it or, for the last read, after it: every input is read before
    the answer prints.

    After the last read at cell p, its flag at p - 1: a 1 clears the flag
    and prints the answer its weight's walk past p - 2; a 0 leaves the flag
    to drop the byte's low bit and print the answer at p - 2.  The byte's
    seven-bit tail follows.

    A negative weight walks on a 0: a flag, cleared by a 1, walks instead.
    """
    weights, _, table = lookup
    *before, last = (i for i, weight in enumerate(weights) if weight)
    if weights[last] < 0:
        weights, table = tuple(-weight for weight in weights), table[::-1]
    sets = ">>>".join("+" if bit == "1" else "++-" for bit in reversed(table))
    body = "".join(
        f",[-{'<' * 3 * weight}]<<<"
        if weight > 0
        else f",<+>[-<->]<[-{'<' * (-3 * weight)}]<<"
        if weight
        else ">>,<<"
        for weight in weights[:last]
    )
    body += "," + ">>,<<" * (len(weights) - 1 - last)
    walk = 3 * weights[last]
    final = f"<+>[-<-{'<' * (walk + 1)}.{'>' * (walk + 2)}]<[->-<<.>]>."
    return sets + ">" * (3 * len(before) + 2) + body.replace("<<>>", "") + final


def qrain(truth_table: str) -> str:
    """Return a Qrain program for an MSB-first truth table.

    Every queue starts empty and the tape is unbounded both ways, so an
    opening move only relabels the cells: it is dropped.
    """
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        low = "+" if bit == "1" else "++-"
        return ",>" + "," * (n - 1) + ">" + low + ".<<-."
    flipped = truth_table.translate(str.maketrans("01", "10"))
    tree = min(
        _qrain_ordered(truth_table, tuple(range(n)), inverted=False),
        # R starting at 1 is 2 characters shorter than at 0.
        _qrain_ordered(flipped, tuple(range(n)), inverted=True),
        key=len,
    ).lstrip("<>")
    best = (shorter_lookup(truth_table, n, tree) if n >= 2 else tree).lstrip("<>")
    best = min([best, *(p.lstrip("<>") for p in _split(truth_table, n))], key=len)
    projected = input_weights(truth_table, n)
    # A lone essential input is its own count.
    lone = len(projected.table) == 2
    plain = SignedSum(projected.weights, 0, projected.table)
    for counted in [plain] if lone else signed_sums(projected):
        best = min(best, _counted(counted), key=len)
    loops = [walked(truth_table)]
    if n % 2 == 0:
        loops.append(paired_walk(truth_table, n))
    return min([best, *filter(None, loops)], key=len)


def qrain_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return qrain(request.table)
