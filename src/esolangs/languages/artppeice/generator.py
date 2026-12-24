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
the table by popcount for a symmetric table, or a weight a class of inputs
the table cannot tell apart, over a count a class ([ablations.class_weights]);
the shortest program ships.  A negative weight's words go to the counter on a
0: queues ``0`` and ``1`` trade names around those inputs.
When the leading essential input's half is constant, that input instead
prints the constant and halts, weighing 0: the half costs one block.  From
four essential inputs the k = floor((m-2)/2) lowest instead offset the table
by their index, and each copy dequeues a group of 2^k entries, so the
counter shrinks to T/2^k words (:func:`_grouped`).  From ten, a table
word holds 2^beta entries and names the queue that expands it
(:func:`_packed`), each of the 2^(2^beta) patterns costing about 120
characters.  A table a small state machine answers may instead read one
input a pass (:mod:`.walk`): at n=12, "11 occurs" takes 1,089 against
4,247, "01011 occurs" 1,473 against 4,345, the parity of the longest run
of 1s 3,265 against 4,639.

Size:
    2/2^beta characters per entry, about 60 per input: O(T) characters;
    n=4 parity: 587 chars, n=10 random 1847: 3,037 chars

Decisions:
    The screening probe's gate tree, with no executed back-edge, emitted
    153,124 characters at n=6 against 1,172; the loop pays the index in
    passes instead.
