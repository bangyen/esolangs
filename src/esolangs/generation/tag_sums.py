"""A tag system that sums weighted inputs in zeros, then meets the sum's production."""

from collections.abc import Iterator, Sequence

from esolangs.generation.lookup import counted_outputs
from esolangs.generation.projection import (
    WeightedLookup,
    counted_lookups,
    essential_inputs,
    input_weights,
    read_at,
    signed_sums,
    split_tables,
)
from esolangs.generation.template import InputSlot

#: The productions, and the queue they start on.
type TagSystem = tuple[list[str], list[str | InputSlot]]


def tag_sums(truth_table: str, n: int, slot: InputSlot) -> Iterator[TagSystem]:
    """Yield the tag systems that print a nonconstant table's answer by a sum.

    A production belongs to each input and appends its weight in zeros; the
    marker behind the inputs appends itself, then meets the sum's production.
    The last bit deleted is the answer.  A symmetric table's is its count alone.
    """
    used = essential_inputs(truth_table, n)
    counted = counted_outputs(read_at(truth_table, used, n), len(used))
    if counted is not None:
        # Symmetric on the inputs it reads: an ignored one weighs nothing.
        yield _padded([int(i in used) for i in range(n)], counted, slot)
        return
    # An ignored input's rule is empty: its symbol is deleted unread.
    lookup = input_weights(truth_table, n)
    yield _padded(lookup.weights, lookup.table, slot)
    if len(used) < 2:
        return
    for weights, low, answers in signed_sums(lookup):
        if not low:
            # Interchangeable inputs share a weight: the answers by a count a class.
            yield _padded(weights, answers, slot)
        else:
            negated = [-weight for weight in weights]
            yield _wrapped(weights, low, answers, slot)
            yield _wrapped(negated, 1 - len(answers) - low, answers[::-1], slot)
    projected = read_at(truth_table, used, n)
    for m, bits, joined in split_tables(projected, len(used)):
        yield from _halves(n, used[:m], used[m:], bits, joined, slot)


def _positive(table: str) -> list[WeightedLookup]:
    """Return ``table``'s row index and its counted ones, no weight negative."""
    plain = input_weights(table, len(table).bit_length() - 1)
    return [plain, *counted_lookups(plain)]


def _halves(
    n: int, early: list[int], late: list[int], bits: str, joined: str, slot: InputSlot
) -> Iterator[TagSystem]:
    """Walk to the first table's bit, then walk on from it to the second's.

    The queue is x, the marker, y.  The marker's copy meets the production of
    x's index X among R, which appends R - 1 - X + b zeros, b the first
    table's bit, and the marker again; that one so lands W + b past the rows
    whatever X was, W the zeros y appended, and meets the second table's
    production.  The second table takes the bit as its lowest input, so that
    a row's production appends only one zero more for it.
    """
    lead = early[-1] + 1
    half = len(joined) // 2
    second = "".join(a + b for a, b in zip(joined[:half], joined[half:], strict=True))
    for first in _positive(bits):
        weight = dict(zip(early, first.weights, strict=True))
        top = len(first.table) - 1
        for rest in _positive(second):
            later = dict(zip(late, rest.weights[:-1], strict=True))
            rules = ["0" * weight.get(i, 0) for i in range(lead)] + ["1"]
            rules += ["0" * later.get(i, 0) for i in range(lead, n)]
            rules += [
                "0" * (top - at + rest.weights[-1] * (bit == "1")) + "1"
                for at, bit in enumerate(first.table)
            ]
            rules += ["" if answer == "1" else "0" for answer in rest.table]
            yield rules, [*[slot] * lead, "1", *[slot] * (n - lead)]


def _wrapped(
    weights: Sequence[int], low: int, table: str, slot: InputSlot
) -> TagSystem:
    """Build the walk by signed weights: the productions are a cycle.

    So ``-w`` is the period less w in zeros, and the marker's own production
    appends ``-low`` more before it.
    """
    period = len(weights) + 1 + len(table)
    rules = ["0" * (weight % period) for weight in weights]
    rules.append("0" * -low + "1")
    rules.extend("" if answer == "1" else "0" for answer in table)
    return rules, [*[slot] * len(weights), "1"]


def _padded(weights: Sequence[int], table: str, slot: InputSlot) -> TagSystem:
    """Build the direct walk for positional or unit weights."""
    rules = ["0" * weight for weight in weights]
    queue: list[str | InputSlot] = [*[slot] * len(weights), "1"]
    # AND/NOR pass [ablations.trick_prototype_20261102_minority_named].
    # Marker10 leaves zero last unless the selected row appends a one.
    # That one fires two slots later; AND needs two empty guards, NOR
    # already has that empty slot in its table. The exact saving is T-3-g.
    guards = 2 if table[-1] == "1" else 0
    if (
        table.count("1") == 1
        and (table[0] == "1" or table[-1] == "1")
        and len(table) > 3 + guards
    ):
        rules.append("10")
        rules.extend("1" if answer == "1" else "" for answer in table)
        rules.extend([""] * guards)
        return rules, queue
    rules.append("1")
    # The marker is the last bit deleted when its row's rule is empty (a 1);
    # a 0 appends one 0 that is deleted last.
    rules.extend("" if answer == "1" else "0" for answer in table)
    return rules, queue
