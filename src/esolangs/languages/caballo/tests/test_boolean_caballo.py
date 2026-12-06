"""Tests for the Caballo Boolean generator."""

from collections import Counter
from functools import cache
from itertools import combinations, pairwise, permutations, product

import pytest

import esolangs
from tests.support.analysis_support import assert_analysis_complement
from tests.support.event_io import ReadFirstIO
from tests.support.generator_support import (
    assert_every_row,
    assert_saved_rows,
    constant_programs,
)
from tests.support.witness_tables import SMALL_TABLES as TABLES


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


@pytest.mark.slow
def test_nine_input_size_ceiling() -> None:
    from .resource_witnesses import resource_tables
    from .size_certificate import check_nine_input_size_ceiling

    check_nine_input_size_ceiling()
    table = resource_tables(9)[-1]
    language = esolangs.Language("Caballo")
    program = language.generate(table)
    assert len(program.source) == 4113
    assert_saved_rows(language, program, table, range(len(table)))


def _check_constants() -> None:
    assert_analysis_complement("Caballo", "subtree_ids")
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
        == 10072
    )


def _check_shared_route() -> None:
    """The shared route answers, its bounds are exact, and each filter counts."""
    from esolangs.languages.caballo.shared import shared_bounds, shared_caballo
    from tests.proofs.measurement import measure
    from tests.support.witness_tables import mod3_narrow, parity

    for table in (mod3_narrow(7), parity(6)):
        assert esolangs.generate("Caballo", table).source == shared_caballo(table)
        assert_every_row("Caballo", table)
    program = shared_caballo(parity(6))
    assert program is not None
    assert shared_bounds(program, 6) == measure("Caballo", parity(6), written=True)
    assert len(esolangs.generate("Caballo", mod3_narrow(16)).source) == 1131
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


@pytest.mark.slow
def test_ten_input_size_ceiling() -> None:
    from tests.support.generator_support import assert_saved_rows

    from .resource_witnesses import resource_tables
    from .ten_input_certificate import check_ten_input_size_ceiling

    table = resource_tables(10)[-1]
    language = esolangs.Language("Caballo")
    program = language.generate(table)
    assert len(program.source) == 8_284
    assert_saved_rows(language, program, table, range(len(table)))
    check_ten_input_size_ceiling()
