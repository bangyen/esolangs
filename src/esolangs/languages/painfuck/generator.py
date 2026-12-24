"""Painfuck Boolean program generator: streamed, shared or looked up.

The streaming tree reads at each split. A set bit takes the arm that prints
and halts before its closing bracket. A zero skips to the other arm
([ablations.streaming_tree]).
The shared tree loads the inputs before dispatch. ``i`` reads and
``o`` prints a *number*, so the ASCII offset brainfuck pays twice per
program (49% of its characters at ``n == 4``, 70% at ``n == 2``) vanishes.
``r`` moves two right, the cell layout's stride.  Bit ``k`` sits in cell
``2k``, its flag in ``2k + 1``: a node sets the flag, tests the bit and clears
the flag inside, then tests the flag for the zero side, so exactly one side
fires and both cells end zero. A known-zero child needs no flag; OR/NOR
negate each tested bit and use a single guarded chain. The tree answer is
in cell ``2n``, printed
once.  Repeated residuals share through level flags or banks, admitted under a
command bound; inline text stays a candidate; the tree is also built for the
complement, with the result preset to 1 and cleared at each leaf, and the
shorter kept.  An affine table sums its bits and prints the sum mod 2
([ablations.parity_sum]); a symmetric table, or one with inputs it cannot
tell apart, a weight a class, sums them too and
steps a preset answer through nested loops by count (:func:`_counted`),
shorter on 503 of 510 symmetric tables at n=8.  A negative weight is taken off
a sum that starts at all of them.  From five inputs
:mod:`.lookup` packs four answers a cell ([ablations.word_lookup]).  Where the
leading inputs leave only two tables, one lookup finds which and a second
reads that bit first (:func:`_split`).
A rest that splits again takes another.
Where few states read the inputs one at a time, a loop walks them
(:mod:`.walk`): n=12 two adjacent ones 631 -> 74 chars, or over inputs held
first, two numbers' halves in step (:mod:`.held`): a shared bit 1,069 -> 114.

Size:
    Worst 7T/2 - 4 chars at n = 2..4, then at most T + 5n + 30.
    n=10 parity: 61 chars, n=10 random 1847: 922 chars.
    The OR/NOR chain costs 13n+4 / 13n chars from n=2 (unary: 2 / 4)
    ([ablations.zero_guarded_single_branch_trick]).
    Constants: sum(d[k]*(k+1)) + 2 + 2b chars, d the base-seven digits of n.
    First half's count above the second's, twelve inputs: 2,111 -> 138 chars.
"""

from collections.abc import Sequence
from itertools import pairwise

