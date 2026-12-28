"""oBrainfuck Boolean program generator: the inputs move the head to the answer.

The k-th ``[`` pairs with the k-th ``]``, so in ``[A[B]C]`` a nonzero cell
runs ``A`` and ``B`` in turn, a zero after ``B`` runs ``C``, and a nonzero
after ``C`` goes back to ``B``: :func:`_steps` moves a cell's count of strides
that way.  Four programs race:

- Lookup: a row a cell, the last first and an empty cell after each; an input
  moves the head by its place.
- Groups: two rows a cell and an empty cell a group of them.  The first inputs
  count strides to a group, the next pick a cell of it and the last its row.
- Weighted sum: the table is indexed by a sum that few values settle, a
  negative weight counting its input's zero.  Two more spellings of the sum
  race it: :func:`_landed` reads weight-1 inputs straight onto cells the walk
  lands on, and :func:`_horner` reads a run of halving weights as one chain.
- Walk: a table few states answer is one loop over the inputs.

Every constant also races a loop that runs until its helper wraps past 0
(:func:`_wrap_forms`), and the groups' last input shares one loop with the
print's 48 (:data:`_SHARED_TAIL`).

Size:
    O(T) characters; n=4 parity: 63 chars, n=10 random 1847: 1,372 chars.
"""

from collections.abc import Sequence
from functools import cache
from itertools import pairwise

from esolangs.generation.helpers import _ASCII_ZERO, _validate_truth_table
from esolangs.generation.machine import Machine, machine
from esolangs.generation.projection import (
    SignedSum,
    input_weights,
    read_at,
    readings,
    signed_sums,
)
from esolangs.generation.raw_index import add_forms, signed
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.tape_walk import cancelled
from esolangs.runtime._program import Program

__all__ = ["obrainfuck"]

#: A cell for two rows, by their bits.
_PAIR = {"00": "", "10": "+", "11": "++", "01": "-"}
#: Turn 2 past a pair's cell, less the last input, into the answer one cell right.
_DECODE = "+<[->-<[-[->+<[-]]]]>"
#: Most inputs summed at once.  Seven would fit a byte and save 127 chars on random
#: 1847 at n=12 (2026-12-26), but the count's walk then outgrows the table up to n=11:
#: twice the steps.
_SUMMED = 6
#: A helper, a pass's step and a pass's add, each a unit count in this range.
_UNITS = range(-12, 13)
#: From the answer cell, the raw last digit already taken off its pair cell one
#: cell left: the helper one right of it counts down from 255 by 5, 51 passes, each
#: adding one to both, and units leave 49 in the answer cell and 50 in the pair
#: cell, so the decode needs no ``+<`` and the print no 48.  The shortest of
#: ``>u[<a<p>>d]<A<P`` with ``u, d, a, p`` in :data:`_UNITS`.
_SHARED_TAIL: str | None = ">-[<+<+>>-----]<--<-"


def _units(amount: int) -> str:
    """Add ``amount`` without a loop, which would shift the pairing."""
    return ("+" if amount > 0 else "-") * abs(amount)


@cache
def _passes(start: int, step: int) -> int | None:
    """Return the passes until a helper at ``start`` reaches 0 a ``step`` a pass."""
    for passes in range(1, 257):
        if (start + step * passes) % 256 == 0:
            return passes
    return None


def _wrap_form(amount: int, gap: int, start: int, step: int, each: int) -> str:
    """Add ``amount``: a helper ``gap`` right set to ``start`` and stepped until 0.

    Each pass adds ``each`` to the cell, and units after the loop the rest.
    """
    right, left = ">" * gap, "<" * gap
    passes = _passes(start, step)
    assert passes is not None
    rest = _units(signed(amount - each * passes))
    return (
        f"{right}{_units(start)}[{left}{_units(each)}{right}{_units(step)}]{left}{rest}"
    )


