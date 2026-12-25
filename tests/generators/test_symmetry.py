"""Popcount classification agrees with invariance under input permutations."""

import random
from bisect import bisect_right
from itertools import pairwise, permutations, product

import pytest

from esolangs.generation import helpers
from esolangs.generation.lookup import (
    change_points,
    constant_output,
    packed_cells,
    prefix_counts,
    symmetric_outputs,
)
from esolangs.generation.projection import (
    counted_lookup,
    counted_lookups,
    essential_inputs,
    input_weights,
    signed_lookups,
    signed_sum,
    split_chains,
    split_lookups,
    weighted_sum,
)
from tests.support.symmetry import counted_outputs
from tests.support.witness_tables import parity


def test_counted_profiles_skip_constants_and_cover_the_whole_table():
    assert counted_outputs("0" * 64, 6) is None
    for n in (2, 7, 11):
        table = parity(n)
        assert counted_outputs(table, n) == ("01" * n)[: n + 1]
        flipped = table[:-2] + str(1 - int(table[-2])) + table[-1]
        assert counted_outputs(flipped, n) is None
        assert counted_outputs("1" * ((1 << n) - 1) + "0", n) == "1" * n + "0"


def test_symmetry_is_invariant_under_every_input_permutation():
    for n in (1, 2, 3):
        _check_permutations(n)


def test_prefix_counts_accepts_other_characters_and_empty_tables():
    assert prefix_counts("", "0") == [0]
    assert prefix_counts("01x1", "1") == [0, 0, 1, 1, 2]
    assert prefix_counts("0é1", "1") == [0, 0, 0, 1]
    assert prefix_counts("0é1", "é") == [0, 0, 1, 1]


def test_bulk_packing_preserves_complement_offsets_and_short_cells(monkeypatch):
    from esolangs.generation import lookup

    monkeypatch.setattr(lookup, "_PACK_CELLS_PER_BLOCK", 64)
    table = "11001010" * 128 + "1"
    for width, offset, flip in ((3, 0, False), (6, 35, True), (8, 0, True)):
        assert packed_cells(table, width, offset=offset, complement=flip) == "".join(
            chr(
                offset
                + sum(
                    (int(bit) ^ flip) << position
                    for position, bit in enumerate(table[start : start + width])
                )
            )
            for start in range(0, len(table), width)
        )


def test_large_constant_span_counts_cover_the_whole_table():
    half = 1 << 16
    constant = helpers.constant_span_test("0" * half + "1" * half)
    assert constant(0, half)
    assert constant(half, 2 * half)
    assert constant(2 * half, 2 * half)
    assert not constant(half - 1, half + 1)
    assert not constant(0, 2 * half)


