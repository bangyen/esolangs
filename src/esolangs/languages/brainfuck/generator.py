"""brainfuck Boolean program generator: a flag tree, an affine stream or a lookup.

Input bits sit at cells ``2i`` with flags at ``2i+1``; zero arms omit their
flag and body, and one final print reads the result. Equal sibling halves
merge; repeated
residuals use one unused flag per level and emit once in depth order within
the command bound.  Affine tables stream through three cells instead, at
most 66 commands per selected input.  Tree inputs are read with their ASCII
subtract into separate cells, ignored ones included.  Literal conjunctions
and disjunctions share a two-pass ASCII subtraction counter.  Lookups write
a word of answers: :mod:`.lookup` picks it with a tree, and from eight inputs
:mod:`esolangs.generation.two_counters` updates it chunk by chunk.

Size:
    O(T) for dense tables, O(n) for affine ones; n=10 parity: 760 chars,
    n=12 parity: 902 chars, n=10 and: 501 chars,
    n=10 random 1847: 2,033 chars. Constants from n=2: n+22+b chars,
    n+82+b commands and 16+bl(n+22+b)+bl(n) written bits, b the answer.

Decisions:
    Flags cut n=10 sparse from 2,646 to 754 chars; folding and shared output
    cut n=10 XOR from 77,939 to 18,495; the affine stream cut n=16 parity
    from 672,691 to 1,186.  The tree of the complement table with a
    complementing print races the direct tree: n=8 or 745 -> 622 chars,
    NOT-majority 2,052 -> 1,638; its print costs 10 more commands.
    Negated reads (``-`` x 49) under the reversed table fold popcount <= n//3
    only from n=9 (n=10 4,495 -> 3,507 chars): at n=7..8 the n extra
    commands overrun the pinned budget, so it is not built.
"""

from esolangs.generation.algebraic import affine_form
from esolangs.generation.helpers import (
    _ASCII_ZERO,
    _validate_truth_table,
    in_input_order,
    move_text,
)
from esolangs.generation.lookup import constant_output
from esolangs.generation.projection import essential_inputs
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.shared_flag import flag_tree_body, shared_flag_tree
from esolangs.generation.two_counters import two_counter_lookup
from esolangs.languages.brainfuck.lookup import counter_widths, shorter_lookup
from esolangs.runtime._program import Program

__all__ = ["brainfuck"]

_RIGHT, _LEFT = ">", "<"


def brainfuck(truth_table: str) -> str:
    """Return a compact program, consuming every input unconditionally."""
    n = _validate_truth_table(truth_table)
    if n >= 2 and (bit := constant_output(truth_table)) is not None:
        # Three cells fit from n=2; clearing the one-input byte costs 99 commands.
        return "," * n + ">++++++[>++++++++<-]>" + ("+" if bit == "1" else "") + "."
    tree = min(
        in_input_order(truth_table, _bf_ordered),
        in_input_order(truth_table.translate(_COMPLEMENT), _flipped_ordered),
        key=len,
    )
    affine = _affine_stream(truth_table)
    best = min((tree, affine), key=len) if affine is not None else tree
    # At n=2, 0011 needs 30 bits against 27 ([ablations.word_pairs_20261203]).
    if n >= 3:
        best = shorter_lookup(truth_table, n, best)
    if len(essential_inputs(truth_table, n)) >= 8:
        best = min(best, two_counter_lookup(truth_table, n, counter_widths), key=len)
    return best


def _command_budget(n: int) -> int:
    """Return the command ceiling shared by the affine stream and shared body."""
    return 69 * n + 44


def _affine_stream(table: str) -> str | None:
    """Stream an admitted affine table through one bit and a toggle scratch."""
    n = _validate_truth_table(table)
    form = affine_form(table, n)
    if form is None:
        return None
    bias, coefficients = form.bias, form.coefficients
    # Input, accumulator, scratch occupy cells 0, 1, 2. Each selected read
    # costs at most 66 commands; a trailing ignored read must leave a bit
    # rather than ASCII beside the final ASCII output to retain workspace.
    parts = [">+<" if bias else ""]
    commands = 3 * bias + 50
    for i, coefficient in enumerate(coefficients):
        if coefficient:
            parts.append("," + "-" * _ASCII_ZERO + "[->>+<[->-<]>[-<+>]<<]")
            commands += 66
        elif i == n - 1:
            parts.append("," + "-" * _ASCII_ZERO)
            commands += 49
        else:
            parts.append(",")
            commands += 1
    if commands > _command_budget(n):
        return None
    parts.append(">" + "+" * _ASCII_ZERO + ".")
    return "".join(parts)


_COMPLEMENT = str.maketrans("01", "10")

#: Print the result bit as ASCII; the flipped tail prints ``49 - r`` from the
#: cell above, so a tree built for the complement table prints the table.
_PRINT = "+" * _ASCII_ZERO + "."
_FLIPPED = ">" + "+" * (_ASCII_ZERO + 1) + "<[->-<]>."


def _bf_ordered(truth_table: str, perm: tuple[int, ...]) -> str:
    """Emit a permuted table; node i tests cell 2*perm[i], reads stay ordered."""
    return _tree_for(truth_table, perm, _PRINT)


def _flipped_ordered(complement: str, perm: tuple[int, ...]) -> str:
    """Emit the tree of a complemented table, whose print restores the polarity."""
    return _tree_for(complement, perm, _FLIPPED)


def _counter_reads(n: int) -> str:
    """Read all bytes, subtract 24 twice, restore the zero flags and head.

    For n>=2: 35n-7 characters, 63n-9 commands; the raw ASCII cells and
    counter occupy at most 7n tape bits before the original tree starts.
    """
    back = "<" * (2 * n - 3)
    forward = ">" * (2 * n - 3)
    sweep = "<" + ">>".join("-" * 24 for _ in range(n)) + back + "-"
    return ">>".join("," for _ in range(n)) + back + "++[" + sweep + "]" + forward


def _tree_for(truth_table: str, perm: tuple[int, ...], tail: str) -> str:
    """Emit a tree whose result cell is printed by ``tail``."""
    n = _validate_truth_table(truth_table)

    # read bits b_i at cell 2i, leaving the flag cells (1, 3, ...) zero
    header = (_RIGHT * 2).join("," + "-" * _ASCII_ZERO for _ in range(n))
    cells = [header]
    pos = 2 * max(n - 1, 0)
    tree_start = pos

    # Canonical zero arms share the deferred body's emitter. The byte dialect
    # supplies the inverse guard ([ablations.zero_arms]).
    body, _ = flag_tree_body(truth_table, perm, pos, 2 * n, fold_zero=True)
    pos = 2 * n
    cells.append(body)

    # A shared print pays the ASCII offset once rather than at every leaf.
    cells.append(move_text(pos, 2 * n, _RIGHT, _LEFT))
    cells.append(tail)
    plain = "".join(cells)
    # The body's share of `_command_budget`.
    budget = _command_budget(n) - len(header) - len(tail)
    shared = shared_flag_tree(
        truth_table,
        perm,
        tree_start,
        2 * n,
        command_budget=budget,
    )
    if shared is not None and shared[1] <= budget:
        candidate = header + shared[0] + tail
        if len(candidate) < len(plain):
            plain = candidate
    if n >= 2 and truth_table.count("1") in (1, len(truth_table) - 1):
        # Literal products/sums qualify as named families; random-table savings
        # dilute. Keep the original body budget ([ablations.shared_ascii_counter]).
        plain = _counter_reads(n) + plain[len(header) :]
    return plain


def brainfuck_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return brainfuck(request.table)