@cache
def _wrap_forms(amount: int, gap: int = 1) -> list[str]:
    """Add ``amount`` by a loop that runs until its helper ``gap`` right wraps to 0.

    Any helper and step reach 0 in some count of passes modulo 256, so ``-1`` less
    five a pass is 51 passes.  The helper, the step and a pass's add each come
    from :data:`_UNITS`, a fixed list; this returns the shortest such form, the
    units counted (the moves and brackets are the same in every one).
    """
    best = None
    for start in _UNITS:
        for step in _UNITS:
            if not start or not step or (passes := _passes(start, step)) is None:
                continue
            for each in _UNITS:
                if each:
                    rest = signed(amount - each * passes)
                    units = abs(start) + abs(step) + abs(each) + abs(rest)
                    if best is None or units < best[0]:
                        best = (units, start, step, each)
    return [_wrap_form(amount, gap, *best[1:])] if best else []


def add(amount: int, gap: int = 1) -> str:
    """Add to the cell, through the zero cell ``gap`` right of it if shorter."""
    return min([*add_forms(amount, gap), *_wrap_forms(amount, gap)], key=len)


def _print() -> str:
    """Print the bit under the head, the cell right of it zero."""
    return add(_ASCII_ZERO) + "."


def read(gap: int = 1) -> str:
    """Read a digit and reduce it to its bit, using the zero cell ``gap`` right."""
    return "," + add(-_ASCII_ZERO, gap)


def place_lookup(table: str, used: Sequence[int], n: int) -> str:
    """Lay a row a cell, the last first; an input moves the head by its place.

    ``table`` is over the ``used`` of ``n`` inputs, and a zero cell is right of
    each row's.
    """
    code = ">>".join("+" * int(row) for row in reversed(table)) + ">"
    *gaps, trailing = [b - a - 1 for a, b in pairwise([-1, *used, n])]
    for at, gap in enumerate(gaps):
        code += "," * gap + read(2) + f"[-{'<' * (len(table) >> at)}]"
    return code + ("," * trailing + "[-]") * (trailing > 0) + "<" + _print()


def chain_inputs(gaps: list[int], extra: int = 0) -> str:
    """Read digits raw and fold each into the next, doubled, in flat loops.

    ``gaps`` ignored inputs precede each.  The index plus ``extra`` ends one
    cell right an input after the first, modulo 256, cells behind it zero.
    """
    total = extra - _ASCII_ZERO * ((1 << len(gaps)) - 1)
    first, *others = _places(total, len(gaps), 256)
    code = "," * (gaps[0] + 1) + first
    for gap, fix in zip(gaps[1:], others, strict=True):
        code += ">" + "," * (gap + 1) + "<[->++<]>" + fix
    return code


