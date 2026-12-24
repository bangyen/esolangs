"""Tests for the Caballo Boolean generator."""

from collections import Counter
from functools import cache
from itertools import combinations, pairwise, permutations, product
from unittest.mock import patch

import pytest

import esolangs
from esolangs.languages.caballo import generator as boolean
from esolangs.languages.caballo.walk import stepped, walked
from tests.support.analysis_support import assert_analysis_complement
from tests.support.event_io import ReadFirstIO
from tests.support.generator_support import (
    assert_every_row,
    assert_three_parts,
    assert_two_halves,
    constant_programs,
)
from tests.support.held_walks import check_walks
from tests.support.witness_tables import SMALL_TABLES as TABLES
from tests.support.witness_tables import row_bits


@pytest.mark.medium
def test_every_row_prints_its_answer() -> None:
    """Each row's stdin is what the registry's BooleanContract encodes."""
    _check_seven_input_size_ceiling()
    _check_eight_input_size_ceiling()
    for table in (*TABLES, "00010111", "01101001", "11101000"):
        if table == "00":
            _check_constants()
            _check_shared_route()
        assert_every_row("Caballo", table)


def _check_constants() -> None:
    # This one stays a tree even when corrupted; the random table is a lookup.
    assert_analysis_complement("Caballo", "subtree_ids", "00000110")
    lookup = "0100000101100100110110000011100110011111011101100111110001000101"
    assert_analysis_complement("Caballo", "read_at", lookup, rows=(0, 5, 17, 40))
    from esolangs.languages.caballo.interpreter import run

    for n, bit, _options, program in constant_programs("Caballo", range(1, 13)):
        assert program.replace("\n", "") == "p" * n + ("i" if bit == "1" else "")
        for bits in ([0] * n, [1] * n):
            stdin = esolangs.encode_inputs("Caballo", bits)
            io = ReadFirstIO(stdin, expected=1)
            run(program, io)
            assert esolangs.read_answer("Caballo", io.getvalue()) == bit
            assert io.reads == 1
            assert io.position() == len(stdin)
            assert io.past_end == 0

    assert (
        sum(len(esolangs.generate("Caballo", f"{v:08b}").source) for v in range(256))
        == 9780  # 9,798 before two lookups in turn
    )


@pytest.mark.medium
def test_the_paired_lookup_answers_with_inputs_ignored_anywhere() -> None:
    """Every change of a pair, with pops before, among and after the reads."""
    from esolangs.languages.caballo.generator import paired_lookup

    # 00 10 01 00 11 01 10 00, then 01 11 10 11 00 01 01 00: all eight changes.
    small = "00100100110110000111101100010100"
    pairs = [small[i : i + 2] for i in range(0, 32, 2)]
    changes = {
        (int(b[0]) - int(a[0]), int(b[1]) - int(a[1])) for a, b in pairwise(pairs)
    }
    assert len(changes - {(0, 0)}) == 8
    for used, n in (((0, 1, 2, 3, 4), 5), ((1, 2, 4, 5, 7), 9)):
        table = "".join(
            small[int("".join(f"{row:0{n}b}"[i] for i in used), 2)]
            for row in range(1 << n)
        )
        program = paired_lookup(table)
        for row in range(0, 1 << n, 1 if n == 5 else 5):
            stdin = esolangs.encode_inputs("Caballo", [int(c) for c in f"{row:0{n}b}"])
            output = esolangs.run("Caballo", program, stdin=stdin).unwrap().output
            assert esolangs.read_answer("Caballo", output) == table[row], (n, row)


