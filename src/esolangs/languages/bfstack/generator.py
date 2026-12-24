"""BFStack Boolean program generator: byte-indexed codes for groups of rows.

Up to eight essential inputs are summed into a byte starting at zero.
The decoder tests before each decrement and applies the differences between
entries while unwinding.  An entry is an answer, or a code for the 2 or 4 rows
that the last one or two inputs pick from: its place in a sequence holding
every such pattern, so those inputs add their own place to it and one
shared lookup answers (:func:`_bfstack_coded`).  Wider tables branch on the
leading inputs into blocks, which rejoin before the last inputs are read.
Inputs the table cannot tell apart may share a weight, one byte then indexing
the answers by a count a class ([ablations.class_weights]).  A negative weight
is taken off an index that starts at their sum.  Where the leading inputs leave
only two tables, one build finds which and a second reads that bit first.
A rest that splits again takes another.
A table that few states answer races one loop that reads each input, the
state in the cell on top (:mod:`.walk`; n=12 two adjacent ones 5,243 -> 179).

Size:
    O(T) chars; parity and and are linear in n. n=10 parity: 163 chars,
    n=10 and: 161 chars, n=10 random 1847: 3,189 chars.
    Constants use L=n+50+b chars/commands;
    written workspace 6+6n+bl(L)+bl(n) bits: the reads stay, 6 bits each.
    A projected identity of input k (from 0) retains its raw input byte
    and leaves earlier reads below it: 2n-k chars/commands.

Decisions:
    A code dips below zero while its differences unwind, so cells must wrap
    or be signed.  Codes for 8 rows would move the cell
    64 steps an entry on average, 8 a row against the 2.8 a row of 4.
"""

from collections.abc import Sequence
from itertools import pairwise

