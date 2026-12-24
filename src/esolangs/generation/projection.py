"""Essential inputs and row lookups for Boolean generators."""

from collections.abc import Callable, Iterator, Mapping, Sequence
from functools import cache
from itertools import islice, pairwise
from types import MappingProxyType
from typing import NamedTuple

from esolangs.generation.lookup import symmetric_outputs as _symmetric_outputs

_LEAF_BITS = bytes.maketrans(b"01", b"\x00\x01")


class ResidualDiagram(NamedTuple):
    """Ordered node IDs per depth, their children and their constant values."""

    levels: tuple[tuple[int, ...], ...]
    children: Mapping[int, tuple[int, int]]
    constants: Mapping[int, int | None]


def _parent_row(
    ids: Sequence[int], fresh: int, *, keep_constant_ids: bool
) -> tuple[list[int], dict[tuple[int, int], int], int]:
    """Intern pairs in order, optionally reusing terminal IDs for constant pairs."""
    names: dict[tuple[int, int], int] = {}
    parents = []
    row = iter(ids)
    for pair in zip(row, row, strict=True):
        node = names.get(pair)
        if node is None:
            zero, one = pair
            if keep_constant_ids and zero == one and zero < 2:
                node = zero
            else:
                node = fresh
                fresh += 1
            names[pair] = node
        parents.append(node)
    return parents, names, fresh


def _residual_ids(truth_table: str, n: int) -> ResidualDiagram:
    """Canonical residual IDs, children and constant values in O(T) RAM work."""
    levels: list[tuple[int, ...]] = [()] * (n + 1)
    symbols = dict.fromkeys(truth_table)
    ids: Sequence[int]
    if symbols.keys() <= {"0", "1"}:
        ids = str.encode(truth_table, "ascii").translate(_LEAF_BITS)
        constants: dict[int, int | None] = {0: 0, 1: 1}
    else:
        # Coded tables (a cell of held inputs a character, as Emblema and
        # Minsky Swap build) need one leaf ID a symbol, below every node ID:
        # read as bytes, chr(6) was taken for node 6 (KeyError on structured
        # tables, tests/generators/test_structured_rows.py).
        code = {symbol: i for i, symbol in enumerate(symbols)}
        ids = [code[symbol] for symbol in truth_table]
        constants = {i: i for i in code.values()}
    levels[n] = tuple(dict.fromkeys(ids))
    children: dict[int, tuple[int, int]] = {}
    serial = max(2, len(constants))
    for k in range(n - 1, -1, -1):
        parents, names, serial = _parent_row(ids, serial, keep_constant_ids=False)
        for pair, node in names.items():
            children[node] = pair
            zero, one = pair
            constants[node] = (
                constants[zero] if constants[zero] == constants[one] else None
            )
        levels[k] = tuple(names.values())
        ids = parents
    return ResidualDiagram(
        tuple(levels), MappingProxyType(children), MappingProxyType(constants)
    )


def essential_inputs(truth_table: str, n: int) -> list[int]:
    """Input positions affecting the table, with O(T) worst-case RAM work.

    Shrink equal leading halves as they are proved independent. After four
    table lengths of comparisons, canonical child IDs bound remaining work.
    """
    budget = 4 * len(truth_table)
    result = []
    ignored = 0
    for i in range(n):
        half = 1 << (n - 1 - i)
        block = 2 * half
        for lo in range(0, len(truth_table), block):
            if block > budget:
                if truth_table.count(truth_table[0]) == len(truth_table):
                    return []
                levels, children, _ = _residual_ids(truth_table, n - ignored)
                return [
                    k + ignored
                    for k in range(n - ignored)
                    if any(children[s][0] != children[s][1] for s in levels[k])
                ]
            budget -= block
            left = truth_table[lo : lo + half]
            if not truth_table.startswith(left, lo + half, lo + block):
                result.append(i)
                break
            if not result and block == len(truth_table):
                truth_table = left
                ignored += 1
    return result