def test_symmetric_profiles_cover_every_block():
    for n in (10, 11, 12, 16):
        profile = ("01101" * (n // 5 + 1))[: n + 1]
        table = "".join(profile[row.bit_count()] for row in range(1 << n))
        assert symmetric_outputs(table, n) == profile
        for row in (2, 1024 + 3, len(table) - 2):
            if row >= len(table):
                continue
            flipped = table[:row] + str(1 - int(table[row])) + table[row + 1 :]
            assert symmetric_outputs(flipped, n) is None


def _check_permutations(n):
    rows = list(product((0, 1), repeat=n))
    orders = list(permutations(range(n)))
    for bits in product("01", repeat=1 << n):
        table = "".join(bits)
        for width in (1, 3, 6):
            for complement in (False, True):
                cells = packed_cells(table, width, offset=32, complement=complement)
                decoded = "".join(
                    format(ord(cell) - 32, f"0{min(width, len(table) - start)}b")[::-1]
                    for start, cell in zip(
                        range(0, len(table), width), cells, strict=True
                    )
                )
                assert decoded == (
                    table.translate(str.maketrans("01", "10")) if complement else table
                )
        assert constant_output(table) == (table[0] if len(set(table)) == 1 else None)
        boundaries = change_points(table)
        runs = [0, *boundaries, len(table)]
        assert boundaries == sorted(set(boundaries))
        assert all(len(set(table[lo:hi])) == 1 for lo, hi in pairwise(runs))
        assert all(table[row] != table[row - 1] for row in boundaries)
        constant = helpers.constant_span_test(table)
        for value in "01":
            counts = prefix_counts(table, value)
            assert len(counts) == len(table) + 1
            assert counts[0] == 0
            for lo in range(len(table) + 1):
                for hi in range(lo, len(table) + 1):
                    count = counts[hi] - counts[lo]
                    assert count == table[lo:hi].count(value)
                    assert constant(lo, hi) == (len(set(table[lo:hi])) <= 1)
                    if count == 1:
                        assert bisect_right(counts, counts[lo], lo, hi + 1) - 1 == (
                            table.index(value, lo, hi)
                        )
        invariant = all(
            table[row]
            == table[sum(values[i] << (n - 1 - j) for j, i in enumerate(order))]
            for row, values in enumerate(rows)
            for order in orders
        )
        outputs = symmetric_outputs(table, n)
        assert (outputs is not None) == invariant, table
        if outputs is not None:
            assert len(outputs) == n + 1
            assert all(
                outputs[sum(values)] == table[row] for row, values in enumerate(rows)
            )


def test_weighted_sum_reads_every_input_once_at_its_weight() -> None:
    """Random weights, zeros included, evaluated on a stack of random inputs."""
    rng = random.Random(3)
    for _ in range(400):
        weights = [
            rng.choice((0, 1, 1, 3, 5, 7, 35, 40, -1, -3, -35)[: rng.choice((8, 11))])
            for _ in range(9)
        ]
        if not any(weights):
            continue
        code = weighted_sum(weights, lambda f: f" {f} *", read=" i", skip=" i ~")
        inputs = [rng.randrange(100) for _ in weights]
        stack: list[int] = []
        waiting = iter(inputs)
        for token in code.replace("+", " + ").split():
            if token in "+*":
                b, a = stack.pop(), stack.pop()
                stack.append(a + b if token == "+" else a * b)
            elif token == "~":
                stack.pop()
            else:
                stack.append(next(waiting) if token == "i" else int(token))
        assert next(waiting, None) is None
        assert stack == [sum(w * x for w, x in zip(weights, inputs, strict=True))]


def test_weighted_sum_multiplies_a_run_once() -> None:
    """Two neighbours at 7 share it; the light run after them is only added."""
    code = weighted_sum((7, 7, 1, 1), lambda f: f"{f}*", read="i", skip="i~")
    assert code == "ii+7*i+i+"


def test_signed_sums_answer_every_row_and_find_named_weights():
    """The sum decides the row, and known relations get their least weights."""

    def table(answer, n):
        return "".join(str(int(answer(row))) for row in range(1 << n))

    for n, total in ((2, 10), (3, 218)):
        reading = found = 0
        for encoded in range(1 << (1 << n)):
            rows = f"{encoded:0{1 << n}b}"
            if len(essential_inputs(rows, n)) < n:
                continue
            reading += 1
            if (sums := signed_sum(rows, n)) is None:
                continue
            found += 1
            assert len(sums.outputs) == 1 + sum(map(abs, sums.weights)) < len(rows)
            for row in range(1 << n):
                bits = [row >> (n - 1 - i) & 1 for i in range(n)]
                at = sum(w * bit for w, bit in zip(sums.weights, bits, strict=True))
                assert sums.outputs[at - sums.low] == rows[row]
        assert reading == total
        assert found > total // 2

    less = signed_sum(table(lambda row: row >> 4 < row & 15, 8), 8)
    assert less is not None
    assert [abs(w) for w in less.weights] == [8, 4, 2, 1] * 2
    assert all(a == -b for a, b in pairwise(less.weights[::4]))
    fifth = signed_sum(table(lambda row: row % 5 == 0, 8), 8)
    assert fifth is not None
    assert {abs(w) for w in fifth.weights} == {1, 2}


def test_counted_lookups_add_the_least_positive_weights():
    """Every lookup indexes every row; a carry's inputs weigh their place values."""
    rng = random.Random(29)
    tables = [f"{value:08b}" for value in range(1, 255)]
    tables += ["".join(rng.choice("01") for _ in range(16)) for _ in range(200)]
    for table in tables:
        n = len(table).bit_length() - 1
        projected = input_weights(table, n)
        lookups = counted_lookups(projected)
        classes = counted_lookup(projected)
        assert classes is None or lookups[0] == classes
        assert len(set(lookups)) == len(lookups)
        for weights, answers in lookups:
            assert all(
                (w > 0) == (p > 0)
                for w, p in zip(weights, projected.weights, strict=True)
            )
            assert len(answers) == sum(weights) + 1 or (weights, answers) == classes
            for row in range(1 << n):
                at = sum(w for i, w in enumerate(weights) if row >> (n - 1 - i) & 1)
                assert answers[at] == table[row]
    carry = "".join("01"[(row >> 4) + (row & 15) > 15] for row in range(256))
    classes, sums = counted_lookups(input_weights(carry, 8))
    assert len(classes.table) == 81
    assert sums == ((8, 4, 2, 1) * 2, "0" * 16 + "1" * 15)
    # Symmetric: the two agree, and one is listed.
    assert len(counted_lookups(input_weights("00010111", 3))) == 1


def test_signed_lookups_index_by_a_set_or_a_clear_input() -> None:
    """Both turns answer, and every index is 0 or more before a sum starts."""
    rows = [f"{row:06b}" for row in range(64)]
    # Input 2 is ignored.
    table = "".join(str(int(2 * int(r[0]) + int(r[1]) < int(r[3:], 2))) for r in rows)
    lookups = signed_lookups(input_weights(table, 6))
    assert len(lookups) == 2
    assert lookups[0].weights == tuple(-w for w in lookups[1].weights)
    for weights, outputs in lookups:
        assert weights[2] == 0
        assert min(weights) < 0 < max(weights)
        assert len(outputs) == 1 + sum(map(abs, weights)) < 64
        for row, bit in zip(rows, table, strict=True):
            at = sum(
                abs(w)
                for w, x in zip(weights, row, strict=True)
                if (x == "1") == (w > 0)
            )
            assert outputs[at] == bit
    assert signed_lookups(input_weights("01", 1)) == []


def test_signed_lookups_add_positive_weights_that_take_fewer_sums() -> None:
    """Input 2 is ignored, the others weigh 8 to 1 past half: 37 sums, or 222."""
    used = (0, 1, 3, 4, 5, 6, 7, 8)

    def total(row: int) -> int:
        return sum(8 - at for at, i in enumerate(used) if row >> (8 - i) & 1)

    table = "".join(str(int(2 * total(row) > 36)) for row in range(512))
    signed, _, plain, turned = signed_lookups(input_weights(table, 9))
    assert (len(signed.table), len(plain.table)) == (222, 37)
    assert plain.weights == (8, 7, 0, 6, 5, 4, 3, 2, 1)
    assert turned.weights == tuple(-w for w in plain.weights)
    assert turned.table == plain.table[::-1]
    assert all(plain.table[total(row)] == table[row] for row in range(512))


@pytest.mark.parametrize(
    ("weights", "answer", "sums"),
    [
        ((1, 2, 3, 4, 5, 1, 2, 3, 4, 5, 1, 2), lambda s: s > 16, 34),
        ((5, 2, 7, 1, 3, 6, 2, 4, 1, 5, 3, 2), lambda s: s > 20, 42),
        ((3, 0, -5, 1, 4, 2, -1, 4, 2, 5), lambda s: s > 6, 28),
        ((3, 5, 1, 4, 2, 6, 1, 5, 2, 4), lambda s: 9 < s < 20, 34),
    ],
)
def test_signed_lookups_weigh_the_inputs_by_sway(weights, answer, sums) -> None:
    """Out of order the weights are the table's own, where in order none are near."""
    n = len(weights)
    rows = [f"{row:0{n}b}" for row in range(1 << n)]

    def total(row: str) -> int:
        return sum(w for w, x in zip(weights, row, strict=True) if x == "1")

    table = "".join(str(int(answer(total(row)))) for row in rows)
    lookups = signed_lookups(input_weights(table, n))
    assert len(lookups[-1].table) == sums
    assert len(lookups[-1].table) < min(len(found.table) for found in lookups[:-2])
    for found in lookups:
        low = sum(min(w, 0) for w in found.weights)
        for row, bit in zip(rows, table, strict=True):
            at = sum(w for w, x in zip(found.weights, row, strict=True) if x == "1")
            assert found.table[at - low] == bit


def test_split_lookups_answer_through_a_bit_of_the_leading_inputs() -> None:
    """A split answers whichever sign the bit's own weight has."""
    rows = [f"{row:07b}" for row in range(128)]
    # Input 1 is ignored; inputs 4 to 6 are read by how many are 1.
    leading = {"001", "110", "111"}
    table = "".join(
        str(int((r[4:].count("1") > 1) ^ (r[0] + r[2:4] in leading))) for r in rows
    )

    def total(weights: tuple[int, ...], row: str) -> int:
        pairs = zip(weights, row, strict=True)
        return sum(abs(w) for w, x in pairs if (x == "1") == (w > 0))

    for sign in (1, -1):
        (split,) = split_lookups(
            input_weights(table, 7),
            lambda lookup, sign=sign: -sign * lookup.weights[0],
        )
        assert split.state * sign > 0
        for row, bit in zip(rows, table, strict=True):
            found = int(split.first.table[total(split.first.weights, row)])
            assert split.blocks()[found][total(split.second.weights, row)] == bit
    # Three tables are left after two inputs, and after three.
    assert not list(split_lookups(input_weights("0001011001111011", 4), len))


def test_split_chains_answer_through_a_bit_a_table() -> None:
    """Each table reads the bit before it, then its own inputs."""
    lengths = set()
    for parts in ("0110 0001 1101", "0110 0001 1101 0111", "01101001 01 0111 0001"):
        table = "0"
        for part in parts.split():
            table = "".join(str(int(a) ^ int(b)) for a in table for b in part)
        n = len(table).bit_length() - 1
        for tables in split_chains(table, n):
            lengths.add(len(tables))
            for row, answer in enumerate(table):
                bit, left = "", f"{row:0{n}b}"
                for stage in tables:
                    own = len(stage).bit_length() - 1 - len(bit)
                    bit, left = stage[int(bit + left[:own], 2)], left[own:]
                assert (bit, left) == (answer, "")
    assert lengths == {2, 3, 4}
