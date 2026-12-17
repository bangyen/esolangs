"""artppeice Boolean program generator: a skip counter beside the table.

The first pass reads each input line into its own queue and dequeues the
bit: a 1 sends ``w`` words ``0`` into the counter, queue ``1``, a 0 sends
them into the sink ``0``.  Then ``P`` closes the counter, which holds a
``0`` per unit of the index and the ``P``.  Later passes find each input
queue holding a ``0``, so their setup only feeds the sink, emptied at
every pass's end.  Queue ``E`` names each queue due a ``0`` and refills
itself.

Each entry copy dequeues the counter and the table in step.  The
counter's ``P`` puts a ``0`` in queue ``P`` first; the table entry then
adds its digit, and dequeuing ``P`` drops its first word, so only the
indexed copy leaves the digit for quitting ``P`` to print.  The next copy
halts on the empty counter.  A pass holds ceil(n/4) copies, so its O(n)
setup lines cost O(1) steps an entry.  The table is one queue, ``D`` per 0 entry and
``0`` per 1, where ``D``, given defaults, sends the digit to ``P``; or,
for small tables, two queues naming ``P`` at the 0s and at the 1s.

The weights are the essential inputs' binary place values, or 1 each with
the table by popcount for a symmetric table; the shortest program ships.
When the leading essential input's half is constant, that input instead
prints the constant and halts, weighing 0: the half costs one block.  From
four essential inputs the k = floor((m-2)/2) lowest instead offset the table
by their index, and each copy dequeues a group of 2^k entries, so the
counter shrinks to T/2^k words (:func:`_grouped`).

Size:
    2 characters per counter word and per entry, about 110 per input:
    O(T) characters; n=4 parity: 587 chars, n=10 random 1847: 3,593 chars

Decisions:
    The screening probe's gate tree, with no executed back-edge, emitted
    153,124 characters at n=6 against 1,172; the loop pays the index in
    passes instead.
"""

