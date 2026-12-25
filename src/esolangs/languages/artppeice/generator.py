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
From four essential inputs the k = floor((m-2)/2) lowest instead offset the table
by their index, and each pass dequeues a group of 2^k entries, so the
counter shrinks to T/2^k words.  A table a small state machine answers may
instead read one input a pass (:mod:`.walk`): at n=12, "11 occurs" takes 1,089
against 10,223.

Size:
    2 characters per entry, about 60 per input: O(T) characters;
    n=4 parity: 901 chars, n=10 random 1847: 3,593 chars

Decisions:
    The screening probe's gate tree, with no executed back-edge, emitted
    153,124 characters at n=6 against 1,161; the loop pays the index in
    passes instead.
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
    """Rename queues for an input: ``T`` offsets the table, ``0`` counts a 0.

    The words a 1 sends go to queue ``1``, those of a 0 to ``0``.
    """
    if kind == before:
        return []
    trade = [("0", "Y"), ("1", "0"), ("Y", "1")]
    leave = {"T": [("1", "T"), ("Y", "1")], "0": trade, "1": []}[before]
    enter = {"T": [("1", "Y"), ("T", "1")], "0": trade, "1": []}[kind]
    return [f"-!- {old} has changed nick to {new}." for old, new in leave + enter]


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
    before = "1"
    for i, weight in enumerate(weights):
        lines.append(f"-!- {_name(i)} has joined.")
        if weight:
            kind = "0" if weight < 0 else "T" if weight < unit else "1"
            lines += _named(kind, before)
            before = kind
            words = abs(weight) if kind == "T" else abs(weight) >> k
            # Later passes find the sink's name in the queue.
            sink = "1" if weight < 0 else "0"
            lines += [f"<{_name(i)}> " + " ".join("0" * words), f"<E> {sink}"]
    lines += [*_named("1", before), "<E> P"]
    groups = (table[at : at + unit][::-1] for at in range(0, len(table), unit))
    stored = " ".join("D" if bit == "0" else "0" for bit in "".join(groups))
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


def _offsets(table: str) -> int:
    """How many inputs offset the table: 2T/2^k words balance 2^k lines a pass."""
    return max(0, len(table).bit_length() - 3) // 2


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
    logs = [_lookup(weights, table, _offsets(table)), _summed(weights, table)]
    if (found := machine(truth_table, STATES)) is not None:
        logs.append(walk(found, n))
    return min(filter(None, logs), key=len)


def artppeice_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return artppeice(request.table)
