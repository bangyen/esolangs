"""artppeice Boolean program generator: a skip counter beside the table.

The first pass reads each input line into its own queue and dequeues the
bit: a 1 sends ``w`` words ``0`` into the counter, queue ``1``, a 0 sends
them into the sink ``0``.  Then ``P`` closes the counter, which holds a
``0`` per unit of the index and the ``P``.  Later passes find each input
queue holding a ``0``, so their setup only feeds the sink, emptied at
every pass's end.  Queue ``E`` names each queue due a ``0`` and refills
itself.

A pass dequeues the counter and the table in step.  The
counter's ``P`` puts a ``0`` in queue ``P`` first; the table entry then
adds its digit, and dequeuing ``P`` drops its first word, so only the
indexed pass leaves the digit for quitting ``P`` to print.  The next pass
halts on the empty counter.  The table is one queue, ``D`` per 0 entry and
``0`` per 1, where ``D``, given defaults, sends the digit to ``P``.

The weights are the essential inputs' binary place values, or others for which
few sums decide the table.  A negative weight's words go to the counter on a
0: queues ``0`` and ``1`` trade names around those inputs.
From eight essential inputs the k = floor((m-2)/2) lowest instead offset the table
by their index, and each pass dequeues a group of 2^k entries, so the
counter shrinks to T/2^k words.  Or a table word holds four entries, naming the
queue that expands it, which refills itself, and two inputs pick the entry
(:func:`_packed`; shorter on random tables from n=10).
A table a small state machine answers may
instead read one input a pass (:mod:`.walk`): at n=12, "11 occurs" takes 1,089
against 4,341.

Size:
    2 characters per entry or per four, about 60 per input: O(T) characters;
    n=4 parity: 686 chars, n=10 random 1847: 3,115 chars,
    n=12 random 1847: 4,949 chars

Decisions:
    The screening probe's gate tree, with no executed back-edge, emitted
    153,124 characters at n=6 against 996 (2026-12-26); the loop pays the index
    in passes instead.
"""

from collections.abc import Sequence

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.machine import STATES, machine
from esolangs.generation.projection import input_weights, signed_sum
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.artppeice.walk import walk
from esolangs.runtime._program import Program


def _name(i: int) -> str:
    """Input ``i``'s queue: lowercase, clear of the fixed uppercase and digits."""
    letters = "abcdefghijklmnopqrstuvwxyz"
    return letters[i] if i < 26 else f"{letters[i % 26]}{i // 26}"


def _named(kind: str, before: str) -> list[str]:
    """Rename queues for an input: ``0`` counts a 0, ``T`` is offset.

    The words a 1 sends go to queue ``1``, those of a 0 to ``0``.
    """
    if kind == before:
        return []
    trade = {"0": [("0", "Y"), ("1", "0"), ("Y", "1")], "1": []}
    leave = trade.get(before, [("1", before), ("Y", "1")])
    enter = trade.get(kind, [("1", "Y"), (kind, "1")])
    return [f"-!- {old} has changed nick to {new}." for old, new in leave + enter]


