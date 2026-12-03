"""Sweep lengths and peak live tape payload for the generated layouts."""

from collections.abc import Callable
from decimal import Decimal
from math import isqrt
from typing import NamedTuple

from esolangs.languages.turing_code.interpreter import _parse


def _width(x: int) -> int:
    return max(1, x.bit_length())


def execution_terms(n: int, program: str) -> dict[str, int]:
    """Count both trips over the remaining input and table at each live read."""
    prefix = program.split("[", 1)[1].split("]", 1)[0].split(",")
    if '""' not in prefix:
        return {"E": n + 1 + int("0,1,Z,H" in program)}
    marker = prefix.index('""')
    cells = len(prefix) - marker - 2
    essential = [
        i
        for i in range(marker)
        if prefix[i] == "?" and (i == 0 or prefix[i - 1] != "3")
    ]
    steps = sum(2 * cells + 2 * (marker - i - 1) + 5 for i in essential)
    return {"E": steps + 2 * (n - len(essential)) + cells + 3}


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """Maximize a partial decode sweep over reachable prefixes and head positions."""
    rules, tape, initial = _parse(program.replace("?", "2"))
    if initial == "C":
        return {
            "W": sum(_width(i) + 2 for i in range(n)) + _width(n) + 8 * ("H" in program)
        }
    marker = next(i for i, value in tape.items() if value == "")
    end = max(tape)
    cells = [int(tape[i]) for i in range(marker + 1, end)]
    # All unread slots attain width two. A skip marker also costs two bits.
    suffix = [0] * (marker + 1)
    for i in reversed(range(marker)):
        suffix[i] = suffix[i + 1] + _width(i) + 2
    reads = [i for i in range(marker) if tape[i] != 3 and (i == 0 or tape[i - 1] != 3)]
    depth = len(reads) - (len(cells).bit_length() - 1)
    best = suffix[0] + sum(map(_width, cells))

    def decode(level: int, values: list[int]) -> None:
        nonlocal best
        if level == depth:
            return
        start = suffix[reads[level] + 1] + sum(map(_width, values))
        for state in ("K", "D"):
            live = start
            children = []
            for value in values:
                child = int(rules[state][value][0])
                live += _width(child) - _width(value)
                best = max(best, live)
                children.append(child)
            decode(level + 1, children)

    decode(0, cells)
    # All address bits, marker and end survive decoding. Filtering only erases
    # cells. Every run reaches the end address and writes a one-character state.
    fixed = sum(_width(i) for i in range(marker, end + 1)) + 8
    return {"W": fixed + best + _width(end) + 8}


def _digits(value: int) -> int:
    """Decimal width without the interpreter's integer-to-string limit."""
    return Decimal(value).adjusted() + 1


def _digits_through(last: int) -> int:
    width = _digits(last)
    power: int = 10**width
    return width * (last + 1) - (power - 10) // 9


def _packed_cost(m: int, depth: int) -> int:
    """Price full dictionaries and first-appearance tape codes at this depth."""
    if not depth:
        return 265 + (2 << m)
    counts = [1 << (1 << level) for level in range(depth + 1)]
    # True is code 1. The top alphabet starts at 2, then its children,
    # with false last. A full level contains every ordered child pair.
    end = 2 + sum(counts[1:])
    widths = [1 + _digits(end)]
    for count in counts[1:]:
        widths.append(_digits_through(end - 1) - _digits_through(end - count - 1))
        end -= count
    rules = 265 + 6 * (widths[0] - 2)
    for level in range(1, depth + 1):
        count, width = counts[level], widths[level]
        rules += 12 * count + 2 * width + 2 * counts[level - 1] * widths[level - 1]
        if level < depth:
            rules += 6 * count + 2 * width  # B crosses every lower code.
    cells = 1 << (m - depth)
    # Tape codes follow first appearance: each code once, then every other
    # cell on the widest, 2 + counts[depth] - 1.
    widest = _digits(1 + counts[depth])
    return rules + cells + widths[depth] + (cells - counts[depth]) * widest


