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
Or a table word holds four entries, naming the queue that expands it, which
refills itself, and two inputs pick the entry (:func:`_packed`; shorter on
random tables from n=11), or two entries, one input picking, with no renames
(:func:`_paired`; shorter from n=8 to 10: 0.897 of the grouped lookup on 48
random tables at n=8, 0.861 of the four-entry words on 12 at n=10, 2026-12-26).
A table a small state machine answers may
instead read one input a pass (:mod:`.walk`): at n=12, "11 occurs" takes 1,089
against 4,221.

Size:
    2 characters per entry, per two or per four, about 60 per input: O(T) characters;
    n=4 parity: 686 chars, n=10 random 1847: 2,621 chars,
    n=12 random 1847: 4,769 chars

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


#: Swap the queues ``0`` and ``1`` through ``Y``.
_TRADE = (("0", "Y"), ("1", "0"), ("Y", "1"))


def _named(kind: str, before: str) -> list[str]:
    """Trade the names ``0`` and ``1`` where an input's sense changes.

    The words a 1 sends go to queue ``kind``; a negative weight's go to ``0``.
    """
    if kind == before:
        return []
    return [f"-!- {old} has changed nick to {new}." for old, new in _TRADE]


def _reads(weights: Sequence[int]) -> list[str]:
    """Read each input, a 1 sending its weight in words to the counter ``1``."""
    lines: list[str] = []
    before = "1"
    for i, weight in enumerate(weights):
        lines.append(f"-!- {_name(i)} has joined.")
        if weight:
            kind = "0" if weight < 0 else "1"
            lines += _named(kind, before)
            before = kind
            # Later passes find the sink's name in the queue.
            sink = "1" if weight < 0 else "0"
            words = " ".join("0" * abs(weight))
            lines += [f"<{_name(i)}> {words}", f"<E> {sink}"]
    return [*lines, *_named("1", before), "<E> P"]


def _digits(entries: str, sink: str = "0") -> str:
    """Name the queue that sends each entry's digit, ``D`` its defaults."""
    return " ".join("D" if entry == "0" else sink for entry in entries)