"""

from esolangs.generation.helpers import _validate_truth_table, constant_span_test
from esolangs.generation.machine import STATES, machine
from esolangs.generation.projection import (
    WeightedLookup,
    counted_lookup,
    input_weights,
    signed_lookups,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.artppeice.walk import walk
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


#: Queues ``0`` and ``1`` trade names.
_TRADE = [
    "-!- 0 has changed nick to Y.",
    "-!- 1 has changed nick to 0.",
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
    order = [i for i, w in enumerate(lookup.weights) if w >= 0]
    negative = [i for i, w in enumerate(lookup.weights) if w < 0]
    weighted = [_name(i) for i in [*order, *negative] if lookup.weights[i] or i == led]
    defaults = [] if split else ["D"] * copies
    lines = [
        "-!- 0 has joined. ()",
        "-!- 1 has joined. ()",
        f"-!- E has joined. ({' '.join([*weighted, '1', *defaults])} E)",
    ]
    if negative:
        lines += [f"-!- {_name(i)} has joined." for i in range(n)]
    for i in order:
        weight = lookup.weights[i]
        if not negative:
            lines.append(f"-!- {_name(i)} has joined.")
        if weight:
            lines += [f"<{_name(i)}> " + " ".join("0" * weight), "<E> 0"]
        if lead and i == led:
            lines += _lead(_name(i), lead[1], lead[2])
    if negative:
        # The sink and the counter trade names, so a 0 counts; later passes
        # find the sink's name here, a 1.
        lines += _TRADE
        for i in negative:
            count = " ".join("0" * -lookup.weights[i])
            lines += [f"<{_name(i)}> {count}", "<E> 1"]
        lines += _TRADE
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


#: Names for the packed lookup's word queues, clear of every fixed name.
_WORD_NAMES = "ABCFHIJKLNOQRSWZ"


def _packed(lookup: WeightedLookup, beta: int) -> str:
    """Emit a lookup whose table words each hold ``2^beta`` entries.

    A word names one of the queues its entry patterns get, so ``<T> M``
    enqueues ``M`` into the indexed word's queue; every queue then gets a
    ``0``, and dequeuing each sends its own pattern after ``M`` to ``M``
    or to the sink, so only the indexed word expands into ``M``.  The
    ``beta`` lowest inputs offset ``M`` as the next ``kw`` offset ``T``,
    patterns stored reversed; ``kw`` balances counter words against the
    ``2^kw - 1`` dequeues a copy.  The word queues are joined and quit
    every pass, as the indexed one keeps its ``0``.
    """
    b = 1 << beta
    kept = sum(map(bool, lookup.weights))
    kw = max(0, (kept - beta - 2) // 2)
    words, table = 1 << kw, lookup.table
    unit = b * words
    stream = [
        table[g + w * b : g + (w + 1) * b]
        for g in range(0, len(table), unit)
        for w in reversed(range(words))
    ]
    used = sorted(set(stream))
    names = dict(zip(used, _WORD_NAMES, strict=False))
    queues = [names[pattern] for pattern in used]
    weighted = [_name(i) for i, w in enumerate(lookup.weights) if w]
    lines = [
        "-!- 0 has joined. ()",
        "-!- 1 has joined. ()",
        f"-!- E has joined. ({' '.join([*weighted, '1', 'G', *queues, 'D'])} E)",
        "-!- T has joined. ()",
        "-!- M has joined. ()",
    ]
    aside = "1"
    for i, weight in enumerate(lookup.weights):
        if weight:
            # The bit inputs fill M, the word inputs T, the rest the counter.
            stand_in = "M" if weight < b else "T" if weight < unit else "1"
            if stand_in != aside:
                if aside != "1":
                    lines += [
                        f"-!- 1 has changed nick to {aside}.",
                        "-!- Y has changed nick to 1.",
                    ]
                if stand_in != "1":
                    lines += [
                        "-!- 1 has changed nick to Y.",
                        f"-!- {stand_in} has changed nick to 1.",
                    ]
                aside = stand_in
        lines.append(f"-!- {_name(i)} has joined.")
        if weight:
            count = (
                weight
                if weight < b
                else weight >> beta
                if weight < unit
                else weight >> (beta + kw)
            )
            lines += [f"<{_name(i)}> " + " ".join("0" * count), "<E> 0"]
    if aside != "1":
        lines += [f"-!- 1 has changed nick to {aside}.", "-!- Y has changed nick to 1."]
    lines += [
        "<E> P",
        "-!- G has joined. (T)",
        "<G> " + " ".join(names[pattern] for pattern in stream),
        "<E> 0",
        "-!- P has joined. ()",
        "-!- D has joined. ()",
        *[f"-!- {queue} has joined. ()" for queue in queues],
        "<1> 0",
        *["<T>"] * (words - 1),
        "<T> M",
        *["<E> 0"] * len(queues),
        *[
            f"<{names[pattern]}> "
            + " ".join("D" if bit == "0" else "0" for bit in reversed(pattern))
            for pattern in used
        ],
        *["<M>"] * (b - 1),
        "<M> P",
        "<E> 0 P",
        "<D> 0",
        "<D> 1",
        "<P>",
        "-!- P has quit.",
        "-!- D has quit. ()",
        *[f"-!- {queue} has quit. ()" for queue in queues],
        f"<E> {' '.join([*weighted, '0', 'G', *queues, 'D'])} E",
        "-!- 0 has quit. ()",
    ]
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
        if (classed := counted_lookup(lookup)) is not None:
            candidates.append((classed, lead))
        candidates += [(signed, lead) for signed in signed_lookups(lookup)]
    logs = [
        _log(lookup, split=split, lead=lead)
        for lookup, lead in candidates
        for split in (False, True)
    ]
    # Positional weights are distinct powers of two, so the k lowest are
    # 1..2^(k-1); k balances 2T/2^k counter words against 2^k dequeues a copy.
    if (k := (len(kept) - 2) // 2) >= 1:
        logs.append(_grouped(projected, k))
        logs += [_packed(projected, beta) for beta in (1, 2)]
    best = min(logs, key=len)
    # A state costs about 120 characters, so none past this can win.
    states = min(STATES, len(best) // 100)
    if kept and (found := machine(truth_table, states)) is not None:
        best = min(best, walk(found, n), key=len)
    return best


def artppeice_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return artppeice(request.table)
