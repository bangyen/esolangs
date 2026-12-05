"""Named witnesses for the generated resource bounds."""

from collections import deque
from heapq import heappop, heappush
from itertools import accumulate, chain, islice, product
from math import isqrt

from esolangs.languages.brainif.tests.formulas import _upper_chains
from tests.proofs._witness_builders import _brainif_worst
from tests.support.witness_tables import uniform_word_cycle


def _longest_path(n: int) -> str:
    """Make each lower residual on the all-one row take both gotos."""
    if n <= 3:
        return ("10", "1110", "10111010")[n - 1]
    a, b, c, d = "00", "01", "10", "11"
    for _ in range(n - 3):
        a, b, c, d = a + b, c + d, a + c, c + c
    return a + b + c + d


def _visible_eight_row_pairs(n: int) -> str:
    word = _six_input_size()
    four = tuple(word[start : start + 4] for start in range(0, 64, 4))
    fresh = tuple(zip(four[::2], four[1::2], strict=True))
    if n == 9:
        first = fresh[0][0]
        wide = tuple(left for left, _ in fresh[1:])
        repeats = chain(product(wide, repeat=2), ((first, other) for other in wide))
        return "".join(a + b for a, b in chain(fresh, repeats))
    special = (0, 4, 8) if n == 7 else (0, 8, 16)
    slots = (*range(7), 8) if n == 7 else (*range(6), 8, 16)
    active = dict(zip(slots, fresh, strict=True))
    wide = tuple(left for slot, (left, _) in active.items() if slot not in special)
    remaining = product(wide, repeat=2)
    return "".join(
        a + b
        for a, b in (
            active[slot] if slot in active else next(remaining)
            for slot in range(1 << (n - 3))
        )
    )


def _four_digit_tail_size() -> str:
    """Route nine activations to the last hidden name and its wide successor."""
    symbols = ("01", "00", "10", "11")
    prefix = ((0, 3), (0, 0), (1, 3), (0, 1), (1, 0), (1, 1), (2, 3), (3, 0))
    rest = (pair for pair in product(range(4), repeat=2) if pair not in prefix)
    words = tuple(symbols[a] + symbols[b] for a, b in chain(prefix, rest))
    visible = (*words[:8:2], *words[8:])
    hidden = words[1:8:2]
    activations = chain(
        zip(visible[:3], hidden[:3], strict=True),
        ((left, hidden[3]) for left in visible[3:]),
    )
    repeats = islice(product(visible[1:], repeat=2), 116)
    return "".join(a + b for a, b in chain(activations, repeats))


def _complete_eight_row_pairs() -> str:
    """Attach all four-row names, postponing every one except the root in source."""
    symbols = ("01", "00", "10", "11")
    owners = ((0, 3), (1, 3), (2, 3), (3, 0))
    last = (0, 0)
    others = (
        pair for pair in product(range(4), repeat=2) if pair not in (*owners, last)
    )
    labels = tuple(symbols[a] + symbols[b] for a, b in chain(owners, others, (last,)))
    prefix = [(0, 15)]
    for left in range(1, 15):
        prefix.extend(((left, 15), (left, left)))
    prefix.append((15, 0))
    used = set(prefix)
    rest = (pair for pair in product(range(16), repeat=2) if pair not in used)
    return "".join(labels[a] + labels[b] for a, b in chain(prefix, rest))


def _saturated_tail_size(n: int) -> str:
    """Place repeated eight-row names past the four-digit boundary."""
    leaves = 1 << (n - 4)
    heads = tuple(_upper_chains(leaves))
    starts = tuple(accumulate((lines for lines, _ in heads), initial=1))[:-1]
    boundary = 10000 if n >= 15 else 1000
    root_attachments = 56 if n == 15 else 6
    if n >= 15:
        cut = (82, 65, 38)[n - 15]
        late_slots = (
            slot
            for index, ((lines, slot), address) in enumerate(
                zip(heads, starts, strict=True)
            )
            if index >= cut
            and address + 3 * cut + root_attachments + lines - 1 >= boundary
        )
    else:
        cut = next(index for index, address in enumerate(starts) if address >= boundary)
        late_slots = (slot for _, slot in heads[cut:])
    first = (slot for _, slot in heads[:cut])
    active = set(chain(first, sorted(late_slots)[: 128 - cut]))
    wide: set[int] = set()
    address = 1
    for lines, slot in heads:
        if slot in active and address + lines - 1 >= boundary:
            wide.add(slot)
        address += lines + 3 * (slot in active) + root_attachments * (slot == 0)

    layers = _ordered_octets(root_zero=n == 15)
    fresh = iter(zip(layers[::2], layers[1::2], strict=True))
    visible: list[str] = []
    available: deque[tuple[str, str]] = deque()
    blocks = []
    for slot in range(leaves):
        if slot in active:
            left, right = next(fresh)
            if slot in wide:
                for previous in visible:
                    available.extend(((left, previous), (previous, left)))
                available.append((left, left))
                visible.append(left)
        else:
            left, right = available.popleft()
        blocks.append(left + right)
    return "".join(blocks)