def _lookup(weights: Sequence[int], table: str) -> str:
    """Dequeue one entry of ``table`` a pass, up to the sum of ``weights``."""
    weighted = "".join(f"{_name(i)} " for i, weight in enumerate(weights) if weight)
    lines = [
        "-!- 0 has joined. ()",
        "-!- 1 has joined. ()",
        f"-!- E has joined. ({weighted}1 D E)",
        *_reads(weights),
        f"-!- T has joined. ({_digits(table)})",
        "-!- P has joined. ()",
        "-!- D has joined. ()",
        "<1> 0",
        "<T> P",
        "<E> 0 P",
        "<D> 0",
        "<D> 1",
        "<P>",
        "-!- P has quit.",
        "-!- D has quit. ()",
        f"<E> {weighted}0 D E",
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
    ``0`` between passes for its read to take.  Its read leaves it empty, so it
    holds the hit's ``M`` alone or nothing, and ``E`` feeds it ``0`` and its name
    after the hit, in place of ``<a> 0 a``.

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
    # An input's queue that expands a word is fed after the hit: its read left
    # it empty, or the hit's ``M`` alone, so ``E``'s ``0`` and name follow that.
    late = [queue for queue in queues.values() if queue in read]
    fed = [name for name in inputs if name not in late]
    lines = [
        "-!- 0 has joined. ()",
        "-!- 1 has joined. ()",
        "-!- C has joined. ()",
        "-!- M has joined. ()",
        f"-!- E has joined. ({' '.join([*fed, 'T', '1', *late])} E)",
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
            lines.append(f"<{name}> {read[name]}")
            if name not in late:
                lines.append("<E> 0")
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
        if queue in read:
            lines += [f"<E> 0 {queue}", expand, f"<{queue}> {queue}", f"<{queue}> 0"]
        else:
            lines += [f"<{queue}> 0 {queue}", expand, f"<{queue}> {queue}"]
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
        f"<E> {' '.join([*fed, '0', '0', *late])} E",
        "-!- 1 has changed nick to C.",
        "-!- T has changed nick to 1.",
        "-!- 0 has quit. ()",
    ]
    return "\n".join("00:00:00 " + line for line in lines)


def _paired(weights: Sequence[int], table: str) -> str | None:
    """Emit a lookup whose table words hold two entries each, with no renames.

    As :func:`_packed`, but one input picks the entry, so a word names one of
    four queues.  The queues keep their names: ``0`` is the counter, ``1`` the
    words and ``Z`` the sink, which an input's queue gets after the hit.  The
    counter and the picking input count their 0 bits, so each offset block of
    the table is stored reversed.  The first ``k`` inputs offset the words on a
    1 and, on a 0, add as many passes to the counter; the words are appended
    after them, so the 1 bits read later land behind the words.  Group ``g``'s
    word ``r`` is then the one at counter count ``g - r`` and offset
    ``2^k - 1 - r``.
    """
    m = len(table).bit_length() - 1
    if m < 3:
        return None
    k = max(0, (m - 4) // 2)
    unit = 1 << k
    counts = 1 << (m - 1 - k)
    block = 2 * counts
    turned = "".join(table[at : at + block][::-1] for at in range(0, len(table), block))

    def word(count: int, offset: int) -> str:
        rows = (
            offset * block + 2 * min(max(count - shift, 0), counts - 1) + shift
            for shift in range(2)
        )
        return "".join(turned[row] for row in rows)

    stream = [
        word(group - r, unit - 1 - r)
        for group in range(counts + unit)
        for r in range(unit)
    ]
    inputs = [_name(i) for i, weight in enumerate(weights) if weight]
    queues = dict(zip(sorted(set(stream)), [*inputs, *_WORDS], strict=False))
    words = [" ".join("Z" * (1 << i)) for i in reversed(range(k))]
    words += [" ".join("Z" * (1 << i)) for i in reversed(range(m - 1 - k))]
    read = dict(zip(inputs, [*words, "M"], strict=True))
    # An input's queue that expands a word is fed after the hit, as in _packed.
    late = [queue for queue in queues.values() if queue in read]
    order = [*(x for x in inputs[:k] if x not in late), "1"]
    order += [*(x for x in inputs[k:] if x not in late), "0", *late]
    lines = [
        "-!- 0 has joined. ()",
        "-!- 1 has joined. ()",
        "-!- Z has joined. ()",
        "-!- M has joined. ()",
        f"-!- E has joined. ({' '.join(order)} E)",
        "-!- D has joined. (D)",
        *[f"-!- {q} has joined. ({q})" for q in queues.values() if q not in read],
    ]
    for i, weight in enumerate(weights):
        name = _name(i)
        if name == inputs[k]:
            lines.append(f"<E> {' '.join(map(queues.__getitem__, stream))}")
        lines.append(f"-!- {name} has joined.")
        if weight:
            lines.append(f"<{name}> {read[name]}")
            if name not in late:
                lines.append("<E> Z")
    lines += ["<E> P", "-!- P has joined. ()", "<0> Z", *["<1>"] * (unit - 1), "<1> M"]
    for pattern, queue in queues.items():
        expand = f"<{queue}> {_digits(pattern[::-1], 'Z')}"
        if queue in read:
            # Empty since its read, or holding the hit's ``M``.
            lines += [f"<E> Z {queue}", expand, f"<{queue}> {queue}", f"<{queue}> Z"]
        else:
            lines += [f"<{queue}> Z {queue}", expand, f"<{queue}> {queue}"]
    refill = " ".join("Z" if queue in "01" else queue for queue in order)
    lines += [
        "<M>",
        "<M> Z",
        "<D> P Z D",
        "<D> 1",
        "<D> 0",
        "<D> D",
        "<P>",
        "-!- P has quit.",
        f"<E> {refill} E",
        "-!- Z has quit. ()",
    ]
    return "\n".join("00:00:00 " + line for line in lines)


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
        _lookup(weights, table),
        _packed(weights, table),
        _paired(weights, table),
        _summed(weights, table),
    ]
    if (found := machine(truth_table, STATES)) is not None:
        logs.append(walk(found, n))
    return min(filter(None, logs), key=len)


def artppeice_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return artppeice(request.table)