def _places(total: int, width: int, period: int) -> list[str]:
    """Spell ``total`` modulo ``period`` in doubling places, the highest first."""
    if width == 1:
        return [add((total + period // 2) % period - period // 2)]
    units = (-1, 1) if total & 1 else (0,)
    return min(
        (
            [*_places((total - unit) >> 1, width - 1, period // 2), add(unit)]
            for unit in units
        ),
        key=lambda parts: sum(map(len, parts)),
    )


def _steps(stride: int) -> str:
    """Move the head one stride left more than the cell holds."""
    return f"[{'<' * stride}+{'>' * stride}[-]{'<' * stride}]"


def _grouped(table: str, used: Sequence[int], n: int) -> str:
    """Move to a group's empty cell, then to one of its cells.

    ``table`` is over the ``used`` inputs, at least two.  The groups stand last
    first, the empty cell at the right end of each.  The first inputs count strides
    to the empty cell right of the group's own, so that the group between is
    cleared on the way there.  In the room it leaves the next inputs move the head
    right, a cell a cell of the group, and the cell one group left is copied there.
    """
    within = max(0, len(used) // 2 - 2)
    size = 1 << within
    left, right = "<" * size, ">" * size
    cells = [_PAIR[table[at : at + 2]] for at in range(0, len(table), 2)]
    groups = [">".join(cells[at : at + size]) for at in range(0, len(cells), size)]
    code = ">>".join(reversed(groups)) + ">"

    *gaps, trailing = [b - a - 1 for a, b in pairwise([-1, *used, n])]
    index = len(used) - 1 - within
    summed = min(index, _SUMMED)
    # The other inputs of the index move the head after the counted strides.
    places = [(size + 1) << at for at in reversed(range(index - summed))]
    stride = (size + 1) << len(places)
    # The chain starts at or right of the first empty cell.
    ahead = max(0, -(-(summed - size - 2) // stride) - 1)
    code += ">" * (size + 1 + stride * (ahead + 1) - summed + 1)
    code += chain_inputs(gaps[:summed], ahead) + _steps(stride)
    reads = ["," * gap for gap in gaps[summed:]]
    for place in places:
        code += f"{reads.pop(0)}{read(size + 1)}[-{'<' * place}]"
    code += "<[-]" * size + "<"
    for at in reversed(range(within)):
        code += f"{reads.pop(0)}{read()}[{'>' * (1 << at)}]"
    code += f"{left}[-{right}+{left}]{right}"
    tail = ("," * trailing + "[-]") * (trailing > 0)
    if _SHARED_TAIL is None:
        return f"{code}++>{reads.pop()}{read()}[-<->]{tail}{_DECODE}{_print()}"
    # The digit comes off raw, and one loop takes the 48 off it and adds the print's.
    return f"{code}>{reads.pop()},[-<->]{tail}{_SHARED_TAIL}{_DECODE[2:]}."


def _constant(truth_table: str, n: int) -> str | None:
    """Read every input into one cell and print from the next, if constant."""
    if len(set(truth_table)) > 1:
        return None
    bit = int(truth_table[0])
    return min(
        f"{',' * n}>++++++[>++++++++<-]>{'+' * bit}.",
        f"{',' * n}>{add(_ASCII_ZERO + bit)}.",
        key=len,
    )


def _weighted(summed: SignedSum) -> str:
    """Move an answer a value of the sum, counted from the raw digits."""
    offset, reads = 0, ""
    for weight in summed.weights:
        # A digit is 48 past its bit, and 49 less it is the bit's complement.
        offset += weight * -(_ASCII_ZERO + (weight < 0))
        added = ("+" if weight > 0 else "-") * abs(weight)
        reads += f",[-<{added}>]" if weight else ",[-]"
    code = ">>".join("+" * int(bit) for bit in reversed(summed.outputs))
    return f"{code}>>>{add(offset)}>{reads}<{_steps(2)}<{_print()}"


def _landed(summed: SignedSum) -> str | None:
    """Read each weight-1 input onto a cell the walk lands on, the others above.

    The walk from the top cell carries its count down a stride at a time, so a
    raw digit two cells up adds its 48 and its bit to the count without a move.
    Any other weight is read on the cell above the top landing cell and added in.
    ``None`` if a count the walk carries can be 0 modulo 256 on some row, which
    would stop it early: the set of every sum each cell's inputs reach is
    checked, cell by cell from the top.
    """
    weights = summed.weights
    lands = weights.count(1)
    offset = lands - sum(w for w in weights if w < 0) - _ASCII_ZERO * sum(weights)
    # Each cell's constant and its inputs' weights: the offset's, then each landing's.
    cells: list[tuple[int, list[int]]] = [(offset, [])]
    code = ">>".join("+" * int(bit) for bit in reversed(summed.outputs))
    code += f">>>{add(offset)}"
    above = False
    for weight in weights:
        if weight == 1:
            code += ">" * (1 + (not above)) + ","
            above = False
            cells.append((_ASCII_ZERO, [1]))
        else:
            code += ">" * (not above) + ","
            above = True
            if weight:
                code += f"[-<{_units(weight)}>]"
                constant, parts = cells[-1]
                cells[-1] = (constant + weight * _ASCII_ZERO, [*parts, weight])
    code += "<" * above
    count, sums = 0, {0}
    for depth, (constant, parts) in enumerate(reversed(cells)):
        # Each landing below the first takes one off for the stride it was reached by.
        count += constant - (depth > 1)
        for weight in parts:
            sums |= {each + weight for each in sums}
        if any((count + each) % 256 == 0 for each in sums):
            return None
    return f"{code}{_steps(2)}<{_print()}"


def _horner(summed: SignedSum) -> str:
    """Read inputs whose weights halve in reading order as one chain a run.

    A run of ``k`` is read leftward, ``k`` cells up to one, each digit added to
    twice the chain so far, and the chain moved into the count times the run's
    last weight; the raw 48s come off with the offset.  The runs are cut by
    shortest prefix over every cut point, a weight-0 input read alone.
    """
    weights = summed.weights
    offset = -sum(w for w in weights if w < 0) - _ASCII_ZERO * sum(weights)

    def run(first: int, k: int) -> str | None:
        part = weights[first : first + k]
        if 0 in part:
            return ">,[-]<" if k == 1 else None
        if any(a != 2 * b for a, b in pairwise(part)):
            return None
        chain = ">" * k + "," + "<,>[-<++>]<" * (k - 1)
        return chain + f"[-<{_units(part[-1])}>]<"

    best: list[str | None] = [""] + [None] * len(weights)
    for end in range(1, len(weights) + 1):
        for k in range(1, end + 1):
            before, part = best[end - k], run(end - k, k)
            if before is None or part is None:
                continue
            here = best[end]
            if here is None or len(cancelled(before + part)) < len(cancelled(here)):
                best[end] = before + part
    code = ">>".join("+" * int(bit) for bit in reversed(summed.outputs))
    return f"{code}>>>{add(offset)}{best[-1]}{_steps(2)}<{_print()}"


def _negated(summed: SignedSum) -> SignedSum:
    """Return the same sum with every weight negated: the outputs reversed."""
    return summed._replace(
        weights=tuple(-w for w in summed.weights),
        low=-(summed.low + len(summed.outputs) - 1),
        outputs=summed.outputs[::-1],
    )


def _walk(found: Machine, n: int) -> str:
    """Walk ``found`` over the inputs in one loop, two cells a pass.

    The loop's own ``[`` must be the last, so every other one is before it and
    every other ``]`` in its body: ``[A[B[ C ]D]E]``.  A ``]`` on a nonzero
    cell then goes back to its own part ahead of the loop, and the next ``[``,
    on the cell now zero, comes back after the next ``]``.  That is a branch:
    ``]`` on ``s`` runs ``-A[-B[-C[``, as deep as ``s`` is high, and joins the
    body after the row of ``]``.

    A pass takes the state and then a mark, which the input overwrites.  A 1
    adds the states' count to the state, and each depth of the branch steps the
    next pass's state to the move of the next.
    """
    moves = [to or 0 for half in found.moves for to in half]
    answers = [int(bool(answer)) for answer in found.answers]
    # The way in is a pass right of the first, on an empty byte: past every
    # branch, but not past the step to the first move, which the start leaves out.
    start = f"{'+>>' * (n - 1)}+>{_units(found.start - moves[0])}>"
    ahead = f"[->{'+' * len(answers)}<[{_branch(moves, '<<', '>>')}[["
    body = f",{'-' * _ASCII_ZERO}]]><<{'+' * moves[0]}>>{']' * len(moves)}<<<]"
    # The last byte's cell is zero again, and the last state's once looked up.
    answer = f">>{'+' * answers[0]}<{_branch(answers, '>', '<')}"
    answer += "]" * (len(answers) - 1)
    # The answer is one cell right of a zero cell, which the 48, mirrored, uses.
    return f"{start}{ahead}{body}{answer}>{_mirrored(add(_ASCII_ZERO))}."


def _mirrored(code: str) -> str:
    """Swap the head's moves, left for right."""
    return code.translate(str.maketrans("<>", "><"))


def _branch(values: Sequence[int], out: str, back: str) -> str:
    """Return a ``[`` an entry past the first, each stepping a cell to its value."""
    text = ""
    for before, value in pairwise(values):
        units = _units(value - before)
        text += f"[-{out}{units}{back}" if units else "[-"
    return text


def obrainfuck(truth_table: str) -> str:
    """Build a program printing ``truth_table[row]`` after consuming all inputs."""
    n = _validate_truth_table(truth_table)
    programs = []
    for used in readings(truth_table, n):
        rows = read_at(truth_table, used, n)
        programs.append(place_lookup(rows, used, n))
        for summed in signed_sums(input_weights(truth_table, n, essential=used)):
            # The index and its start fit a byte.
            if len(summed.outputs) < 256:
                programs += [_weighted(summed), _horner(summed)]
                programs += [
                    landed
                    for each in (summed, _negated(summed))
                    if (landed := _landed(each)) is not None
                ]
        if len(used) > 1:
            programs.append(_grouped(rows, used, n))
    if (constant := _constant(truth_table, n)) is not None:
        programs.append(constant)
    if found := machine(truth_table):
        programs.append(_walk(found, n))
    # An opening move only relabels cells on a uniform two-way tape.
    return min((cancelled(code.lstrip(">")) for code in programs), key=len)


def obrainfuck_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return obrainfuck(request.table)
