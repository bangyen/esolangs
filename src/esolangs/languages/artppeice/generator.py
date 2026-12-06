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
prints the constant and halts, weighing 0: the half costs one block.  A
constant quarter under the two leading inputs is not stored: routing words
by each bit leaves the digit in a print queue only on a double match, and a
queue that is empty only then halts after it prints (:func:`_quarter`).

Size:
    2 characters per counter word and per entry, about 110 per input:
    O(T) characters; n=4 parity: 587 chars, n=10 random 1847: 5,486 chars,
    n=16 constant first quarter: 233,586 chars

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


def _matched(name: str, side: int, weight: int, deposit: str) -> list[str]:
    """Route ``weight`` into the counter when input ``name`` reads ``side``.

    Fresh ``0`` and ``1`` take the bit's words ``0 deposit``; the one on the
    other side becomes ``W``, then gains a ``1``, so its head is ``0`` (the
    sink) on a mismatch and ``1`` (the counter) on a match.  A mismatch
    leaves ``deposit`` at the head of ``W``.
    """
    return [
        "-!- 0 has changed nick to X.",
        "-!- 1 has changed nick to Y.",
        "-!- 0 has joined. ()",
        "-!- 1 has joined. ()",
        f"<{name}> 0 {deposit}",
        f"-!- {1 - side} has changed nick to W.",
        f"-!- {side} has quit. ()",
        "-!- X has changed nick to 0.",
        "-!- Y has changed nick to 1.",
        "-!- H has joined. (W W W)",
        "<H> 1",
        "<W> " + " ".join("0" * weight),
    ]


def _quarter(
    first: str, second: str, sides: tuple[int, int], weights: tuple[int, int]
) -> tuple[list[str], list[str]]:
    """Print the constant and halt when both inputs read their quarter's sides.

    Returns the lines for each input's block, before its refill.  The first
    leaves ``NB`` in ``M`` on a mismatch; the second appends ``0 PR`` to ``M``
    on a match, then two dequeues of ``M`` send ``0`` and the digit on:
    only a double match routes the digit into ``PR`` and nothing into ``NB``,
    whose dequeue then halts after ``PR`` prints.  The digit is placed by the
    caller (``{digit}``).
    """
    s, t = sides
    a = [
        *_matched(first, s, weights[0], "M"),
        "-!- J has joined. ()",
        "-!- M has joined. ()",
        "-!- NB has joined. ()",
        "<H> J",
        "<W> NB",
        "-!- W has quit. ()",
        "-!- J has quit. ()",
        "-!- H has quit. ()",
    ]
    b = [
        "-!- 0 has changed nick to X.",
        "-!- 1 has changed nick to Y.",
        f"-!- M has changed nick to {t}.",
        f"-!- {1 - t} has joined. ()",
        f"<{second}> 0 PR",
        f"-!- {1 - t} has changed nick to W.",
        f"-!- {t} has changed nick to M.",
        "-!- X has changed nick to 0.",
        "-!- Y has changed nick to 1.",
        "-!- H has joined. (W M M)",
        "<H> 1",
        "<W> " + " ".join("0" * weights[1]),
        "<H> NB",
        "<H> NB",
        "-!- PR has joined. ()",
        "<M> 0",
        "<M> {digit}",
        "-!- W has quit. ()",
        "-!- M has quit. ()",
        "-!- H has quit. ()",
        "-!- 0 has changed nick to X.",
        "-!- 1 has changed nick to Y.",
        "-!- 0 has joined. ()",
        "-!- 1 has joined. ()",
        "-!- PR has quit.",
        "<NB> 0",
        "-!- NB has quit. ()",
        "-!- 0 has quit. ()",
        "-!- 1 has quit. ()",
        "-!- X has changed nick to 0.",
        "-!- Y has changed nick to 1.",
    ]
    return a, b


def _log(
    lookup: WeightedLookup,
    *,
    split: bool,
    lead: tuple[int, int, str] | None = None,
    quarter: tuple[int, int, int, int, str] | None = None,
) -> str:
    """Emit ``lookup``; ``split`` keeps one table queue per digit.

    ``lead`` is ``(input, side, digit)``: that input reading ``side`` prints
    ``digit`` before the lookup, so its weight is 0.
    """
    n = len(lookup.weights)
    # Each pass replays O(n) setup lines; ceil(n/4) entries a pass keep the
    # steps O(T).
    # A quarter's two blocks add 48 lines a pass; twice the copies halve
    # the passes, keeping the steps under the full lookup's bound.
    copies = max(1, -(-n // 4)) * (2 if quarter else 1)
    led = lead[0] if lead else -1
    weighted = [_name(i) for i, w in enumerate(lookup.weights) if w or i == led]
    defaults = [] if split else ["D"] * copies
    lines = [
        "-!- 0 has joined. ()",
        "-!- 1 has joined. ()",
        f"-!- E has joined. ({' '.join([*weighted, '1', *defaults])} E)",
    ]
    blocks: dict[int, list[str]] = {}
    if quarter is not None:
        first, second, *sides, digit = quarter
        a, b = _quarter(
            _name(first),
            _name(second),
            (sides[0], sides[1]),
            (lookup.weights[first], lookup.weights[second]),
        )
        b = [line.replace("{digit}", digit) for line in b]
        # Later passes read the other sides: no match, both weights sunk.
        blocks = {
            first: [*a, f"<E> {1 - sides[0]}"],
            second: [*b, f"<E> {1 - sides[1]}"],
        }
    for i, weight in enumerate(lookup.weights):
        lines.append(f"-!- {_name(i)} has joined.")
        if i in blocks:
            lines += blocks[i]
        elif weight:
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
    if len(kept) >= 3 and not any(constant(k * half, (k + 1) * half) for k in (0, 1)):
        logs += [
            _log(lookup, split=split, quarter=quarter)
            for lookup, quarter in _quarters(projected, kept)
            for split in (False, True)
        ]
    return min(logs, key=len)


def _quarters(
    projected: WeightedLookup, kept: list[int]
) -> list[tuple[WeightedLookup, tuple[int, int, int, int, str]]]:
    """Each constant quarter under the two leading essential inputs.

    The other quarters are indexed by whether each input matches the
    constant one's side (weights ``2Q`` and ``Q``, as before), so the
    constant one would index last and is not stored (:func:`_quarter`).
    """
    table, size = projected.table, len(projected.table) // 4
    constant = constant_span_test(table)
    found = []
    for q in range(4):
        if constant(q * size, (q + 1) * size):
            s, t = divmod(q, 2)
            order = sorted(range(4), key=lambda k: (k >> 1 == s, k & 1 == t))
            rows = "".join(table[k * size : (k + 1) * size] for k in order[:3])
            lookup = WeightedLookup(projected.weights, rows)
            found.append((lookup, (kept[0], kept[1], s, t, table[q * size])))
    return found


def artppeice_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return artppeice(request.table)
