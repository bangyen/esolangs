"""Named witnesses for the generated resource bounds."""

from itertools import islice, product

# Four-row blocks of the attaining unfolded layouts.
_SIZE_BLOCKS = (
    "628a9157",
    "b9ed61a7245483c3",
    "e4d46494c424a4b44184547444144330",
    "99498954b464a4c434d4e42414749444848858b868a8c838d8e8281878984880",
    "7e3eee5e2e8e4e65b5d5a5c515957535e55525854562b2d2a2c212927232e252"
    "22824268b8d8a8c818987838e8582888484464b4d4a4c414947434e454248440",
    "c5b5a595c4b4a494c3b3a393c2b2a292b1a191ccac9ccbbb9bcabaaac9b9a999"
    "9aabbcc11eeddd8d7d6d5d4d3d2d1de8d888785848382818e7d7877767574737"
    "2717e6d686766656463616e5d58575655545352515e4d48474645444342414e3"
    "d38373635343332313e2d282726252423222816121117131d14151e112266880",
)


def _eleven_size_witness() -> str:
    # Introduce each name on a zero edge. The first two names also
    # introduce both nonconstant two-row names without a fall-through.
    early = (4, 8, 1, 2, 3, 5, 6, 7)
    alphabet = (0, 15, *early)
    intro = tuple(16 * label for label in early)
    ordered = [
        *intro,
        *(
            octet
            for hi, lo in product(alphabet, repeat=2)
            if (octet := 16 * hi + lo) not in (0, 255, *intro)
        ),
        *(16 * label for label in range(1, 15) if label not in early),
    ]
    present = set(ordered)
    ordered.extend(octet for octet in range(1, 255) if octet not in present)
    # The two right-edge copy jumps both reference four-digit addresses.
    ordered.insert(250, ordered[200])
    ordered.insert(252, ordered[201])
    return "".join(f"{octet:08b}" for octet in reversed(ordered))