def read_at(truth_table: str, inputs: tuple[int, ...] | list[int], n: int) -> str:
    """Return the ``len(inputs)``-input table read at the given input positions.

    Slot ``k`` varies with original input ``inputs[k]``; every input not
    named is held at 0.  :func:`permute_truth_table` passes all ``n`` (a
    renaming); projecting generators pass the
    essential inputs (holding an ignored one at 0 cannot change the answer).
    ``n`` is passed because the projected result is narrower than its input.
    """
    if (
        len(inputs) == n
        and len(truth_table) == 1 << n
        and all(slot == original for slot, original in enumerate(inputs))
    ):
        return truth_table
    if inputs and len(inputs) < n and all(b == a + 1 for a, b in pairwise(inputs)):
        # With the omitted bits held at zero, contiguous slots are a stride.
        stride = 1 << (n - 1 - inputs[-1])
        last = ((1 << len(inputs)) - 1) * stride
        if last < len(truth_table):
            return truth_table[: last + 1 : stride]

    # The row indices are built by doubling rather than by re-scattering
    # each row's bits: slot ``k`` is the next-most-significant bit, so
    # appending ``o | mask`` after ``o`` extends the list in row order.
    # That is O(2**k) list work against O(2**k * k) bit tests -- worth the
    # doubling because order selection calls this once per candidate.
    #
    # Materialising that list costs 2**k int objects -- at k = 26 some
    # 1.9 GB, the packed build's whole peak -- so distinct slots take an
    # equivalent blocked path: their masks are distinct powers of two, the
    # doubling never collides, and a row's index is the XOR of the masks
    # of its set index bits (slot k's bit sits at index position
    # len(inputs) - 1 - k).  Only a low block of index bits gets an offset
    # table, built by the same doubling; each block of rows above it
    # shares one XOR base and is gathered and joined block by block.
    # Repeated slots (no caller passes any) keep the doubling verbatim.
    masks = [1 << (n - 1 - i) for i in inputs]
    # Dropping one input needs block slices, not a gather per output row.
    # Malbolge's 17-input projection otherwise lost over 10% generation speed.
    if len(masks) == n - 1 and masks == sorted(set(masks), reverse=True):
        missing = ((1 << n) - 1) ^ sum(masks)
        if 0 < missing < 1 << n and missing.bit_count() == 1:
            return "".join(
                truth_table[i : i + missing]
                for i in range(0, len(truth_table), 2 * missing)
            )
    if len(set(masks)) != len(masks):
        originals = [0]
        for mask in masks:
            originals = [x for o in originals for x in (o, o | mask)]
        return "".join([truth_table[o] for o in originals])
    by_bit = masks[::-1]
    low_bits = min(len(masks), 12)
    low = [0]
    for bit in range(low_bits):
        low += [offset ^ by_bit[bit] for offset in low]
    # Incrementing a block index flips its trailing ones and the next zero.
    # Each carry mask toggles those same positions in the original row.
    carries = []
    carry = 0
    for mask in by_bit[low_bits:]:
        carry ^= mask
        carries.append(carry)

    def blocks() -> Iterator[str]:
        base = 0
        for block in range(1 << len(carries)):
            if block:
                base ^= carries[(block & -block).bit_length() - 1]
            yield "".join([truth_table[base ^ offset] for offset in low])

    return "".join(blocks())


class WeightedLookup(NamedTuple):
    """Index ``table`` by the sum of weights for set inputs, first input first.

    Zero-weight inputs still belong to the reader; projection never licenses
    skipping their reads.
    """

    weights: tuple[int, ...]
    table: str


class InputProjection(NamedTuple):
    """Physical arity, essential positions in read order, and their row table."""

    arity: int
    kept: tuple[int, ...]
    table: str

    def weighted(self) -> WeightedLookup:
        """Give ignored physical inputs zero weight in the projected row index."""
        weights = [0] * self.arity
        for rank, i in enumerate(self.kept):
            weights[i] = 1 << (len(self.kept) - 1 - rank)
        return WeightedLookup(tuple(weights), self.table)