from esolangs.generation.algebraic import affine_form
from esolangs.generation.helpers import (
    _validate_truth_table,
    subtree_ids,
)
from esolangs.generation.projection import (
    counted_lookup,
    essential_inputs,
    input_weights,
    signed_lookups,
    split_chains,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.shared_block import (
    FoldedTree,
    repeated_bank,
    repeated_block,
    repeated_mixed_bank,
)
from esolangs.generation.shared_flag import FlagDialect, flag_tree_body
from esolangs.languages.painfuck.held import held_walks
from esolangs.languages.painfuck.interpreter import _CYCLES
from esolangs.languages.painfuck.lookup import word_lookup
from esolangs.languages.painfuck.walk import walk_programs
from esolangs.runtime._program import Program

__all__ = ["painfuck"]


def _encode(code: str) -> str:
    """Pre-shift ``code`` so the interpreter's trans table recovers it.

    Each command is rotated ``k`` steps *back* along its own cycle, ``k``
    the number of commands emitted so far, inverting :func:`_translate`.
    """
    out: list[str] = []
    k = 0
    for char in code:
        for cycle in _CYCLES:
            position = cycle.find(char)
            if position != -1:
                out.append(cycle[(position - k) % len(cycle)])
                k += 1
                break
        else:  # pragma: no cover - every emitted command is in a cycle
            raise ValueError(f"Painfuck command {char!r} is not in a cycle")
    return "".join(out)


def _reach(start: int, target: int) -> str:
    """Move from ``start`` to ``target`` with ``r`` (+2) and ``l`` (-1).

    Rightward is two cells a character, so an odd gap overshoots by one
    and steps back; leftward is one cell a character.
    """
    delta = target - start
    if delta < 0:
        return "l" * -delta
    return "r" * ((delta + 1) // 2) + ("l" if delta % 2 else "")


def painfuck(truth_table: str) -> str:
    """Return a Painfuck program for an MSB-first ``2**n`` truth table."""
    n = _validate_truth_table(truth_table)
    first = truth_table[0]
    count = truth_table.count(first)
    if count == len(truth_table):
        return _constant(n, int(first))
    if n <= 4:
        # All 65,536 four-input tables and all smaller tables kept the stream.
        return _stream_tree(truth_table, subtree_ids(truth_table))
    walked = [*walk_programs(truth_table, n), *held_walks(truth_table, n)]
    walked = [_encode(code) for code in walked]
    if count == 1:
        stream = _stream_tree(truth_table, subtree_ids(truth_table))
        chain = _zero_chain(n, disjunction=first == "0")
        return min(stream, chain, *walked, key=len)
    analysis = FoldedTree.build(truth_table)
    stream = _stream_tree(truth_table, analysis.ids)
    tree = _painfuck_ordered(truth_table, tuple(range(n)), analysis)
    candidates = [stream, tree, *walked]
    if (form := affine_form(truth_table, n)) is not None:
        candidates.append(_parity_sum(form.bias, form.coefficients))
    candidates += map(_encode, _indexed(truth_table, n))
    candidates += map(_encode, map(_split, split_chains(truth_table, n)))
    return min(candidates, key=len)


def _indexed(truth_table: str, n: int) -> list[str]:
    """Return the programs that index stored answers, the packed words last."""
    used = essential_inputs(truth_table, n)
    projected = input_weights(truth_table, n)
    # A lone essential input is its own count.
    counted = projected if len(used) == 1 else counted_lookup(projected)
    lookups = [counted, *signed_lookups(projected)]
    forms = [_counted(found.table, found.weights) for found in lookups if found]
    if len(used) >= 2:
        forms.append(word_lookup(truth_table, n))
    return forms


def _split(tables: Sequence[str]) -> str:
    """Leave each table's answer in cell 0, which the next one reads first.

    What came before runs right of cell 0: ``r`` and its repeats step over its
    word after each ``d``, and a loop carries its answer home from an unknown
    cell (:func:`~esolangs.generation.projection.split_chains`).
    """
    found = min(_indexed(tables[0], _validate_truth_table(tables[0])), key=len)
    for before, table in pairwise(tables):
        over = "r"
        # ``t`` runs repeat to 3^k - 1 cells; four answers fill a word's cell.
        cells = len(before) // 4 + _MARGIN
        while 3 ** len(over) - 1 < cells:
            over += "t"
        *counts, words = _indexed(table, _validate_truth_table(table))
        # A count reads two right of its sum.
        forms = ["ll" + form for form in counts] + [words]
        second = min((form.replace("i", "", 1) for form in forms), key=len)
        first = found.removesuffix("o").replace("d", "d" + over)
        found = over + first + "adpsrlbd" + second
    return found


#: Cells :func:`_split` keeps clear of its first word, for its own frame.
_MARGIN = 6


def _last_pair(pair: str) -> str:
    """Read the last bit and print its image. On bits, ph sets one and sk negates."""
    zero, one = pair[0], pair[1]
    if zero == one:
        change = "ph" if zero == "1" else "z"
    else:
        change = "sk" if zero == "1" else ""
    return "i" + change + "o"


def _last_two(table: str) -> str:
    zero, one = table[:2], table[2:]
    if zero == one:
        return "i" + _last_pair(zero)
    if zero[0] == zero[1] and one[0] == one[1]:
        # Preserve the first bit at the origin while reading the second.
        return "irid" + ("sk" if zero[0] == "1" else "") + "o"
    branch = "ia" + _last_pair(one) + "eb" + _last_pair(zero)
    ones = table.count("1")
    if ones == 2:
        return branch
    # A singleton or its complement is a conjunction of two signed inputs.
    # When the first literal is false, v routes the next read into scratch.
    index = table.index("1" if ones == 1 else "0")
    product = "i" + "sk" * (index < 2) + "vri" + "sk" * (index % 2 == 0)
    product += "d" + "sk" * (ones == 3) + "o"
    return min(branch, product, key=len)


def _stream_tree(table: str, ids: tuple[tuple[int, ...], ...]) -> str:
    """Read at each split. The one arm halts before its loop can repeat."""
    n = len(ids) - 1
    parts: list[str] = []

    def emit(depth: int, index: int) -> None:
        if depth == n - 2:
            parts.append(_last_two(table[4 * index : 4 * index + 4]))
        elif depth == n - 1:
            parts.append(_last_pair(table[2 * index : 2 * index + 2]))
        else:
            left = 2 * index
            children = ids[depth + 1]
            parts.append("i")
            if children[left] != children[left + 1]:
                parts.append("a")
                emit(depth + 1, left + 1)
                parts.append("eb")
            emit(depth + 1, left)

    emit(0, 0)
    return _encode("".join(parts))


def _zero_chain(n: int, *, disjunction: bool) -> str:
    """Return OR/NOR using inverted-bit guards, without level flags."""
    header = "ir" * (n - 1) + "i" + ("rpsll" if disjunction else "")
    # sk negates a bit; a/s consumes the selected zero input. Any skipped
    # descendant inputs are dead after the enclosing guards return.
    body = "l" * (2 * n - 2) + "skasr" * (n - 1) + "skas"
    leaf = "rs" if disjunction else "rps"
    return _encode(header + body + leaf + "llb" * n + "r" * n + "o")


def _constant(n: int, bit: int) -> str:
    """Read n numbers into one cell via finite base-seven repetition, then print."""
    reads = []
    power = 0
    while n:
        n, digit = divmod(n, 7)
        reads.append(("c" * power + "i") * digit)
        power += 1
    return _encode("".join(reversed(reads)) + "z" + "ps" * bit + "o")


def _parity_sum(bias: int, coefficients: tuple[int, ...]) -> str:
    """Sum the counted bits, two cells a step, and print the sum mod 2.

    Each read lands two right of the running sum, which ``asrpsllb`` moves
    onto it; an ignored read is zeroed.  ``rlqh`` halves a copy beside it,
    and ``aslssrlb`` subtracts the half twice ([ablations.parity_sum]).
    """
    code = []
    for k, counted in enumerate(coefficients):
        read = "i" + ("" if counted else "z")
        code.append(read if k == 0 else f"r{read}llasrpsllbr")
    code.append(("ps" if bias else "") + "rlqhaslssrlblo")
    return _encode("".join(code))


def _counted(outputs: str, weights: Sequence[int]) -> str:
    """Sum the weighted bits, then step the answer by the sum.

    Each read lands two right of the sum, and a counted one's loop drains it
    into the sum, its weight a step.

    The answer sits right of the sum, preset to ``outputs[0]``.  Level k of
    nested ``a s ... b`` runs only while the sum is at least k, takes one
    off and adds the profile's step at k; the deepest changing level zeroes
    the sum, so every loop exits after one pass.
    """
    n = len(outputs) - 1
    steps = [int(outputs[k]) - int(outputs[k - 1]) for k in range(1, n + 1)]
    depth = max(k for k in range(1, n + 1) if steps[k - 1])

    # ``p`` adds two and ``s`` takes one off.
    def add(amount: int) -> str:
        return "p" * -(-amount // 2) + "s" * (amount % 2 if amount > 0 else -amount)

    # A negative weight is taken off a sum that starts at all of them.
    code = [add(-sum(weight for weight in weights if weight < 0)), "r"]
    code += ("i" + (f"asll{add(weight)}rb" if weight else "") for weight in weights)
    code.append("ll")
    if outputs[0] == "1":
        code.append("rlpsl")
    code += ("as" + _STEP[step] for step in steps[:depth])
    code += ["z", "b" * depth + "rlo"]
    return "".join(code)


#: Add a profile step to the answer cell right of the sum, and return.
_STEP = {1: "rlpsl", -1: "rlsl", 0: ""}


def _painfuck_ordered(table: str, perm: tuple[int, ...], analysis: FoldedTree) -> str:
    """Return the shorter of the table's tree and its complement's flipped tree.

    Each 1 leaf costs a move and ``ps``; the flipped tree presets the result
    to 1 and subtracts at the complement's 1 leaves, so OR costs what NOR does.
    """
    flipped = table.translate(str.maketrans("01", "10"))
    return min(
        _painfuck_polarity(table, perm, flip=False, analysis=analysis),
        _painfuck_polarity(
            flipped, perm, flip=True, analysis=FoldedTree.build(flipped)
        ),
        key=len,
    )


def _painfuck_polarity(
    table: str, perm: tuple[int, ...], *, flip: bool, analysis: FoldedTree
) -> str:
    """Return the shorter of inline text and the banks.

    Banks are same-level, or the mixed union of one-per-depth picks with the
    greatest bank; all stay under a command bound.
    """
    plain, _ = _painfuck_shared(table, perm, (), (), flip=flip, analysis=analysis)
    if repeated_block(table, repeats=analysis.repeats) is None:
        return plain
    n = len(perm)
    bound = (3 * n * n + 3) // 4 + 20 * n + 4
    forms = [(plain, 0)]
    # Banks win on majority and thresholds ([ablations.bank_plans]); the
    # one-residual form and the levels plan went ([ablations]).
    plans: list[tuple[tuple[tuple[int, int], ...], tuple[int, ...]]] = []
    plans.extend(
        repeated_bank(table, ranked=ranked, repeats=analysis.repeats)
        for ranked in (False, True)
    )
    plans.append(repeated_mixed_bank(table, tree=analysis))
    for blocks, flags in dict.fromkeys(plans):
        if len(blocks) > 1:
            forms.append(
                _painfuck_shared(
                    table, perm, blocks, flags, flip=flip, analysis=analysis
                )
            )
    return min((code for code, cost in forms if cost <= bound), key=len)


def _painfuck_shared(
    table: str,
    perm: tuple[int, ...],
    blocks: tuple[tuple[int, int], ...],
    flags: tuple[int, ...] = (),
    *,
    flip: bool = False,
    analysis: FoldedTree | None = None,
) -> tuple[str, int]:
    """Emit native flag dispatch and return its maximum command count.

    ``flip`` presets the result cell to 1 (``rpsll`` after the reads) and
    clears it at each leaf, so ``table`` is the complement of the answer.
    """
    n = _validate_truth_table(table)
    header = "ir" * (n - 1) + "i" + ("rpsll" if flip else "")
    body, commands = flag_tree_body(
        table,
        perm,
        2 * (n - 1),
        2 * n,
        shared_blocks=blocks,
        flag_levels=flags,
        binary_leaves=True,
        fold_zero=True,
        analysis=analysis,
        dialect=FlagDialect(
            _reach,
            "ps",
            "s",
            "a",
            "b",
            "s",
            retest=True,
            leaf="s" if flip else "",
            unleaf="ps" if flip else "",
        ),
    )
    return _encode(header + body + "o"), len(header) + commands + 1


def painfuck_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return painfuck(request.table)