from esolangs.generation.helpers import _validate_truth_table, constant_span_test
from esolangs.generation.projection import (
    WeightedLookup,
    input_weights,
    symmetric_lookup,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program


def _name(i: int) -> str:
    """Input ``i``'s queue: lowercase, clear of the fixed uppercase and digits."""
    letters = "abcdefghijklmnopqrstuvwxyz"
    return letters[i] if i < 26 else f"{letters[i % 26]}{i // 26}"


def _lead(name: str, side: int, digit: str) -> list[str]:
    """Print ``digit`` and halt when input ``name`` reads ``side``.

    Fresh queues ``0`` and ``1`` stand in for the sink and counter while the
    bit routes ``digit`` into one; quitting queue ``side`` prints it, and
    dequeuing the other halts when it is empty.  The refill is the other
    side, so later passes fall through.
    """
    return [
        "-!- 0 has changed nick to X.",
        "-!- 1 has changed nick to Y.",
        "-!- 0 has joined. ()",
        "-!- 1 has joined. ()",
        f"<{name}> {digit}",
        # Later passes must read the other side, or they print again.
        f"<E> {1 - side}",
        f"-!- {side} has quit.",
        f"-!- {side} has joined. ()",
        f"<{1 - side}>",
        "-!- 0 has quit. ()",
        "-!- 1 has quit. ()",
        "-!- X has changed nick to 0.",
        "-!- Y has changed nick to 1.",
    ]


def _log(
    lookup: WeightedLookup,
    *,
    split: bool,
    lead: tuple[int, int, str] | None = None,
) -> str:
    """Emit ``lookup``; ``split`` keeps one table queue per digit.

    ``lead`` is ``(input, side, digit)``: that input reading ``side`` prints
    ``digit`` before the lookup, so its weight is 0.
    """
    n = len(lookup.weights)
    # Each pass replays O(n) setup lines; ceil(n/4) entries a pass keep the
    # steps O(T).
    copies = max(1, -(-n // 4))
    led = lead[0] if lead else -1
    weighted = [_name(i) for i, w in enumerate(lookup.weights) if w or i == led]
    defaults = [] if split else ["D"] * copies
    lines = [
        "-!- 0 has joined. ()",
        "-!- 1 has joined. ()",
        f"-!- E has joined. ({' '.join([*weighted, '1', *defaults])} E)",
    ]
    for i, weight in enumerate(lookup.weights):
        lines.append(f"-!- {_name(i)} has joined.")
        if weight:
            lines += [f"<{_name(i)}> " + " ".join("0" * weight), "<E> 0"]
        if lead and i == led:
            lines += _lead(_name(i), lead[1], lead[2])
    lines.append("<E> P")
    if split:
        zeros = " ".join("P" if bit == "0" else "0" for bit in lookup.table)
        ones = " ".join("P" if bit == "1" else "0" for bit in lookup.table)
        lines += [f"-!- U has joined. ({zeros})", f"-!- V has joined. ({ones})"]
        entry = ["-!- P has joined. ()", "<1> 0", "<U> 0", "<V> 1"]
        tail = []
    else:
        table = " ".join("D" if bit == "0" else "0" for bit in lookup.table)
        lines.append(f"-!- T has joined. ({table})")
        entry = [
            "-!- P has joined. ()",
            "-!- D has joined. ()",
            "<1> 0",
            "<T> P",
            "<E> 0 P",
            "<D> 0",
            "<D> 1",
        ]
        tail = ["-!- D has quit. ()"]
    lines += [*entry, "<P>", "-!- P has quit.", *tail] * copies
    # With nothing to re-arm, the split program halts in pass 2 before
    # ``E`` would need refilling.
    if weighted or not split:
        lines.append(f"<E> {' '.join([*weighted, '0', *defaults])} E")
    lines.append("-!- 0 has quit. ()")
    return "\n".join("00:00:00 " + line for line in lines)


def _grouped(lookup: WeightedLookup, k: int) -> str:
    """Emit a lookup whose ``k`` lowest-weight inputs offset the table.

    Those inputs route their weight in filler words into ``T``, standing in
    for the counter, before the table: ``j`` fillers for low index ``j``.
    Each copy then dequeues a group of ``2^k`` entries and digests the
    last; each group is stored reversed, so after ``r`` groups that last
    entry is entry ``j`` of group ``r``.  The counter carries only the
    other inputs, at weight over ``2^k``.  A queue ``G``, named ``T`` in
    the first pass and refilled with ``0`` by ``E``, appends the table once.
    """
    n, unit = len(lookup.weights), 1 << k
    low = {i for i in range(n) if 0 < lookup.weights[i] < unit}
    # A group already spreads each pass's setup over 2^k entries.
    copies = -(-((n + 3) // 4) // unit)
    weighted = [_name(i) for i, w in enumerate(lookup.weights) if w]
    defaults = ["D"] * copies
    lines = [
        "-!- 0 has joined. ()",
        "-!- 1 has joined. ()",
        f"-!- E has joined. ({' '.join([*weighted, '1', 'G', *defaults])} E)",
        "-!- T has joined. ()",
    ]
    aside = False
    for i, weight in enumerate(lookup.weights):
        if (i in low) != aside:
            lines += (
                ["-!- 1 has changed nick to T.", "-!- Y has changed nick to 1."]
                if aside
                else ["-!- 1 has changed nick to Y.", "-!- T has changed nick to 1."]
            )
            aside = not aside
        lines.append(f"-!- {_name(i)} has joined.")
        if weight:
            words = weight if i in low else weight >> k
            lines += [f"<{_name(i)}> " + " ".join("0" * words), "<E> 0"]
    if aside:
        lines += ["-!- 1 has changed nick to T.", "-!- Y has changed nick to 1."]
    table = lookup.table
    stored = "".join(table[g : g + unit][::-1] for g in range(0, len(table), unit))
    lines += [
        "<E> P",
        "-!- G has joined. (T)",
        "<G> " + " ".join("D" if bit == "0" else "0" for bit in stored),
        "<E> 0",
    ]
    entry = [
        "-!- P has joined. ()",
        "-!- D has joined. ()",
        "<1> 0",
        *["<T>"] * (unit - 1),
        "<T> P",
        "<E> 0 P",
        "<D> 0",
        "<D> 1",
        "<P>",
        "-!- P has quit.",
        "-!- D has quit. ()",
    ]
    lines += entry * copies
    lines.append(f"<E> {' '.join([*weighted, '0', 'G', *defaults])} E")
    lines.append("-!- 0 has quit. ()")
    return "\n".join("00:00:00 " + line for line in lines)


def artppeice(truth_table: str) -> str:
    """Build an artppeice program printing ``truth_table[row]`` for the inputs."""
    n = _validate_truth_table(truth_table)
    projected = input_weights(truth_table, n)
    candidates: list[tuple[WeightedLookup, tuple[int, int, str] | None]] = []
    kept = [i for i, weight in enumerate(projected.weights) if weight]
    table, half = projected.table, len(projected.table) // 2
    constant = constant_span_test(table)
    for side in range(2 if len(kept) >= 2 else 0):
        if constant(side * half, (side + 1) * half):
            weights = tuple(
                0 if i == kept[0] else w for i, w in enumerate(projected.weights)
            )
            rest = WeightedLookup(weights, table[(1 - side) * half : (2 - side) * half])
            candidates.append((rest, (kept[0], side, table[side * half])))
    candidates.insert(0, (projected, None))
    for lookup, lead in candidates[:]:
        symmetric = symmetric_lookup(lookup)
        if symmetric is not None:
            candidates.append((symmetric, lead))
    logs = [
        _log(lookup, split=split, lead=lead)
        for lookup, lead in candidates
        for split in (False, True)
    ]
    # Positional weights are distinct powers of two, so the k lowest are
    # 1..2^(k-1); k balances 2T/2^k counter words against 2^k dequeues a copy.
    if (k := (len(kept) - 2) // 2) >= 1:
        logs.append(_grouped(projected, k))
    return min(logs, key=len)


def artppeice_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return artppeice(request.table)
