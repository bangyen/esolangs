"""Named witnesses for the generated resource bounds."""

from itertools import product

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


def _twelve_size_witness() -> str:
    early = (4, 1, 3, 5, 7, 12)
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
    )[:56]
    anchor = known[0]
    blocks = [(0, anchor), *((anchor, octet) for octet in known[1:])]
    # Introduce the wide two-row name on a zero edge inside label 8.
    intro = tuple(
        16 * label for label in (8, *range(1, 8), *range(9, 15)) if label not in early
    )
    done = {*known, *intro}
    late = (*intro, *(octet for octet in range(1, 255) if octet not in done))
    wide_anchor = late[0]
    blocks.extend(
        ((anchor, wide_anchor), *((wide_anchor, octet) for octet in late[1:]))
    )
    used = set(blocks)
    blocks.extend(pair for pair in product(late[:30], repeat=2) if pair not in used)
    return "".join(
        f"{octet:08b}" for pair in reversed(blocks[:256]) for octet in reversed(pair)
    )


def _size_witness(n: int) -> str:
    if n == 12:
        return _twelve_size_witness()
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
    return (jumps, _size_witness(n)) if n <= 12 else (jumps,)