def named_orders(inputs: Sequence[int]) -> Iterator[list[int]]:
    """Yield ``inputs`` as given and with their halves in step, from either end.

    In step, two numbers compare or add bit by bit, so a diagram of either
    keeps a constant width; from the last input a sum carries one bit.
    """
    plain, half = list(inputs), (len(inputs) + 1) // 2
    step = [i for pair in range(half) for i in plain[pair::half]]
    yield from (plain, step, plain[::-1], step[::-1])


def background_prefixes(table: str) -> Iterator[tuple[int, int]]:
    """Yield an XOR mask and final contrasting index after moving its block."""
    for bit in "01":
        start = table.find(bit)
        if start < 0:
            continue
        stop = table.rfind(bit)
        suffix = (1 << (start ^ stop).bit_length()) - 1
        mask = start & ~suffix
        if mask:
            yield mask, stop & suffix


def input_weights(
    truth_table: str, n: int, *, essential: list[int] | None = None
) -> WeightedLookup:
    """Each input's row weight in the table read at its essential inputs.

    An ignored input weighs 0, so a positional embed spends nothing on it:
    holding it at 0 cannot change the answer (see :func:`read_at`).
    """
    if essential is None:
        essential = essential_inputs(truth_table, n)
    return InputProjection(
        n, tuple(essential), read_at(truth_table, essential, n)
    ).weighted()


def symmetric_lookup(projected: WeightedLookup) -> WeightedLookup | None:
    """Index an already projected binary lookup by popcount if it is symmetric."""
    weights, table = projected
    kept = sum(map(bool, weights))
    if kept < 2 or (outputs := _symmetric_outputs(table, kept)) is None:
        return None
    return WeightedLookup(tuple(int(bool(weight)) for weight in weights), outputs)


def reflected_table(table: str, n: int) -> str:
    """Reorder rows by bit-reversed index, so the last input is tested first."""
    return read_at(table, tuple(range(n - 1, -1, -1)), n)


def interchangeable_runs(table: str) -> tuple[int, ...]:
    """Return the lengths of the runs of interchangeable neighbouring inputs.

    From the least significant input.  Swapping two neighbours fixes the
    table iff every block's (0, 1) and (1, 0) quarters agree, and the swaps
    within a run generate all its orders.
    """
    runs = [1]
    quarter = 1
    while 4 * quarter <= len(table):
        same = all(
            table[at + quarter : at + 2 * quarter]
            == table[at + 2 * quarter : at + 3 * quarter]
            for at in range(0, len(table), 4 * quarter)
        )
        if same:
            runs[-1] += 1
        else:
            runs.append(1)
        quarter *= 2
    return tuple(runs)