def _check_shared_route() -> None:
    """The shared route answers, its bounds are exact, and each filter counts."""
    from esolangs.languages.caballo.shared import shared_bounds, shared_caballo
    from tests.proofs.measurement import measure
    from tests.support.witness_tables import mod3_narrow, narrow_automaton, parity

    # Parity and mod3_narrow ship the signed sum: this table is no short one.
    table = narrow_automaton(8, 4, 1)
    assert esolangs.generate("Caballo", table).source == shared_caballo(table)
    assert_every_row("Caballo", table)
    program = shared_caballo(table)
    assert program is not None
    assert shared_bounds(program, 8) == measure("Caballo", table, written=True)
    program = shared_caballo(parity(6))
    assert program is not None
    assert len(esolangs.generate("Caballo", mod3_narrow(16)).source) == 107
    # Positive control: the last level's index-1 filter tests index 0 instead.
    at = program.rindex("d(1+di-)")
    cut = program[:at] + program[at + 1 :]
    outputs = ""
    for row in range(64):
        bits = [row >> (5 - k) & 1 for k in range(6)]
        stdin = esolangs.encode_inputs("Caballo", bits)
        outputs += esolangs.run("Caballo", cut, stdin=stdin).unwrap().output + ","
    assert outputs != "".join(("[]", "[1]")[int(b)] + "," for b in parity(6))