def full_depth(m: int) -> int:
    """Largest depth whose complete alphabet fits at least once."""
    depth = 0
    while 1 << (depth + 1) <= m - depth - 1:
        depth += 1
    return depth


def _pair_thresholds(masks: int) -> tuple[list[tuple[int, int]], int]:
    """Return mandatory and available pair counts at each digit deficit."""
    width = _digits(masks + 1)
    # Counts by missing digits relative to the widest code in 2..masks+1.
    counts = [
        min(masks + 2, 10**digits) - max(2, 10 ** (digits - 1))
        for digits in range(width, 0, -1)
    ]
    by_cost = [0] * (2 * width - 1)
    for i, left in enumerate(counts):
        for j, right in enumerate(counts):
            by_cost[i + j] += left * right
    thresholds = []
    available = 0
    for cost, count in enumerate(by_cost[:-1]):
        available += count
        # The shorter ranks appear first. Introducing the first N-1 of
        # these N ranks needs N/2 distinct pairs made only of short names.
        short = sum(counts[cost // 2 + 1 :])
        thresholds.append((short // 2, available))
    initial = sum(i * count for i, count in enumerate(counts))
    return thresholds, initial


def _partial_cost(cells: int, pairs: int, lower_count: int) -> int:
    """Bound one packed depth with this many distinct top entries."""
    digits = _digits(pairs + lower_count + 2)
    fixed = 265 + 6 * (digits - 1)
    # Complete each lower dictionary. The four leaf pairs reference
    # the two bit names four times each. Other children use at most
    # the largest width in the completed numbering.
    lower = lower_count * (18 + 4 * digits) + 4 * (1 + digits)
    lower += 2 * (lower_count - 4) * digits
    widths = _digits_through(pairs + 1) - 2
    top = pairs * (12 + 2 * digits) + 2 * widths
    tape = cells + widths + (cells - pairs) * _digits(pairs + 1)
    return fixed + lower + top + tape


def _pair_peak(m: int, depth: int) -> tuple[int, int]:
    """Price adjacent packing depths jointly by the number of distinct pairs."""
    base = _packed_cost(m, depth)
    cells = 1 << (m - depth - 1)
    masks = 1 << (1 << depth)
    lower_count = sum(1 << (1 << level) for level in range(1, depth + 1))
    narrow = 10 ** (_digits(masks + 1) - 1) - 2
    limit = min(masks**2, cells)
    # Pair every narrow name once, then use every wide-wide pair.
    # Through this count the shallow price loses no additional digits.
    flat = min(limit, narrow // 2 + (masks - narrow) ** 2)
    next_price = _partial_cost(cells, flat, lower_count)
    if next_price >= base or flat == limit:
        return min(base, next_price), flat
    thresholds, initial = _pair_thresholds(masks)

    def prices(pairs: int) -> tuple[int, int]:
        # Each pair pays once at each threshold below its digit deficit.
        # Full-dictionary tape pricing already deducts the first appearances.
        deficit = sum(
            max(min(pairs, mandatory), pairs - available)
            for mandatory, available in thresholds
        )
        shallow = base - max(0, deficit - initial)
        return shallow, _partial_cost(cells, pairs, lower_count)

    # The shallow price decreases and the deep price increases. Their
    # minimum peaks on one side of the first crossing or at an endpoint.
    low, high = flat + 1, limit
    while low < high:
        mid = (low + high) // 2
        shallow, deep = prices(mid)
        if deep < shallow:
            low = mid + 1
        else:
            high = mid
    return max((min(prices(k)), k) for k in (low, max(1, low - 1)))


def _uniform_deficit(masks: int, last: int) -> int:
    """Missing digits in the final last ranks of a complete tape alphabet."""
    return last * _digits(masks + 1) - (
        _digits_through(masks + 1) - _digits_through(masks + 1 - last)
    )


def uniform_packing(n: int) -> tuple[int, int] | None:
    """Certified depth and child band, when the complete dictionary wins."""
    plan = packing_plan(n)
    return None if plan is None else (plan[0], plan[1])


def packing_plan(n: int) -> tuple[int, int, int, int] | None:
    """Return depth, child band, distinct first-cycle pairs and repeat start."""
    if n < 142:
        return None
    last = full_depth(n)
    return _packing_at(n, last, last) or _packing_at(n, last - 1, last)


def packing_interval(depth: int) -> tuple[int, int, int] | None:
    """Inclusive arity interval and child band certifying a full packed dictionary."""
    if depth < 7:
        return None
    length = 1 << depth
    masks = 1 << length
    children = 1 << (length // 2)
    child_width = _digits(children + 1)
    child_chars = children + _digits_through(children + 1) - 2
    band = children
    # Reserve a quarter-character per top tape entry for the dictionary.
    # If a uniform child tape falls short, repeat only the widest children.
    if 8 * child_chars < children * (4 * (_digits(masks + 1) + 1) + 1):
        wide = children + 2 - 10 ** (child_width - 1)
        band = 1 << (wide.bit_length() - 1)
    if band * band < children:
        return None
    suffix = _uniform_suffix(masks, band)
    capacity = suffix * (suffix // band) * (band - 1)
    first = length + 2 * depth + 6
    last = min(2 * length, depth + (capacity + masks // 2).bit_length())
    return (first, last, band) if first <= last else None


def _packing_at(n: int, depth: int, last: int) -> tuple[int, int, int, int] | None:
    length = 1 << depth
    masks = 1 << length
    children = 1 << (length // 2)
    if depth == last:
        interval = packing_interval(depth)
        if interval is not None and interval[0] <= n <= interval[1]:
            return depth, interval[2], (1 << (n - depth - 1)) - masks // 2, 0

    digits = _digits(masks + 1)
    rows = 1 << n
    cells = rows // (2 * length)
    price = _packed_cost(n, depth)
    # Projected inputs either still admit this depth or fit the unpacked tape.
    if 265 + length * masks + 2 * n + 51 >= price or (digits + 1) * cells <= 2 * n + 51:
        return None
    for lower in range(depth - 1):
        alphabet = 1 << (1 << lower)
        repeats = (rows >> lower) // alphabet - 1
        if (
            _packed_cost(n, lower) - repeats * _uniform_deficit(alphabet, alphabet)
            < price
        ):
            return None
    prefix_loss = (2 * children - 1) * _uniform_deficit(children, children)
    previous = _packed_cost(n, depth - 1) - prefix_loss

    def balanced(exponent: int) -> bool:
        band = 1 << exponent
        loss = (4 * cells - 2 * masks) // band * _uniform_deficit(children, band)
        return previous - loss >= price

    # Enlarging the band can only reduce its mean width. Keep the largest
    # feasible band to retain as many balanced child ranks as possible.
    low, high = length // 4, length // 2
    if not balanced(low):
        return None
    while low < high:
        mid = (low + high + 1) // 2
        if balanced(mid):
            low = mid
        else:
            high = mid - 1
    band = 1 << low
    suffix = _uniform_suffix(masks, band)
    pairs = cells - masks // 2
    capacity = suffix * (suffix // band) * (band - 1)
    steps = min(pairs, capacity) // (2 * band)
    if depth < last:
        top = cells // 2
        following = (12 + 2 * _digits(top + 2)) * top + 2 * (
            _digits_through(top + 1) - 2
        )
        lower_count = sum(1 << (1 << j) for j in range(1, depth + 1))
        # Leave enough headroom for the next compulsory packing to stop.
        low, high = 0, steps
        while low < high:
            mid = (low + high + 1) // 2
            if (
                _partial_cost(cells, masks // 2 + mid * 2 * band, lower_count)
                < following
            ):
                low = mid
            else:
                high = mid - 1
        steps = low
    if not steps:
        return None
    available = steps * 2 * band
    count = masks // 2 + available
    width = _digits(count + 1)
    start = max(0, 10 ** (width - 1) - 2 - masks // 2)
    start = -(-start // band) * band
    repeat = available - start
    extra = cells - count
    if extra and (repeat <= 0 or extra // 2 > repeat * (repeat // band) * (band - 1)):
        return None
    deficit = _uniform_deficit(count, count)
    deeper = (12 + 4 * width) * count + (width + 1) * cells - 3 * deficit
    if deeper <= price:
        return None
    return depth, band, available, start


def _uniform_suffix(masks: int, band: int) -> int:
    wide: int = masks - (10 ** (_digits(masks + 1) - 1) - 2)
    return min(band * (band - 1), wide) // band * band


class Crossing(NamedTuple):
    """A priced witness with an optional limit on fresh pairs before the tail."""

    depth: int
    pairs: int
    band: int
    fresh: int | None
    price: int


def transition_plan(n: int) -> Crossing | None:
    """Certify an adjacent-depth crossing and the subsequent stopping price."""
    if n < 142:
        return None
    depth = full_depth(n) - 1
    length = 1 << depth
    masks = 1 << length
    cells = 1 << (n - depth - 1)
    price, count = _pair_peak(n, depth)
    narrow = 10 ** (_digits(masks + 1) - 1) - 2
    wide = masks - narrow
    medium = 9 * (narrow + 2) // 10
    excess = count - wide**2 - narrow // 2
    both_medium = max(0, excess - 2 * medium * wide)
    if excess < 0 or both_medium > medium * (medium - 2):
        return None
    lower_count = sum(1 << (1 << j) for j in range(1, depth + 1))
    deep = _partial_cost(cells, count, lower_count)
    if _digits(count + 2) != _digits(count + lower_count + 2):
        return None
    if min(_packed_cost(n, depth) - excess - both_medium, deep) != price:
        return None
    children = 1 << (length // 2)
    if wide < children * isqrt(children):
        return None
    width = _digits(count + 1)
    top = cells // 2
    for loss in (0, 1):
        usable = count + 2 - 10 ** (width - 1 - loss)
        band = 1 << (min(wide, isqrt(usable)).bit_length() - 1)
        if band < children:
            continue
        suffix = band * (band - 1)
        capacity = suffix * (band - 1) ** 2
        fresh = None
        names = top
        if loss:
            # Reserve the last pair name for the constant tail. The other
            # repeats can each lose one digit from the middle-depth price.
            prefix = (count + 1) // 2
            fresh = min(
                capacity - suffix, top - prefix - 1, (deep - price - count % 2) // 2
            )
            if fresh < 0:
                continue
            names = prefix + fresh + 1
        elif (cells - count) // 2 > capacity:
            continue
        widths = _digits_through(names + 1) - 2
        following = (12 + 2 * _digits(names + 2)) * names + 3 * widths
        following += top + (top - names) * _digits(names + 1)
        if following >= deep:
            break
    else:
        return None
    for j in range(depth):
        alphabet = 1 << (1 << j)
        width = 1 + _digits(alphabet + 1)
        entries = 1 << (depth + 1 - j)
        # The prefix is a subset of all ordered pairs. Complete repeat
        # groups are uniform. Charge every leftover group entry its full width.
        loss = (masks**2 + cells - count) * _uniform_deficit(alphabet, alphabet)
        lower = ((cells - 2 * band - 1) * width * alphabet - loss) * entries
        if lower < price * alphabet:
            return None
    projected = max(265 + length * masks, _packed_cost(n - 1, depth))
    if projected + 2 * n + 51 >= price:
        return None
    return Crossing(depth, count, band, fresh, price)


class ThreeDepth(NamedTuple):
    """Two partial dictionary sizes and their attained shallow price."""

    depth: int
    pairs: int
    groups: int
    price: int


def _first_crossing(low: int, high: int, reaches: Callable[[int], bool]) -> int:
    while low < high:
        mid = (low + high) // 2
        if reaches(mid):
            high = mid
        else:
            low = mid + 1
    return low


def three_depth_plan(n: int) -> ThreeDepth | None:
    """Certify three packing depths at the last decimal-width increase."""
    if n < 142:
        return None
    depth = full_depth(n) - 1
    length = 1 << depth
    masks = 1 << length
    children = 1 << (length // 2)
    narrow = 10 ** (_digits(masks + 1) - 1) - 2
    wide = masks - narrow
    cells = 1 << (n - depth - 1)
    top = cells // 2
    flat = wide**2 + narrow // 2
    # An additional mixed pair in this interval costs one shallow digit.
    start = 10 ** (_digits(masks**2 + 1) - 1) - 1
    stop = min(cells, masks**2, flat + 2 * wide * (9 * (narrow + 2) // 10))
    if wide < 4 * children or not flat <= start <= stop:
        return None
    base = _packed_cost(n, depth)
    below = sum(1 << (1 << j) for j in range(1, depth + 1))
    short = start - 1

    def deepest(groups: int) -> int:
        return _partial_cost(top, groups, below + masks**2)

    def can_reach(pairs: int, price: int) -> bool:
        surplus = _partial_cost(cells, pairs, below) - price
        if surplus < 0:
            return False
        # Each group beyond the wide square and compulsory short prefix
        # needs another short tape occurrence at the middle depth.
        groups = min(top, pairs**2, (pairs - short) ** 2 + short // 2 + surplus)
        return deepest(groups) >= price

    pairs = _first_crossing(start, stop, lambda k: can_reach(k, base - (k - flat)))
    price = base - (pairs - flat)
    if _partial_cost(cells, start - 1, below) > price or not can_reach(pairs, price):
        return None
    if pairs > start and can_reach(pairs - 1, price + 1):
        return None
    thresholds, initial = _pair_thresholds(masks)
    deficit = sum(
        max(min(pairs, required), pairs - cap) for required, cap in thresholds
    )
    if base - max(0, deficit - initial) > price:
        return None

    widest = pairs - short
    middle = _partial_cost(cells, pairs, below)
    free = widest**2 + short // 2
    if free > top:
        return None
    groups = _first_crossing(free, top, lambda r: deepest(r) >= middle - (r - free))
    mixed = groups - free
    partners = -(-mixed // widest)
    if not price <= middle - mixed <= deepest(groups):
        return None
    if _digits(pairs + 2) != _digits(pairs + below + 2) or _digits(
        groups + 2
    ) != _digits(groups + below + masks**2 + 2):
        return None
    # Two complete final rectangles cover the deepest decoder. All mixed
    # partners must still fall inside the four reserved child bands.
    band = 4 * children
    if (
        widest < 2 * masks - children
        or widest + partners > band * (band - 1)
        or partners > 9 * (short + 2) // 10
    ):
        return None
    unbalanced = 2 * children * (3 * widest + partners + 10) + 3 * widest
    for j in range(depth):
        alphabet = 1 << (1 << j)
        width = 1 + _digits(alphabet + 1)
        if 1 + _digits(max(2, alphabet - 2)) != width:
            return None
        loss = (masks**2 + cells - pairs) * _uniform_deficit(alphabet, alphabet)
        entries = 1 << (depth + 1 - j)
        if (
            (cells - unbalanced) * width * alphabet - loss
        ) * entries < price * alphabet:
            return None
    if max(265 + length * masks, _packed_cost(n - 1, depth)) + 2 * n + 51 >= price:
        return None
    return ThreeDepth(depth, pairs, groups, price)


def size_and_inputs(n: int) -> tuple[int, int]:
    """Maximum size and the projected input count that attains it."""
    packing = uniform_packing(n)
    if packing is not None:
        return 36 + 2 * n + _packed_cost(n, packing[0]), n
    transition = transition_plan(n)
    if transition is not None:
        return 36 + 2 * n + transition.price, n
    triple = three_depth_plan(n)
    if triple is not None:
        return 36 + 2 * n + triple.price, n
    return max(
        (
            36
            + 2 * n
            + 2 * (n - m)
            + 51 * (m < n)
            + min(
                _pair_peak(m, d)[0] if d >= 2 else _packed_cost(m, d)
                for d in range(full_depth(m) + 1)
            ),
            m,
        )
        for m in range(1, n + 1)
    )


def size_terms(n: int, _: str) -> dict[str, int]:
    """Return the attained upper envelope across input projections."""
    return {"S": size_and_inputs(n)[0]}