def _ordered_octets(*, root_zero: bool) -> tuple[str, ...]:
    """Order four-row owners in hidden octets after the root."""
    symbols = ("01", "00", "10", "11") if root_zero else ("10", "00", "11", "01")
    owners = ((0, 3), (1, 3), (2, 3), (3, 0))
    last = (0, 0)
    others = (
        pair for pair in product(range(4), repeat=2) if pair not in (*owners, last)
    )
    four = tuple(symbols[a] + symbols[b] for a, b in chain(owners, others, (last,)))
    return _hidden_owner_blocks(four)


def _hidden_owner_blocks(words: tuple[str, ...]) -> tuple[str, ...]:
    """Introduce each new owner after the root in the right block of a pair."""
    last = len(words) - 1
    prefix = [(0, last), (1, last)]
    for index in range(1, last - 1):
        prefix.extend(((index, index), (index + 1, last)))
    prefix.extend(((last - 1, last - 1), (last, 0)))
    used = set(prefix)
    rest = (pair for pair in product(range(len(words)), repeat=2) if pair not in used)
    return tuple(words[a] + words[b] for a, b in chain(prefix, rest))


def _six_digit_size(n: int) -> str:
    """Place all 181 nonroot owners at the widest available addresses."""
    leaves = 1 << (n - 4)
    heads = tuple(_upper_chains(leaves))
    root_zero = n == 18
    root_lines = 56 if root_zero else 6
    middle_count = 94 if root_zero else 0
    address = 1
    middle = []
    for lines, slot in heads:
        if address + lines - 1 >= 10000:
            middle.append(slot)
        address += lines + (3 + root_lines) * (slot == 0)
    active = {0, *sorted(middle)[:middle_count]}
    address = 1
    late = []
    for lines, slot in heads:
        if address + lines - 1 >= 100000:
            late.append(slot)
        address += lines + 3 * (slot in active) + root_lines * (slot == 0)
    wide = set(sorted(late)[: 181 - middle_count])
    active.update(wide)
    octets = _ordered_octets(root_zero=root_zero)
    pairs = list(zip(octets[::2], octets[1::2], strict=True))
    sibling = pairs[96][0]
    for index in range(16, 70):
        left, other = pairs[index]
        pairs[index] = left, sibling
        pairs.append((other, sibling))
    reserved = set(pairs)
    owners = dict(zip(sorted(active), pairs, strict=True))
    visible: dict[str, int] = {}
    available: list[tuple[int, str, str]] = []
    blocks = []
    for slot in range(leaves):
        if slot in owners:
            left, right = owners[slot]
            if slot:
                digits = 6 if slot in wide else 5
                visible[left] = digits
                for previous, price in visible.items():
                    for pair in ((left, previous), (previous, left)):
                        if pair not in reserved:
                            heappush(available, (-digits - price, *pair))
                        if left == previous:
                            break
        else:
            _, left, right = heappop(available)
        blocks.append(left + right)
    return "".join(blocks)


def _all_sixteen_row_blocks() -> str:
    """Use every ordered octet pair once, delaying 255 owners past line 99,999."""
    leaves = 65536
    address = 1
    late = []
    for lines, slot in _upper_chains(leaves):
        if address + lines - 1 >= 100000:
            late.append(slot)
        address += lines + 9 * (slot == 0)
    active = [0, *sorted(late)[:255]]
    octets = _ordered_octets(root_zero=False)
    successor = [(index, (index + 1) % 256) for index in range(256)]
    owners = dict(zip(active, successor, strict=True))
    reserved = set(successor)
    available: list[tuple[int, int]] = []
    blocks = []
    for slot in range(leaves):
        if slot in owners:
            left, right = owners[slot]
            for previous in range(left):
                available.extend(
                    pair
                    for pair in ((left, previous), (previous, left))
                    if pair not in reserved
                )
            available.append((left, left))
        else:
            left, right = available.pop()
        blocks.append(octets[left] + octets[right])
    return "".join(blocks)


def _all_sixteen_row_children() -> str:
    """Hide every new octet owner after the root in an unselected sixteen-row node."""
    leaves = 65536
    active = set(range(512))
    heads = tuple(_upper_chains(leaves))
    for _, slot in heads:
        active.add(slot)
        if len(active) == leaves // 2:
            break
    owners = _sixteen_row_owners(active, root_zero=False)
    address = 1
    wide = set()
    for lines, slot in heads:
        if slot < 512 and address + lines - 1 >= 100000:
            wide.add(slot)
        address += lines + 3 * (slot in active) + 9 * (slot == 0)
    repeats = product((owners[slot][0] for slot in sorted(wide)), repeat=2)
    blocks = []
    for slot in range(leaves):
        left, right = owners[slot] if slot in owners else next(repeats)
        blocks.append(left + right)
    return "".join(blocks)


def _sixteen_row_owners(
    active: set[int], *, root_zero: bool
) -> dict[int, tuple[str, str]]:
    octets = _ordered_octets(root_zero=root_zero)
    # The last octet first occurs as the right child of the root's pair.
    octets = (octets[0], *octets[2:], octets[1])
    words = _hidden_owner_blocks(octets)
    return dict(
        zip(sorted(active), zip(words[::2], words[1::2], strict=True), strict=True)
    )