def _reads(weights: Sequence[int], units: dict[str, int]) -> list[str]:
    """Read each input, a 1 sending its weight in words to a queue of ``units``.

    That is the last whose unit is not over the weight, and a word counts it.
    """
    lines: list[str] = []
    before = "1"
    for i, weight in enumerate(weights):
        lines.append(f"-!- {_name(i)} has joined.")
        if weight:
            queue, unit = [q for q in units.items() if q[1] <= abs(weight)][-1]
            kind = "0" if weight < 0 else queue
            lines += _named(kind, before)
            before = kind
            # Later passes find the sink's name in the queue.
            sink = "1" if weight < 0 else "0"
            words = " ".join("0" * (abs(weight) // unit))
            lines += [f"<{_name(i)}> {words}", f"<E> {sink}"]
    return [*lines, *_named("1", before), "<E> P"]


def _digits(entries: str) -> str:
    """Name the queue that sends each entry's digit, ``D`` its defaults."""
    return " ".join("D" if entry == "0" else "0" for entry in entries)


def _lookup(weights: Sequence[int], table: str, k: int = 0) -> str:
    """Dequeue ``2^k`` entries of ``table`` a pass, up to the sum of ``weights``.

    The ``k`` inputs of the lowest place values, 1 to 2^(k-1), offset the table:
    they route their weight in filler words into ``T``, standing in for the
    counter, before the table: ``j`` fillers for low index ``j``.  Each pass
    then dequeues a group and digests the last entry; each group is stored
    reversed, so after ``r`` groups that last entry is entry ``j`` of group
    ``r``.  The counter carries only the other inputs, at weight over ``2^k``.
    A queue ``G``, named ``T`` in the first pass and refilled with ``0`` by
    ``E``, appends the table once.
    """
    unit = 1 << k
    weighted = "".join(f"{_name(i)} " for i, weight in enumerate(weights) if weight)
    refill = "G D E" if k else "D E"
    lines = [
        "-!- 0 has joined. ()",
        "-!- 1 has joined. ()",
        f"-!- E has joined. ({weighted}1 {refill})",
    ]
    if k:
        lines.append("-!- T has joined. ()")
    lines += _reads(weights, {"T": 1, "1": unit} if k else {"1": 1})
    groups = (table[at : at + unit][::-1] for at in range(0, len(table), unit))
    stored = _digits("".join(groups))
    if k:
        lines += ["-!- G has joined. (T)", f"<G> {stored}", "<E> 0"]
    else:
        lines.append(f"-!- T has joined. ({stored})")
    lines += [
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
        f"<E> {weighted}0 {refill}",
        "-!- 0 has quit. ()",
    ]
    return "\n".join("00:00:00 " + line for line in lines)


#: Names for the queues of :func:`_packed`'s words past its inputs', at most twelve.
_WORDS = "ABFGHIJKLNOQ"


def _packed(weights: Sequence[int], table: str) -> str | None:
    """Emit a lookup whose table words hold four entries each, from four inputs.

    A word names one of the queues its entry patterns get, so ``<T> M`` enqueues
    ``M`` there; dequeuing each queue then sends its own pattern after ``M`` to
    ``M`` or to the sink, so only the indexed word expands into ``M``.

    A queue ``a`` holds its own name, ``a``: ``<a> 0 a`` turns that into a ``0``
    for the pattern to follow, and ``<a> a`` puts the name back or, behind an
    ``M``, drops the ``0`` left over.  An input's queue is a word's too, with a
    ``0`` between passes for its read to take, and ``E`` feeds it its name.

    The first ``k`` inputs offset ``T``, named ``1`` while they are read, as the
    counter is from then on.  Each word of the last two is an ``M`` in the counter:
    a pass like the others, and a filler that offsets ``M``.  So group ``g`` holds
    the rows whose counts of ``M`` and of ``0`` add up to ``g``.
    """
    m = len(table).bit_length() - 1
    if m < 4:
        return None
    k = max(0, (m - 5) // 2)
    counts = 1 << (m - 2 - k)

    def word(group: int, offset: int) -> str:
        """Return a word's entries, the nearest row's where the sum has none."""
        rows = (
            offset * 4 * counts + 4 * min(max(group - shift, 0), counts - 1) + shift
            for shift in range(4)
        )
        return "".join(table[row] for row in rows)

    stream = [
        word(group, offset)
        for group in range(counts + 3)
        for offset in reversed(range(1 << k))
    ]
    inputs = [_name(i) for i, weight in enumerate(weights) if weight]
    patterns = sorted(set(stream))
    queues = dict(zip(patterns, [*inputs, *_WORDS], strict=False))
    # A read's words, for ``T``, then for the counter, where the last weigh in ``M``.
    words = [" ".join("0" * (1 << i)) for i in reversed(range(k))]
    words += [" ".join("0" * (1 << i)) for i in reversed(range(m - 2 - k))]
    read = dict(zip(inputs, [*words, "M M", "M"], strict=True))
    fed = " ".join(inputs)
    lines = [
        "-!- 0 has joined. ()",
        "-!- 1 has joined. ()",
        "-!- C has joined. ()",
        "-!- M has joined. ()",
        f"-!- E has joined. ({fed} T 1 E)",
        "-!- D has joined. (D)",
        *[f"-!- {q} has joined. ({q})" for q in queues.values() if q not in read],
    ]
    turn = ["-!- 1 has changed nick to T.", "-!- C has changed nick to 1."]
    for i, weight in enumerate(weights):
        name = _name(i)
        if name == inputs[k]:
            lines += turn
        lines.append(f"-!- {name} has joined.")
        if weight:
            feed = name if name in queues.values() else "0"
            lines += [f"<{name}> {read[name]}", f"<E> {feed}"]
    lines += [
        f"<E> {' '.join(map(queues.__getitem__, stream))}",
        "<E> P",
        "-!- P has joined. ()",
        "<1> 0",
        *["<T>"] * ((1 << k) - 1),
        "<T> M",
    ]
    for pattern, queue in queues.items():
        expand = f"<{queue}> {_digits(pattern[::-1])}"
        lines += [f"<{queue}> 0 {queue}", expand, f"<{queue}> {queue}"]
        if queue in read:
            lines.append(f"<{queue}> 0")
    lines += [
        *["<M>"] * 3,
        "<M> 0",
        # ``D`` holds its name too: it is left at once by a 1, a word late by a 0.
        "<D> P 0 D",
        "<D> 1",
        "<D> 0",
        "<D> D",
        "<P>",
        "-!- P has quit.",
        f"<E> {fed} 0 0 E",
        "-!- 1 has changed nick to C.",
        "-!- T has changed nick to 1.",
        "-!- 0 has quit. ()",
    ]
    return "\n".join("00:00:00 " + line for line in lines)


def _offsets(table: str) -> int:
    """How many inputs offset the table: 2T/2^k words balance 2^k lines a pass.

    Under eight inputs the counter is shorter than what the offset sets up,
    whatever the answers: 1,311 characters against 1,380 at seven (random 1847,
    2026-12-26).
    """
    inputs = len(table).bit_length() - 1
    return (inputs - 2) // 2 if inputs >= 8 else 0


def _summed(weights: Sequence[int], table: str) -> str | None:
    """Count to a weighted sum, where few sums decide the table.

    A pass replays O(n) lines, so more than 4T/n sums could cost O(nT) steps.
    """
    used = [i for i, weight in enumerate(weights) if weight]
    signed = signed_sum(table, len(used))
    if signed is None or len(signed.outputs) * len(weights) > 4 * len(table):
        return None
    by_input = dict(zip(used, signed.weights, strict=True))
    return _lookup([by_input.get(i, 0) for i in range(len(weights))], signed.outputs)


def artppeice(truth_table: str) -> str:
    """Build an artppeice program printing ``truth_table[row]`` for the inputs."""
    n = _validate_truth_table(truth_table)
    weights, table = input_weights(truth_table, n)
    logs = [
        _lookup(weights, table, _offsets(table)),
        _packed(weights, table),
        _summed(weights, table),
    ]
    if (found := machine(truth_table, STATES)) is not None:
        logs.append(walk(found, n))
    return min(filter(None, logs), key=len)


def artppeice_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return artppeice(request.table)
