"""Named witnesses for Monotonic Boolfuck resources."""

from esolangs.languages.monotonic_boolfuck.proof_formulas import min_flat_zeros
from tests.support.witness_tables import mod3_narrow, parity

# n=11: the argmax of the node-type DP (notes/mbf/dbuild2.py), built with
# distinct pairs; it ships 50102, the ceiling of its defect class.
_N11_HEX = (
    "e9699669699696699669699669969669b6966996966969969669699669969669"
    "8696699696696996966969966996966926966996966969969669699669969669"
    "6296699696696996966969966996966929966996966969969669699669969669"
    "6896699696696996699696699669699692966996966969966996966996696996"
    "899669969669699669969669966969966b966996966969966996966996696996"
    "9896699696696996699696699669699669969669966969969669699669969669"
    "9669699669969669699696699669699669969669966969969669699669969669"
    "6996966996696996966969966996966996696996699696696996966996696996"
)


def resource_tables(n: int) -> tuple[str, ...]:
    """Provide the inverted final pair on the root-zero witness row.

    Inverted parity is symmetric, so from n=3 it may count; the copy with
    row 1 flipped keeps the root-zero row on a tree.
    """
    inverted = parity(n).translate(str.maketrans("01", "10"))
    flipped = inverted[0] + ("1" if inverted[1] == "0" else "0") + inverted[2:]
    # The size witness: parity one row off in a 01 pair, never symmetric.
    plain = parity(n)
    row = (1 << n) - (2 if n % 2 else 3)
    worst = plain[:row] + ("1" if plain[row] == "0" else "0") + plain[row + 1 :]
    counted = "".join("0" if row.bit_count() == n - 1 else "1" for row in range(1 << n))
    witnesses = (inverted, flipped, worst, counted, mod3_narrow(n))
    if n <= 4:
        # Exhaustive step and workspace argmaxes of the flat tape.
        argmax = ("10", "0111", "01111111", "0111111111111111")[n - 1]
        wide = ("10", "1001", "10011111", "1110100111111111")[n - 1]
        witnesses = (*witnesses, argmax, wide)
    if n == 5:
        # The flat tape's longest run: 234 chars plus five loop retests; its
        # widest: the read path 01111 restores row 13's odd cell.
        witnesses = (*witnesses, "1" * 29 + "011", "1" * 13 + "0" + "1" * 18)
    if n == 6:
        patches = ((0, "0010"), (len(plain) // 2, "1011"))
    elif n == 7:
        # Cluster two defects early to put the shared indices at higher cost.
        patches = ((0, "0010"), (len(plain) // 8, "1110"), (len(plain) // 4, "1011"))
    elif n == 8:
        quarter = len(plain) // 4
        patches = (
            (0, "0010"),
            (quarter, "1110"),
            (2 * quarter, "1011"),
            (3 * quarter, "1000"),
            (quarter // 2, "0010"),
        )
    elif n == 11:
        return (*witnesses, f"{int(_N11_HEX, 16):0{1 << n}b}", _flat_size_witness(n))
    elif 9 <= n <= 12:
        return (*witnesses, _distinct_defects(plain, n), _flat_size_witness(n))
    else:
        return (*witnesses, _flat_size_witness(n))
    table = list(plain)
    for offset, tile in patches:
        table[offset : offset + len(tile)] = tile
    return (*witnesses, "".join(table), _flat_size_witness(n))


def _flat_size_witness(n: int) -> str:
    """Place Z*(n) zeros at distinct odd offsets to attain 5T + 13n + 10 - Z."""
    total = 1 << n
    bits = ["1"] * total
    counter = 0

    def place(start: int, size: int, zeros: int) -> None:
        nonlocal counter
        if zeros == 0:
            return
        if zeros == 1:
            usable = max(1, size // 2 - 1)
            bits[start + 2 * (counter % usable) + 1] = "0"
            counter += 1
            return
        left = zeros // 2
        place(start, size // 2, left)
        place(start + size // 2, size // 2, zeros - left)

    place(0, total, min_flat_zeros(n))
    return "".join(bits)


def _distinct_defects(table: str, n: int) -> str:
    """Spread distinct one-defect subtrees across bit-reversed groups."""
    motifs = ("0010", "1011", "1110", "1000")
    flip = str.maketrans("01", "10")
    output = list(table)
    height = 6 if n <= 10 else 7
    depth = n - height
    group_size = 1 << height
    defects = 2 * depth + 1 if n <= 10 else 3 * depth
    for index in range(defects):
        group = int(f"{index:0{depth}b}"[::-1], 2)
        subtree = motifs[index & 3]
        for height in range(2, group_size.bit_length() - 1):
            clean = parity(height)
            if n == 9:
                inverted = bool(index >> 2) ^ (height == 3)
                right = (index >> (height - 2)) & 1
            else:
                inverted = bool((index >> 3) & 1) if height == 2 else index != 0
                right = (index >> height) & 1
            if inverted:
                clean = clean.translate(flip)
            if right:
                subtree = clean + subtree
            else:
                subtree += clean
        start = group * group_size
        output[start : start + group_size] = subtree
    return "".join(output)