def _check_seven_input_size_ceiling() -> None:
    """Certify the local loss and label budgets used by the seven-input proof."""
    from esolangs.languages.caballo.generator import _tree

    tiles = [f"{value:04b}" for value in range(16)]
    loss_profiles = {
        tile: (21 - (len(_tree(tile, 2)) if "1" in tile else 0), tile.count("1") - 2)
        for tile in tiles
    }
    clean = tuple(tile for tile in tiles if loss_profiles[tile][0] == 0)
    assert clean == ("0110", "1001")
    budgets = {(0, 0, 0, 0, 0)}
    for cost, balance in loss_profiles.values():
        if cost == 0:
            continue
        budgets = {
            (
                loss + count * cost,
                ones + count * balance,
                defects + count,
                kinds + (count > 0),
                costly + count * (cost not in (1, 7)),
            )
            for loss, ones, defects, kinds, costly in budgets
            for count in range(1 + (35 - loss) // cost)
        }
    for loss, balance, defects, kinds, costly in budgets:
        if balance > 0 or (balance == 0 and loss > 33):
            continue
        assert defects <= 8
        assert kinds <= 5
        assert kinds < 5 or defects <= 5
        assert kinds < 4 or defects <= 6
        if defects >= 7:
            assert costly == 0
        if defects == 8:
            assert balance == 0

    sparse = [(2, c) for c in range(2)] + [(c, 2) for c in range(2)]
    dense = [(d, c) for d in (3, 4) for c in range(2)]
    dense += [(c, d) for d in (3, 4) for c in range(2)]
    motifs = (*clean, "1000", "1011", "1110")
    ceiling = 0
    for dense_pairs in combinations(dense, 4):
        if len({d for pair in dense_pairs for d in pair if d >= 3}) < 2:
            continue
        pairs = [(0, 1), (1, 0), *sparse, *dense_pairs]
        counts = Counter(child for pair in pairs for child in pair)
        for order in permutations(range(5)):
            indices = {child: index for index, child in enumerate(order)}
            if not _can_introduce_in_order(pairs, indices):
                continue
            first_sum = sum(indices[child] * count for child, count in counts.items())
            targets = [part for i in order for part in (motifs[i][:2], motifs[i][2:])]
            ranks = {part: i for i, part in enumerate(dict.fromkeys(targets))}
            ceiling = max(ceiling, first_sum + sum(ranks[part] for part in targets))
    assert ceiling == 60


def _can_introduce_in_order(
    pairs: list[tuple[int, int]], indices: dict[int, int]
) -> bool:
    """Ignore visits that introduce no index and retain the possible prefixes."""
    ranked_pairs = [(indices[left], indices[right]) for left, right in pairs]
    prefixes = {0}
    for prefix in range(len(indices)):
        if prefix not in prefixes:
            continue
        for pair in ranked_pairs:
            new = tuple(dict.fromkeys(index for index in pair if index >= prefix))
            if new == tuple(range(prefix, prefix + len(new))):
                prefixes.add(prefix + len(new))
    return len(indices) in prefixes


@cache
def _caballo_stage(width: int, targets: int) -> int:
    return max(
        15 + 15 * m + m * m + u * (u - 1) // 2 + (2 * m - u) * (u - 1)
        for m in range(1, width + 1)
        for u in range(1, min(2 * m, targets) + 1)
    )


@cache
def _caballo_ranked_stage(
    width: int, targets: int, defects: int, *, saturated: bool = False
) -> int:
    return max(
        _caballo_pair_cost(m, u, defects, saturated=saturated)
        for m in range(1, width + 1)
        for u in range(1, min(2 * m, targets) + 1)
    )


@cache
def _caballo_pair_cost(m: int, u: int, defects: int, *, saturated: bool) -> int:
    fixed = 15 + 15 * m + m * m
    if saturated and (m, u) == (14, 5):
        # Four sparse and eight dense singletons attain width fourteen.
        # Each defective tile is used four times and each clean tile eight.
        return fixed + 68
    best = 0
    for clean in range(min(2, u) + 1):
        dirty = u - clean
        for pure in range(3 if clean == 2 else 1):
            affected = m - pure
            if affected < 0:
                continue
            for refs in range(max(dirty, affected), min(defects, 2 * affected) + 1):
                clean_refs = 2 * m - refs
                if clean_refs < clean:
                    continue
                doubles = refs - affected
                firsts = u * (u - 1) // 2
                duplicates = (refs - dirty) * (u - 1)
                repeats = clean_refs - clean
                if clean == 0 and repeats == 0:
                    best = max(best, firsts + duplicates)
                elif clean == 1:
                    best = max(
                        best,
                        firsts + duplicates + repeats * min(u - 1, 2 * doubles + 1),
                    )
                elif clean == 2:
                    for b in range(1, u):
                        low = max(0, max(0, b - 2 - 2 * doubles) + pure - 1)
                        if low <= repeats:
                            a = min(b - 1, 2 * doubles + 1)
                            best = max(
                                best,
                                firsts + duplicates + low * a + (repeats - low) * b,
                            )
    return fixed + min(best, u * (u - 1) // 2 + (2 * m - u) * (u - 1))


def _check_eight_input_size_ceiling() -> None:
    """Price profiles within reach of the 2,050 ceiling, including shortcuts."""
    from esolangs.languages.caballo.generator import _tree

    clean = {"0110", "1001"}
    cuts = set()
    for value in range(256):
        table = f"{value:08b}"
        left, right = table[:4], table[4:]
        if left == right or "0000" in (left, right):
            cost = len(_tree(table, 3)) if value else 0
            cuts.add((54 - cost, table.count("1") - 4, len({left, right} - clean)))
    assert min(loss for loss, _, _ in cuts) == 26
    # One h4 shortcut leaves at most eight loss outside its descendants.
    # Eight defects fit only if all are cheap dense tiles (two types).
    for defects in range(9):
        kinds = 2 if defects == 8 else defects
        widths = (1, 2, 4, 8, 3 + defects, 4 + defects, 6 + kinds, 4)
        assert 100 + sum(_caballo_stage(a, b) for a, b in pairwise(widths)) <= 2050
    profiles = {(0, 0, 0, 0, 0, 0, True)}
    for value in range(16):
        tile = f"{value:04b}"
        if tile in clean:
            continue
        price = 21 - (len(_tree(tile, 2)) if value else 0)
        change = value.bit_count() - 2
        profiles = {
            (
                loss + count * price,
                balance + count * change,
                defects + count,
                types + bool(count),
                singles + min(count, 4),
                max(dominant, count - 4),
                cheap and (not count or price in (1, 7)),
            )
            for loss, balance, defects, types, singles, dominant, cheap in profiles
            for count in range(1 + (67 - loss) // price)
        }
    for cut_count in range(3):
        for chosen in product(cuts, repeat=cut_count):
            omitted, change, added = map(sum, zip((0, 0, 0), *chosen, strict=True))
            if omitted > 67:
                continue
            for loss, balance, defects, types, singles, dominant, cheap in profiles:
                net = balance + change
                if net > 0 or loss + omitted > (65 if net == 0 else 67):
                    continue
                h3 = 2 + singles + (defects - singles) // 2 + cut_count
                h3 = min(h3, 2 + defects - dominant + cut_count)
                if cheap:
                    sparse = (defects - balance) // 2
                    dense = (defects + balance) // 2
                    h3 = min(h3, 2 + min(4, sparse) + dense + cut_count)
                h4 = min(16, 2 + defects + cut_count)
                h2 = min(16, 2 + types + added)
                widths = (1, 2, 4, 8, h4, h3, h2, 4)
                coarse = 100 + sum(_caballo_stage(a, b) for a, b in pairwise(widths))
                if coarse <= 2050:
                    continue
                saturated = cut_count == 0 and defects == 16 and cheap
                ceiling = 100 + sum(
                    _caballo_ranked_stage(
                        width,
                        targets,
                        defects,
                        saturated=saturated and depth == 5,
                    )
                    if not cut_count and depth in (3, 4, 5)
                    else _caballo_stage(width, targets)
                    for depth, (width, targets) in enumerate(pairwise(widths))
                )
                assert ceiling <= 2050, (loss, net, defects, widths, chosen)


@pytest.mark.parametrize(
    ("name", "chars"),
    # Weights of both signs; before two ignored inputs; residues; one weight.
    [("less", 104), ("trailing", 60), ("fifth", 106), ("majority", 62)],
)
def test_inputs_fold_into_a_signed_sum(name: str, chars: int) -> None:
    answer = {
        "less": lambda row: row >> 3 < row & 7,
        "trailing": lambda row: (row >> 4).bit_count() > (row >> 2 & 3).bit_count(),
        "fifth": lambda row: row % 5 == 0,
        "majority": lambda row: row.bit_count() > 3,
    }[name]
    table = "".join(str(int(answer(row))) for row in range(64))
    artifact = esolangs.generate("Caballo", table)
    assert len(artifact.source) == chars
    for row, bit in enumerate(table):
        bits = [row >> (5 - j) & 1 for j in range(6)]
        assert artifact.evaluate(bits).answer == bit


def test_a_fold_multiplies_a_large_unit() -> None:
    """``a < b`` on six bits each: twos beat 32 ``i`` an input."""
    table = "".join(str(int(r >> 6 < (r & 63))) for r in range(1 << 12))
    assert len(esolangs.generate("Caballo", table).source) == 114
    with patch.object(boolean, "stepped", return_value=None):  # the walk is shorter
        artifact = esolangs.generate("Caballo", table)
    assert "q2[d2" in artifact.source
    assert len(artifact.source) == 332
    for row in (0, 1, 63, 64, 65, 2015, 2016, 4032, 4095):
        bits = [row >> (11 - j) & 1 for j in range(12)]
        assert artifact.evaluate(bits).answer == table[row]


def test_parts_are_looked_up_one_after_the_other() -> None:
    """One table of six inputs xor another: 2,531 chars as one lookup."""
    assert_two_halves("Caballo", 675)
    # Three tables of four inputs xored: 558 chars as two lookups.
    assert_three_parts("Caballo", 303)
    _check_walks()
    check_walks("Caballo", lambda table, n: [stepped(table, n)], 1)
    assert stepped("0110" * (1 << 11), 13) is None


def _check_walks() -> None:
    """Walks answer every row, ignored inputs among them."""
    for rule, size in (
        (lambda row: row & row >> 1 > 0, 83),
        (lambda row: row & 5 == 5, None),
        (lambda row: (row & 0b110110).bit_count() % 3 == 1, None),
    ):
        table = "".join(str(int(rule(row))) for row in range(1 << 12))
        if size is not None:
            assert len(esolangs.generate("Caballo", table).source) == size
        for n in (1, 3, 6):
            code = walked(table[: 1 << n], n)
            assert code is not None
            for row in range(1 << n):
                stdin = esolangs.encode_inputs("Caballo", row_bits(row, n))
                output = esolangs.run("Caballo", code, stdin=stdin).unwrap().output
                assert esolangs.read_answer("Caballo", output) == table[row], (n, row)