def _input_classes(table: str, u: int, *, negated: bool = False) -> list[int]:
    """Name each input's class by its first member, from the first input.

    Members interchange: swapping two moves a row with bits (1, 0) onto
    (0, 1).  ``negated`` also joins an input that interchanges with another's
    negation, which moves (0, 0) onto (1, 1).
    """
    full = (1 << (1 << u)) - 1
    packed = int(table[::-1], 2)

    # The rows whose index bit ``p`` is 0: built a pair, 6.3 s of n = 22's 6.7.
    zero = [((1 << (1 << p)) - 1) * (full // ((1 << (2 << p)) - 1)) for p in range(u)]
    group = list(range(u))
    for i in range(u):
        for j in range(i):
            p, q = u - 1 - j, u - 1 - i
            high, low = zero[p], zero[q]
            swap = ((packed >> ((1 << p) - (1 << q))) ^ packed) & high & ~low
            if swap and negated:
                swap = ((packed >> ((1 << p) + (1 << q))) ^ packed) & high & low
            if not swap:
                group[i] = group[j]
                break
    return group


def counted_lookup(projected: WeightedLookup) -> WeightedLookup | None:
    """Index a projected lookup by how many of each interchangeable class are 1.

    Inputs the table cannot tell apart share one weight, so a class of g is
    a digit of g + 1 values, not 2^g rows: a symmetric table has u + 1.  The
    class that starts last is the lowest digit.  None when no two inputs
    interchange.
    """
    kept = [i for i, weight in enumerate(projected.weights) if weight]
    u = len(kept)
    group = _input_classes(projected.table, u)
    sizes = [group.count(g) for g in range(u)]
    if max(sizes, default=1) < 2:
        return None
    digit, span = [0] * u, 1
    for g in reversed(range(u)):
        if sizes[g]:
            digit[g], span = span, span * (sizes[g] + 1)
    table = [projected.table[0]] * span
    at = [0] * len(projected.table)
    for index in range(1, len(projected.table)):
        low = index & -index
        at[index] = at[index ^ low] + digit[group[u - low.bit_length()]]
        table[at[index]] = projected.table[index]
    weights = [0] * len(projected.weights)
    for rank, i in enumerate(kept):
        weights[i] = digit[group[rank]]
    return WeightedLookup(tuple(weights), "".join(table))


def counted_lookups(projected: WeightedLookup) -> list[WeightedLookup]:
    """Return :func:`counted_lookup`'s index and the least positive weights'.

    The second is :func:`signed_sum` without negative weights, listed where it
    differs: a carry's or a residue's inputs weigh their place values, so
    ``a + b >= 64`` over 12 inputs has 127 sums, not 729 counts by class.
    """
    found = []
    if (counted := counted_lookup(projected)) is not None:
        found.append(counted)
    if (summed := _projected_sum(projected, negative=False)) is not None:
        lookup = WeightedLookup(summed.weights, summed.outputs)
        if lookup not in found:
            found.append(lookup)
    return found


def weighted_sum(
    weights: Sequence[int],
    scale: Callable[[int], str],
    *,
    read: str,
    skip: str,
    lead: str | None = None,
) -> str:
    """Return the shortest postfix reads leaving the inputs' weighted sum.

    ``read`` pushes an input, ``skip`` reads an ignored one (``lead``, if
    given, before the first kept one), ``scale(f)`` multiplies the top by f
    and ``+`` adds.  Adjacent inputs of one weight are summed before one
    multiplication.  The sum so far may itself be multiplied between runs,
    so a run with a factor f still to come needs only its weight over f.
    Where a weight is negative, factors of either sign are tried.
    """
    # A weight and its reads, each behind the ignored ones before it.
    runs: list[tuple[int, list[str]]] = []
    first = next(i for i, weight in enumerate(weights) if weight)
    ignored = ""
    for weight in weights[first:]:
        if not weight:
            ignored += skip
            continue
        if not runs or runs[-1][0] != weight:
            runs.append((weight, []))
        runs[-1][1].append(ignored + read)
        ignored = ""
    factors = sorted({abs(weight) for weight, _ in runs} | {1})
    if min(weights) < 0:
        factors += [-factor for factor in factors]

    @cache
    def rest(at: int, pending: int) -> str:
        if at == len(runs):
            return scale(pending) if pending != 1 else ""
        weight, reads = runs[at]
        options = []
        for after in factors:
            if pending % after or weight % after or (at == 0 and after != pending):
                continue
            text = scale(pending // after) if after != pending else ""
            own = weight // after
            text += reads[0] + "+" * (at > 0 and own == 1)
            text += "".join(read + "+" for read in reads[1:])
            if own != 1:
                text += scale(own) + "+" * bool(at)
            options.append(text + rest(at + 1, after))
        return min(options, key=len)

    kept = min((rest(0, f) for f in factors if runs[0][0] % f == 0), key=len)
    return (skip if lead is None else lead) * first + kept + ignored


def _overlap(left: str, right: str) -> int:
    """Return the longest proper suffix of ``left`` that starts ``right``.

    Knuth-Morris-Pratt: trying each length is quadratic in a random table's
    sums, 9.4 times the work for 4 times the table.
    """
    borders = [0] * len(right)
    length = 0
    for text, start in ((right, 1), (left, 1)):
        length = 0
        for at in range(start, len(text)):
            while length and text[at] != right[length]:
                length = borders[length - 1]
            length += text[at] == right[length]
            if text is right:
                borders[at] = length
    return length


class SignedSum(NamedTuple):
    """Answer ``outputs[sum - low]``, the sum over the weights of the set inputs."""

    weights: tuple[int, ...]
    low: int
    outputs: str


def _sway(table: str, n: int) -> list[int]:
    """Return how far each input's ones and zeros differ in their rows' ones."""
    sway = []
    for i in range(n):
        half = 1 << (n - 1 - i)
        ones = sum(table.count("1", a, a + half) for a in range(half, 1 << n, 2 * half))
        sway.append(abs(2 * ones - table.count("1")))
    return sway


def signed_sum(
    table: str, n: int, *, negative: bool = True, swayed: bool = False
) -> SignedSum | None:
    """Weigh the inputs so that few sums decide a table that reads them all.

    From the last input back, a class of interchangeable inputs at a time,
    each takes the least weight for which the sum and the inputs still
    unweighed fix the answer; of two, the sign the last did not have, which
    puts the pairs of an equality at 0.  So a class weighs the same, an input whose
    negation belongs to it the opposite, and the bits of a residue their own
    residues.  The span of the sums so far always serves, as in a row number,
    and bounds the weight, so the sums leave no gap.  None where they are no
    fewer than the rows.  Without ``negative`` every weight is above 0.  Where
    ``swayed`` the inputs that change the answer least are weighed first.
    """
    group = _input_classes(table, n, negated=negative)
    last = {name: i for i, name in enumerate(group)}
    sway = _sway(table, n) if swayed else [0] * n
    order = sorted(range(n), key=lambda i: (-sway[i], last[group[i]], i))
    if order != sorted(order):
        rows = [0]
        for i in order:
            bit = 1 << (n - 1 - i)
            rows = [row | at for row in rows for at in (0, bit)]
        table = "".join(table[row] for row in rows)
    columns, low = [table], 0
    weights = [0] * n
    sign = 1
    for i in reversed(order):
        names: dict[str, int] = {}
        clear, marked = (
            "".join(chr(names.setdefault(c[bit::2], len(names))) for c in columns)
            for bit in (0, 1)
        )
        span = len(columns)
        above = span - _overlap(clear, marked)
        below = span - _overlap(marked, clear)
        up = not negative or (above, -sign) < (below, sign)
        weight = above if up else -below
        size = abs(weight)
        if span + size >= len(table):
            return None
        if weight > 0:
            joined = clear + marked[span - size :]
        else:
            joined = marked[:size] + clear
            low -= size
        halves = list(names)
        columns = [halves[ord(name)] for name in joined]
        weights[i] = weight
        sign = -1 if weight > 0 else 1
    return SignedSum(tuple(weights), low, "".join(columns))


def _projected_sum(
    projected: WeightedLookup, *, negative: bool = True, swayed: bool = False
) -> SignedSum | None:
    """Return :func:`signed_sum` of two or more read inputs, an ignored one at 0."""
    kept = [i for i, weight in enumerate(projected.weights) if weight]
    if len(kept) < 2:
        return None
    summed = signed_sum(projected.table, len(kept), negative=negative, swayed=swayed)
    if summed is None:
        return None
    found = dict(zip(kept, summed.weights, strict=True))
    weights = tuple(found.get(i, 0) for i in range(len(projected.weights)))
    return summed._replace(weights=weights)


def _both_ways(summed: SignedSum | None) -> list[WeightedLookup]:
    """Return a sum's index and the one with every weight negated."""
    if summed is None:
        return []
    weights, outputs = summed.weights, summed.outputs
    return [
        WeightedLookup(weights, outputs),
        WeightedLookup(tuple(-weight for weight in weights), outputs[::-1]),
    ]


def signed_lookups(projected: WeightedLookup) -> list[WeightedLookup]:
    """Return :func:`signed_sum`'s index over a projected lookup, both ways round.

    The index is the sum of ``abs(weight)`` over the inputs that are 1 at a
    positive weight and 0 at a negative one, so it starts at 0 and a reader
    only ever moves forward.  Negating every weight reverses the table.  The
    least positive weights follow where they take fewer sums: signs are chosen
    an input at a time, and inputs weighing 1 to 12 past half take 3,823 sums
    with them, 79 without.  Weighing by sway comes last, where it takes fewer
    still: 12 inputs weighing 1 to 5 in turn, past half, 368 sums to 34.
    """
    signed = _projected_sum(projected)
    plain = _projected_sum(projected, negative=False)
    if signed and plain and len(plain.outputs) >= len(signed.outputs):
        plain = None
    found = [summed for summed in (signed, plain) if summed]
    least = min((len(summed.outputs) for summed in found), default=None)
    swayed = [
        summed
        for negative in (True, False)
        if (summed := _projected_sum(projected, negative=negative, swayed=True))
        and (least is None or len(summed.outputs) < least)
    ]
    # Of the two, the signed one unless the positive one takes fewer.
    if len(swayed) == 2 and len(swayed[1].outputs) >= len(swayed[0].outputs):
        swayed.pop()
    return [lookup for summed in found + swayed for lookup in _both_ways(summed)]


class SplitLookup(NamedTuple):
    """Two indexes: ``first`` finds a bit, ``second`` weighs it with the later inputs.

    ``first`` weighs only leading inputs and ``second.weights`` only later
    ones, after ``state``, the bit's own weight.  Its signs read as
    :func:`signed_lookups`'.
    """

    first: WeightedLookup
    state: int
    second: WeightedLookup

    def blocks(self) -> tuple[str, str]:
        """Return the entries the later inputs index at the bit's 0 and its 1."""
        reach = sum(map(abs, self.second.weights)) + 1
        clear, held = max(0, -self.state), max(0, self.state)
        table = self.second.table
        return table[clear : clear + reach], table[held : held + reach]


def split_tables(table: str, n: int) -> Iterator[tuple[int, str, str]]:
    """Yield ``m``, a bit's table over the first ``m`` inputs, and the rest's.

    The second table reads the bit, then the inputs after ``m``.  Only an
    ``m`` that leaves two tables, reads its last input and one more counts.
    """
    for m in range(2, n):
        size = 1 << (n - m)
        names: dict[str, str] = {}
        outputs = []
        for at in range(0, len(table), size):
            outputs.append(names.setdefault(table[at : at + size], str(len(names))))
            if len(names) > 2:
                break
        else:
            bits = "".join(outputs)
            alone = bits[::2] == bits[1::2] or bits == bits[:2] * (len(bits) // 2)
            if len(names) == 2 and not alone:
                yield m, bits, "".join(names)


def split_chains(table: str, n: int) -> Iterator[tuple[str, ...]]:
    """Yield the tables of each split, then of longer chains of splits.

    Every table after the first reads the bit before it, then its own inputs,
    of which at least one matters.  A chain of three or more tables has the
    fewest entries of its length; the lengths stop where that stops falling.
    ``f(x) ^ g(y) ^ h(z)`` over thirds is 2^(n/3) entries and twice that twice.
    """
    points = []
    for m, bits, rest in split_tables(table, n):
        half = len(rest) // 2
        if len({*rest[:half]}) > 1 or len({*rest[half:]}) > 1:
            points.append(m)
            yield bits, rest
    # Fewest entries of the first tables up to each point, and their points.
    ends: dict[int, tuple[int, tuple[int, ...]]] = {m: (1 << m, (m,)) for m in points}
    fewest = min((size + (2 << n - m) for m, (size, _) in ends.items()), default=0)
    while ends:
        ends = {
            m: min((ends[k][0] + (2 << m - k), (*ends[k][1], m)) for k in before)
            for m in points
            if (before := [k for k in ends if k < m])
        }
        total, chain = min(
            ((size + (2 << n - m), at) for m, (size, at) in ends.items()),
            default=(fewest, ()),
        )
        if total >= fewest:
            return
        fewest = total
        tables, rest = [], table
        for m in chain:
            size = 1 << (n - m)
            names: dict[str, str] = {}
            blocks = (rest[at : at + size] for at in range(0, len(rest), size))
            bits = "".join(names.setdefault(b, str(len(names))) for b in blocks)
            tables.append(bits)
            rest = "".join(names)
        yield (*tables, rest)


def split_lookups(
    projected: WeightedLookup,
    price: Callable[[WeightedLookup], int],
    *,
    signed: bool = True,
) -> Iterator[SplitLookup]:
    """Yield a split after each two or more leading inputs that leave two tables.

    ``g(x) ^ h(y)`` or ``g(x) and h(y)`` over halves is 2^(n/2) entries and
    twice that, not 2^n.  A stage takes the cheapest by ``price`` of its row
    index, its class counts and, if ``signed``, its signed sums.
    """
    u = sum(map(bool, projected.weights))
    for _, *tables in split_tables(projected.table, u):
        yield from _staged(projected, tables, price, signed=signed)


def chained_lookups(
    projected: WeightedLookup,
    price: Callable[[WeightedLookup], int],
    *,
    signed: bool = True,
) -> Iterator[list[SplitLookup]]:
    """Yield the splits of each of :func:`split_chains`, in order.

    A split's second index is the next one's first.
    """
    u = sum(map(bool, projected.weights))
    for tables in split_chains(projected.table, u):
        yield _staged(projected, tables, price, signed=signed)


def _staged(
    projected: WeightedLookup,
    tables: Sequence[str],
    price: Callable[[WeightedLookup], int],
    *,
    signed: bool,
) -> list[SplitLookup]:
    """Index each table by the inputs that are its own, the cheapest way."""

    def cheapest(outputs: str) -> WeightedLookup:
        plain = input_weights(outputs, len(outputs).bit_length() - 1)
        found = (plain, *counted_lookups(plain))
        # A reader that only steps forward cannot use a negative weight.  The
        # positive sums are not turned: a price of the table alone would miss
        # what negating costs, 14 characters of Suffolk's.
        turned = _both_ways(_projected_sum(plain)) if signed else ()
        return min((*found, *turned), key=price)

    kept = (i for i, weight in enumerate(projected.weights) if weight)
    states, stages = [], []
    for at, found in enumerate(map(cheapest, tables)):
        own = found.weights[at > 0 :]
        placed = dict(zip(islice(kept, len(own)), own, strict=True))
        weights = tuple(placed.get(i, 0) for i in range(len(projected.weights)))
        states.append(found.weights[0])
        stages.append(WeightedLookup(weights, found.table))
    return [
        SplitLookup(first, state, second)
        for (first, second), state in zip(pairwise(stages), states[1:], strict=True)
    ]


def signed_sums(projected: WeightedLookup) -> list[SignedSum]:
    """Return :func:`counted_lookups`'s indexes and :func:`signed_sum`'s.

    An ignored input weighs 0.  ``sum - low`` is also what the weights'
    sizes add to where a negative one counts its input's zero, not its one.
    One read input is a count as it stands; a constant has no index.
    """
    weights, table = projected
    if len(table) <= 2:
        return [SignedSum(weights, 0, table)] * (len(table) == 2)
    found = [
        SignedSum(lookup.weights, 0, lookup.table)
        for lookup in counted_lookups(projected)
    ]
    signed = _projected_sum(projected)
    if signed is not None and signed not in found:
        found.append(signed)
    return found