def _seven_digit_size() -> str:
    """Reserve 88 late owners, leaving the suffix free for seven-digit pairs."""
    leaves = 131072
    heads = tuple(_upper_chains(leaves))
    early = set(range(512))
    address = 1
    for lines, slot in heads:
        if address >= 100000:
            break
        if slot < 123270:
            early.add(slot)
        address += lines + 3 * (slot in early)
    for slot in range(leaves):
        early.add(slot)
        if len(early) == 32768 - 88:
            break
    address = 1
    late_slots = []
    six_slots = []
    for lines, slot in heads:
        target = address + lines - 1
        if target >= 1000000:
            late_slots.append(slot)
        elif slot < 512 and target >= 100000:
            six_slots.append(slot)
        address += lines + 3 * (slot in early) + 59 * (slot == 0)
    late = set(sorted(late_slots)[:88])
    owners = _sixteen_row_owners(early | late, root_zero=True)
    six = [owners[slot][0] for slot in sorted(six_slots)]
    repeats = product(six, repeat=2)
    seven: list[str] = []
    both: list[tuple[str, str]] = []
    mixed: list[tuple[str, str]] = []
    blocks = []
    for slot in range(leaves):
        if slot in owners:
            left, right = owners[slot]
            if slot in late:
                for other in seven:
                    both.extend(((left, other), (other, left)))
                both.append((left, left))
                seven.append(left)
                mixed.extend((left, other) for other in six)
                mixed.extend((other, left) for other in six)
        elif both:
            left, right = both.pop()
        elif mixed:
            left, right = mixed.pop()
        else:
            left, right = next(repeats)
        blocks.append(left + right)
    return "".join(blocks)


def _wide_pair_size(n: int) -> str:
    """Give every repeated thirty-two-row block two seven-digit children."""
    leaves = 1 << (n - 5)
    wide_count = isqrt(leaves - 32768 - 1) + 1
    early_count = 32768 - wide_count
    heads = tuple(_upper_chains(leaves))
    early = set()
    address = 1
    for lines, slot in heads:
        if address >= 100000:
            break
        early.add(slot)
        address += lines + 3 + 9 * (slot == 0)
    eligible = []
    for lines, slot in heads:
        if slot in early:
            continue
        if address + 3 * early_count + lines >= 1000000:
            break
        eligible.append(slot)
        address += lines
    early.update(sorted(eligible)[: early_count - len(early)])
    address = 1
    eligible = []
    for lines, slot in heads:
        if address + lines - 1 >= 1000000:
            eligible.append(slot)
        address += lines + 3 * (slot in early) + 9 * (slot == 0)
    wide = set(sorted(eligible)[:wide_count])
    owners = _sixteen_row_owners(early | wide, root_zero=False)
    visible: list[str] = []
    pairs: list[tuple[str, str]] = []
    blocks = []
    for slot in range(leaves):
        if slot in owners:
            left, right = owners[slot]
            if slot in wide:
                for other in visible:
                    pairs.extend(((left, other), (other, left)))
                pairs.append((left, left))
                visible.append(left)
        else:
            left, right = pairs.pop()
        blocks.append(left + right)
    return "".join(blocks)


def larger_size_witness(n: int) -> str:
    """Attain the widest surviving addresses with the minimum elisions."""
    if n == 5:
        symbols = ("01", "11", "10", "00")
        return "".join(symbols[int(symbol)] for symbol in "0100231310111221")

    if n == 10:
        return _four_digit_tail_size()
    if n == 11:
        return _complete_eight_row_pairs()
    if 23 <= n <= 25:
        return _wide_pair_size(n)
    if n == 22:
        return _seven_digit_size()
    if n == 21:
        return _all_sixteen_row_children()
    if n == 20:
        return _all_sixteen_row_blocks()
    if n in (18, 19):
        return _six_digit_size(n)
    if n >= 12:
        return _saturated_tail_size(n)
    return _six_input_size() if n == 6 else _visible_eight_row_pairs(n)


def _six_input_size() -> str:
    """Use every four-row pattern with late greedy attachments."""
    symbols = ("01", "00", "10", "11")
    pairs: list[tuple[int, int]] = []
    for left in range(3):
        pairs.append((left, 3))
        pairs.extend(
            pair for pair in product(range(left + 1), repeat=2) if max(pair) == left
        )
    pairs.extend((3, right) for right in range(4))
    return "".join(symbols[a] + symbols[b] for a, b in pairs)


def size_witness(n: int) -> str:
    """Attain the public size maximum; the bank also prints zero on all ones."""
    if n < 8:
        return larger_size_witness(n)
    table = uniform_word_cycle(n)
    return table.translate(str.maketrans("01", "10")) if table[-1] == "1" else table


def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    size = ("", "10", "1110", "11100100", "1110010011010101")
    extra = (size[n],) if n <= 4 else ()
    if n >= 5:
        extra = (size_witness(n),)
    return (_brainif_worst(n) if n >= 2 else "11", _longest_path(n), *extra)