from esolangs.generation.helpers import _ASCII_ZERO, _validate_truth_table, subtree_ids
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import machine
from esolangs.generation.projection import (
    WeightedLookup,
    counted_lookup,
    essential_inputs,
    input_weights,
    read_at,
    signed_lookups,
    split_chains,
    symmetric_lookup,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.bfstack.walk import walks
from esolangs.runtime._program import Program

#: Reads one input as the 0 or 1 on top.
_READ = "," + "-" * _ASCII_ZERO


def _bfstack_index(weights: Sequence[int]) -> str:
    """Add each input's weight to the cell on top; a weight of 0 only reads."""
    return "".join(
        f"{_READ}[<{('-' if weight < 0 else '+') * abs(weight)}>]<" if weight else ",<"
        for weight in weights
    )


#: A zero-based index over eight bits reaches at most 255.
_BLOCK_INPUTS = 8


def _bfstack_decoder(values: Sequence[int]) -> str:
    """Add ``values[index] - values[0]`` to the cell under the index on top."""
    unwinds = []
    last_change = 0
    for row, (previous, value) in enumerate(pairwise(values), start=1):
        if value != previous:
            unwinds.append("]" * (row - last_change - 1))
            sign = "+" if value > previous else "-"
            unwinds.append(f"<{sign * abs(value - previous)}>]")
            last_change = row
    if not last_change:
        return ""
    # Each entered open consumes one index notch. Clear any surplus before
    # unwinding, so the restored zero exits each open after one pass.
    # The reversed differences telescope, so the cell ends on its value.
    # The deepest open needs no notch of its own: the clear zeroes the cell
    # whether or not it was decremented first.
    return "[-" * (last_change - 1) + "[[-]" + "".join(reversed(unwinds))


def _bfstack_small(
    truth_table: str, n: int, build: tuple[Sequence[int], str] | None = None
) -> str:
    """Return a byte-indexed decoder over the essential inputs.

    The index covers at most 256 entries; an ignored input weighs nothing.
    """
    weights, projected = build or input_weights(truth_table, n)
    if projected == "01" and weights.count(1) == 1:
        # Earlier reads stay below the selected byte, never popped to; later
        # ones push/pop above it.  Printing after the drain preserves order.
        selected = weights.index(1)
        return "," * (selected + 1) + ",<" * (n - selected - 1) + "."
    # The most the negative weights take off the index.
    taken = -sum(weight for weight in weights if weight < 0)
    return (
        f">{'+' * (_ASCII_ZERO + int(projected[0]))}>{'+' * taken}"
        f"{_bfstack_index(weights)}{_bfstack_decoder([*map(int, projected)])}<."
    )


#: Cyclic sequences holding each pattern of 2^h rows once, by h.
_PATTERNS = {1: "0110", 2: "0000100110101111"}


def _sequence(held: int, places: int) -> str:
    """Return the shared lookup with ``places`` places, repeating its period."""
    return (_PATTERNS[held] * 4)[: places + (1 << held) - 1]


def _codes(patterns: Sequence[str], places: dict[str, list[int]]) -> list[int]:
    """Return a place for each pattern, moving least from one to the next.

    A best path to every place of the current pattern is kept, so the work is
    linear in the patterns.
    """
    best = {place: place for place in places[patterns[0]]}
    steps = []
    for pattern in patterns[1:]:
        back = {
            place: min(best, key=lambda old: best[old] + abs(place - old))
            for place in places[pattern]
        }
        best = {place: best[old] + abs(place - old) for place, old in back.items()}
        steps.append(back)
    codes = [min(best, key=best.__getitem__)]
    for back in reversed(steps):
        codes.append(back[codes[-1]])
    return codes[::-1]


def _bfstack_coded(
    weights: Sequence[int], table: str, held: int, *, spread: int = 0
) -> str:
    """Branch to a code for ``2^held`` rows, then read the last inputs once.

    A code is a place of its rows in a pattern sequence, so the ``held`` last
    essential inputs add their own place and one lookup answers.  It is built
    in the cell over the answer: each block of at most eight inputs indexes
    its codes, and the branches above rejoin.  ``weights`` and the projected
    ``table`` are :func:`input_weights`'; more than ``held`` inputs matter.
    ``spread`` adds places past the sequence's period, so a code may move to
    the nearest of several.
    """
    essential = [i for i, weight in enumerate(weights) if weight]
    # The ignored inputs read before each essential one, and after the last.
    skips = [",<" * (b - a - 1) for a, b in pairwise([-1, *essential, len(weights)])]
    size, sequence = 1 << held, _sequence(held, (1 << (1 << held)) + spread)
    places: dict[str, list[int]] = {}
    for at in range(len(sequence) - size + 1):
        places.setdefault(sequence[at : at + size], []).append(at)
    patterns = [table[i : i + size] for i in range(0, len(table), size)]
    depth = len(essential) - held
    ids = subtree_ids(table)
    # The levels each node's codes depend on.
    needs: list[dict[int, tuple[int, ...]]] = [{} for _ in range(depth)]
    needs.append(dict.fromkeys(ids[depth], ()))
    for level in range(depth - 1, -1, -1):
        children = iter(ids[level + 1])
        for node, zero, one in zip(ids[level], children, children, strict=True):
            if node not in needs[level]:
                below = {*needs[level + 1][zero], *needs[level + 1][one]}
                here = (level,) if zero != one else ()
                needs[level][node] = (*here, *sorted(below))
    parts = [f">{'+' * (_ASCII_ZERO + int(sequence[0]))}>"]

    def block(level: int, first: int, free: Sequence[int], *, raw: bool = False) -> str:
        """Index the codes by the ``free`` inputs.

        ``raw`` takes the first character read as the index itself: its offset
        only turns a full block's entries round the byte.
        """
        order = [*free[1:], free[0]] if raw else free
        weight = {j: 1 << k for k, j in enumerate(reversed(order))}
        reads = "".join(
            skips[j]
            + ("," if raw and j == free[0] else _bfstack_index([weight.get(j, 0)]))
            for j in range(level, depth)
        )
        rows = [first]
        for j in order:
            rows = [row + bit for row in rows for bit in (0, 1 << (depth - 1 - j))]
        if raw:
            rows = rows[-_ASCII_ZERO:] + rows[:-_ASCII_ZERO]
        codes = _codes([patterns[row] for row in rows], places)
        opening = "+" * codes[0] + ">" * (not raw)
        return f"{opening}{reads}{_bfstack_decoder(codes)}<"

    def emit(level: int, index: int) -> None:
        free = needs[level][ids[level][index]]
        first = index << (depth - level)
        if len(free) <= _BLOCK_INPUTS:
            if not free:
                parts.append("+" * places[patterns[first]][0])
                parts.extend(skips[j] + ",<" for j in range(level, depth))
                return
            forms = [block(level, first, free)]
            if len(free) == _BLOCK_INPUTS:
                forms.append(block(level, first, free, raw=True))
            parts.append(min(forms, key=len))
            return
        parts.append(skips[level])
        if level not in free:
            parts.append(",<")
            emit(level + 1, 2 * index)
            return
        # The one arm clears the sentinel. Both arms pop down to the code and
        # end one cell over it.
        parts.append(f">+{_READ}[<-<")
        emit(level + 1, 2 * index + 1)
        parts.append(">>]<[<")
        emit(level + 1, 2 * index)
        parts.append(">]<")

    emit(0, 0)
    parts += (skips[depth + j] + _bfstack_index([size >> (j + 1)]) for j in range(held))
    parts.append(skips[-1] + _bfstack_decoder([*map(int, sequence)]) + "<.")
    return "".join(parts)


def _constant_leaf(reads: int, bit: str) -> str:
    """Return the program that reads ``reads`` inputs and prints ``bit``."""
    return "," * reads + ">" + "+" * (_ASCII_ZERO + int(bit)) + ".<"


def bfstack(truth_table: str) -> str:
    """Build a BFStack program; a symmetric table indexes its input count.

    The count fits the byte index at any width, so the block limit does not
    apply ([ablations.symmetric_count]).  It always beats the plain build:
    no symmetric table through n=8 (12,596 at n=8) ships a different program
    when the race against the plain build is dropped.
    """
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        return _constant_leaf(n, bit)[:-1]
    split = map(_split, split_chains(truth_table, n))
    kept = essential_inputs(truth_table, n)
    found = machine(read_at(truth_table, kept, n))
    walked = walks(found, n, kept, _bfstack_decoder) if found else []
    return min([_indexed(truth_table), *split, *walked], key=len)


def _split(tables: Sequence[str]) -> str:
    """Push each table's answer where the next one reads its first input.

    All print the cell on top, so all but the last drop their ``.`` and their
    ASCII zero (:func:`~esolangs.generation.projection.split_chains`).
    """
    opening = ">" + "+" * _ASCII_ZERO
    found, *others = map(_indexed, tables)
    for second in others:
        assert found.startswith(opening)
        pushed = ">" + found[len(opening) : -1]
        if _READ in second[: second.index(",") + len(_READ)]:
            found = second.replace(_READ, pushed, 1)
        else:
            # A raw block takes the character itself.
            found = second.replace(",", pushed + "+" * _ASCII_ZERO, 1)
    return found


def _indexed(truth_table: str) -> str:
    """Return the shortest build that indexes the whole table."""
    n = _validate_truth_table(truth_table)
    projected = input_weights(truth_table, n)
    symmetric = symmetric_lookup(projected)
    if symmetric is not None and len(symmetric.table) <= (1 << _BLOCK_INPUTS):
        return _bfstack_small(truth_table, n, symmetric)
    plain = _bfstack_plain(truth_table, projected=projected)
    classed = counted_lookup(projected)
    # Interchangeable inputs share a weight ([ablations.class_weights]).
    small = [
        _bfstack_small(truth_table, n, lookup)
        for lookup in (classed, *signed_lookups(projected))
        if lookup is not None and len(lookup.table) <= (1 << _BLOCK_INPUTS)
    ]
    return min([plain, *small], key=len)


def _bfstack_plain(truth_table: str, *, projected: WeightedLookup | None = None) -> str:
    """Race one answer an entry, up to eight inputs, against codes for 2 and 4."""
    n = _validate_truth_table(truth_table)
    weights, table = projected or input_weights(truth_table, n)
    essential = sum(map(bool, weights))
    forms = [
        _bfstack_coded(weights, table, held) for held in _PATTERNS if held < essential
    ]
    if essential >= _BLOCK_INPUTS:
        # The wider shared lookup pays for itself over enough entries.
        spread = min(32, 4 * (essential - 7))
        forms.append(_bfstack_coded(weights, table, 2, spread=spread))
    if essential <= _BLOCK_INPUTS:
        forms.append(_bfstack_small(truth_table, n, (weights, table)))
    return min(forms, key=len)


def bfstack_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return bfstack(request.table)