def _eighteen_blocks(
    blocks: list[tuple[int, int]], known: tuple[int, ...]
) -> list[tuple[int, int]]:
    """Introduce octets at the four-, five- and six-digit address thresholds."""

    def octets(labels: tuple[int, ...], previous: set[int]) -> tuple[int, ...]:
        opening = tuple(16 * label + 3 for label in labels)
        return (
            *opening,
            *(
                q
                for q in range(1, 255)
                if q not in previous
                and q not in opening
                and (q // 16 in labels or q % 16 in labels)
            ),
        )

    last = octets((1, 5), set())
    middle = octets((4, 6, 7, 9, 13), set(last))
    last, middle = (*last, *middle[-14:]), middle[:-14]
    initial = (128, 32, 160, 176, 224)
    used = {*known, *initial, *last, *middle}
    first = (*initial, *(q for q in range(1, 255) if q not in used))
    previous = known[0]
    for end, pool, fillers in (
        (1032, first, first[1:49]),
        (10963, middle, middle),
        (16384, last, last),
    ):
        blocks.append((previous, pool[0]))
        blocks.extend((pool[0], q) for q in pool[1:])
        present = set(blocks)
        blocks.extend(
            islice(
                (pair for pair in product(fillers, repeat=2) if pair not in present),
                end - len(blocks),
            )
        )
        previous = pool[0]
    return blocks


def _large_size_witness(n: int) -> str:
    early, prefix_size, anchor_index = (
        ((4, 1, 3, 5, 7, 12), 56, 0)
        if n == 12
        else ((3, 12), (85, 84, 83, 81, 80, 80)[n - 13], int(n != 14))
    )
    alphabet = (0, 15, *early)
    known = tuple(
        dict.fromkeys(
            (
                *(16 * label for label in early),
                *(
                    octet
                    for hi, lo in product(alphabet, repeat=2)
                    if (octet := 16 * hi + lo) not in (0, 255)
                ),
            )
        )
    )[:prefix_size]
    anchor = known[0]
    blocks = [(0, anchor), *((anchor, octet) for octet in known[1:])]
    used = set(blocks)
    blocks.extend(
        islice(
            (pair for pair in product(known, repeat=2) if pair not in used),
            prefix_size - len(blocks),
        )
    )
    if n == 18:
        return "".join(
            f"{q:08b}"
            for pair in reversed(_eighteen_blocks(blocks, known))
            for q in reversed(pair)
        )
    # Labels 4 and 8 introduce wide two-row names on zero edges.
    intro_order = (4, 8, *(label for label in range(1, 15) if label not in (4, 8)))
    reserved_labels = (1, 2, 5)[: max(0, n - 14)]
    intro = tuple(
        16 * label
        for label in intro_order
        if label not in early and label not in reserved_labels
    )
    done = {*known, *intro}
    remaining = tuple(octet for octet in range(1, 255) if octet not in done)
    if n == 14:
        # Put ten octets past 10,000, then reuse them on both edges.
        five_digit_anchor = 173
        remaining = tuple(octet for octet in remaining if octet != five_digit_anchor)
        held = remaining[-9:]
        remaining = remaining[:-9]
    if n >= 15:
        # Delay every octet that uses a reserved four-row label.
        five_digit_anchor = 19
        held = tuple(
            octet
            for octet in remaining
            if octet != five_digit_anchor
            and (octet >> 4 in reserved_labels or octet % 16 in reserved_labels)
        )
        opening = tuple(16 * label + 3 for label in reserved_labels[1:])
        held = (*opening, *(octet for octet in held if octet not in opening))
        reserved = {*held, five_digit_anchor}
        extra = tuple(octet for octet in reversed(remaining) if octet not in reserved)
        held += extra[: (33, 59, 86)[n - 15] - len(held)]
        reserved.update(held)
        remaining = tuple(octet for octet in remaining if octet not in reserved)
    late = (*intro, *remaining)
    wide_anchor = late[anchor_index]
    blocks.extend((anchor, octet) for octet in late[: anchor_index + 1])
    blocks.extend((wide_anchor, octet) for octet in late[anchor_index + 1 :])
    used = set(blocks)
    pool = late[1:49] if n >= 14 else late[anchor_index : anchor_index + 30]
    blocks.extend(pair for pair in product(pool, repeat=2) if pair not in used)
    if n >= 14:
        blocks = blocks[: (923, 938, 955, 972)[n - 14]]
        blocks.append((wide_anchor, five_digit_anchor))
        if n >= 16:
            # The first octet straddles 10,000. Only the second can anchor copies.
            five_digit_anchor = held[0]
            blocks.append((wide_anchor, five_digit_anchor))
            held = held[1:]
        introductions = {(five_digit_anchor, octet) for octet in held}
        blocks.extend((five_digit_anchor, octet) for octet in held)
        blocks.extend(
            pair
            for pair in product((five_digit_anchor, *held), repeat=2)
            if pair not in introductions
        )
    return "".join(
        f"{octet:08b}"
        for pair in reversed(blocks[: 1 << (n - 4)])
        for octet in reversed(pair)
    )


def _size_witness(n: int) -> str:
    if n in (12, 13, 14, 15, 16, 17, 18):
        return _large_size_witness(n)
    if n == 11:
        return _eleven_size_witness()
    if n >= 5:
        return "".join(f"{int(block, 16):04b}" for block in _SIZE_BLOCKS[n - 5])
    if n <= 2:
        return "".join(str(row.bit_count() % 2) for row in range(1 << n))
    if n == 3:
        return "".join(str(int(row.bit_count() == 1)) for row in range(1 << n))
    return "".join(
        str(int((not c and d if b else c == d) if a else (c ^ d if b else d)))
        for a, b, c, d in product((False, True), repeat=4)
    )


def resource_tables(n: int) -> tuple[str, ...]:
    """Return the copy-jump and finite size witnesses."""
    # A one closing each block of 2^k gives n - 2 successive copy jumps.
    jumps = "".join("0" * (2**k - 1) + "1" for k in range(n - 1, 0, -1)) + "00"
    return (jumps, _size_witness(n)) if n <= 18 else (jumps,)
