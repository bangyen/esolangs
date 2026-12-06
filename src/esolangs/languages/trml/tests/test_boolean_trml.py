"""Table semantics through the public source-binding path."""

from itertools import product

import pytest

from esolangs import generate, run
from esolangs.operations.instantiation import instantiate


@pytest.mark.medium
def test_folded_and_wrapped_templates() -> None:
    _check_shared_route()
    _check_counter_extrema()
    _check_large_counter_bounds()
    _check_weighted_counter_bounds()
    for table in ("00000000", "00001111", "00010111", "01101001"):
        native = generate("Trml", table)
        wrapped = generate("Trml", table, width=11)
        for ordinal, bits in enumerate(product((0, 1), repeat=3)):
            for template in (native, wrapped):
                program = instantiate("Trml", template, bits)
                result = run("Trml", program, stdin="unused").unwrap()
                assert result.output == table[ordinal]
                assert result.input_reads == 0


def _check_shared_route() -> None:
    """The shared route answers, wins narrow tables and its steps reach n + 2."""
    from esolangs.languages.trml.shared import shared_trml
    from tests.proofs.measurement import measure
    from tests.support.witness_tables import mod3_narrow

    table = mod3_narrow(8)
    native = generate("Trml", table)
    layout = shared_trml(table)
    assert layout is not None
    assert native.source == layout.source
    for ordinal, bits in enumerate(product((0, 1), repeat=8)):
        program = instantiate("Trml", native, bits)
        assert run("Trml", program).unwrap().output == table[ordinal]
    assert measure("Trml", table)[0] == 10  # n + 2 via a constant state
    assert len(generate("Trml", mod3_narrow(16)).source) == 1280
    # Positive control: swap the last level's answers, every row flips.
    broken = native.source.replace("N:0;", "N:#;").replace("N:1;", "N:0;")
    broken = broken.replace("N:#;", "N:1;")
    for ordinal, bits in enumerate(product("01", repeat=8)):
        source = broken
        for bit in bits:
            source = source.replace("@", bit, 1)
        assert run("Trml", source).unwrap().output != table[ordinal]


def _counter_shared_price(n: int) -> int:
    """Price the split-pair counter without building it."""
    from esolangs.languages.trml.tests.resource_witnesses import counter_height

    height = counter_height(n)
    states = []
    for level in range(2, n + 1):
        digits = 1 << (level - 1)
        if level > height:
            distinct = 1 << (n - level)
            equal = 0
        else:
            bits = min(n - height, digits)
            distinct = 1 << bits
            equal = 1 << max(0, bits - digits // 2)
        states.append((distinct, equal))
    names = 2 + sum(distinct for distinct, _ in states)
    width = 1
    while 26**width < names:
        width += 1
    rules = 4 * (width + 6)
    rules += sum(
        (distinct - equal) * (4 * width + 20) + equal * (2 * width + 12)
        for distinct, equal in states
    )
    return 16 + 2 * n + width + rules


def _check_counter_extrema() -> None:
    """Certify the finite counter range and measure the restored workspace witness."""
    from esolangs.languages.trml.shared import shared_trml
    from esolangs.languages.trml.tests.resource_witnesses import resource_tables
    from esolangs.runtime._vm_adapter import _capture_workspace
    from esolangs.vm import complete_vm, make_vm
    from scripts.benchmark import WrittenState
    from tests.proofs.deep.execution import run_to_answer

    for n in range(6, 22):
        assert _counter_shared_price(n) >= 146 + 2 * (1 << n) + 2 * n

    n = 10
    (table,) = resource_tables(n)
    shared = shared_trml(table)
    assert shared is not None
    assert len(shared.source) == _counter_shared_price(n)
    artifact = generate("Trml", table)
    assert len(artifact.source) == 146 + 2 * len(table) + 2 * n
    source = instantiate("Trml", artifact, [1] * n)
    machine = make_vm("Trml", source, stdin="")
    written = WrittenState(_capture_workspace(machine))
    run_to_answer(machine, sample=written.sample)
    if machine.dumps_on_the_post_halt_step:
        complete_vm(machine, max_steps=0)
        written.sample(_capture_workspace(machine))
    assert written.bits == 16 * len(table) + 16 * n + 9
    assert run("Trml", source).unwrap().output == table[-1]


def _check_large_counter_bounds() -> None:
    """Charge expensive height-three states to their height-four parents."""
    from esolangs.languages.trml.tests.resource_witnesses import resource_tables

    cases = (
        (22, 32_268, 8_324_262, 8_324_292, 66_592_937, 4),
        (23, 126_816, 16_523_776, 18_273_945, 132_189_049, 5),
        (24, 234_942, 33_084_742, 33_084_747, 264_676_777, 5),
    )
    for n, loss, source, shared, workspace, names in cases:
        assert _tree_price(n, loss) == source
        _check_large_upper(n, loss - 1, source)
        (table,) = resource_tables(n)
        _check_large_witness(table, n, loss, shared, names)
        assert 8 * (source - 145) + 1 == workspace

    n = 25
    loss = 534_535
    source = 66_039_989
    _check_large_upper(n, loss, source)
    # Up through this loss a full-support tree is larger than the shared
    # ceiling. Above it a tree fits the next lower even source size.
    assert _tree_price(n, loss) == source + 1
    assert _tree_price(n, loss + 1) == source - 1
    source_table, workspace_table = resource_tables(n)
    _check_large_witness(source_table, n, loss, source, 5)
    _check_large_witness(workspace_table, n, loss + 1, source + 40, 5)
    assert 8 * (source - 1 - 145) + 1 == 528_318_745


def _tree_price(n: int, loss: int) -> int:
    return 146 + 2 * (1 << n) + 2 * n - 2 * loss


def _check_large_upper(n: int, loss: int, source: int) -> None:
    # Each dirty h4 occurrence of cost e pays one dirty h5 reference,
    # one dirty h4 label if e >= 2, and at most e - 2 expensive h3
    # labels. At e = 1 there are only 8*2**8 possible h4 labels.
    high = sum(1 << (n - height) for height in range(6, n + 1))
    clean4 = 1 << 8
    clean5 = 1 << 16
    cheap3 = 16 + 64 + 80  # 96 two-defect states minus 16 with a constant h2.
    regular = high + clean4 + clean5 + cheap3 + 14
    extras = loss + 8 * clean4
    width = 4 if n <= 23 else 5
    assert regular + extras + 4 <= 26**width
    # Price every clean h4/h5, light h3 and h2 label at its actual rule cost.
    equal = 16 + 256 + 12 + 2
    assert _shared_price(n, regular + extras, equal, width) <= source

    if n == 23:
        # The budget stops exactly before the first five-character name.
        assert regular + extras + 4 == 26**4


def _check_large_witness(
    table: str, n: int, loss: int, shared: int, name_length: int
) -> None:
    assert len(table) == 1 << n
    # Count aligned unsplit pairs and rule out compressed height-two blocks.
    # Compare the two bits in each pair at its low bit position.
    packed = int(table, 2)
    low_bits = ((1 << len(table)) - 1) // 3
    splits = ((packed ^ (packed >> 1)) & low_bits).bit_count()
    assert len(table) // 2 - splits == loss
    height_six = 1 << (n - 6)
    blocks = {table[i : i + 64] for i in range(0, len(table), 64)}
    widths = (height_six, 65_536 + loss - 80, 2384, 160, 14)
    regular = height_six - 1
    equal = 0
    for height, expected in zip(range(6, 1, -1), widths, strict=True):
        half = 1 << (height - 1)
        assert "0" * (2 * half) not in blocks
        assert "1" * (2 * half) not in blocks
        assert len(blocks) == expected
        regular += len(blocks)
        equal += sum(block[:half] == block[half:] for block in blocks)
        blocks = {block[i : i + half] for block in blocks for i in (0, half)}
    assert blocks == {"00", "01", "10", "11"}
    assert 26 ** (name_length - 1) < regular + 4 <= 26**name_length
    assert _shared_price(n, regular, equal, name_length) == shared


def _shared_price(n: int, regular: int, equal: int, width: int) -> int:
    fixed = 16 + 2 * n + width + 2 * (3 * width + 16) + 4 * (width + 6)
    return fixed + (4 * width + 20) * regular - (2 * width + 8) * equal


def _check_weighted_counter_bounds() -> None:
    """Price two omissions per dirty h5 label past the singleton palette."""
    from .weighted_counter import (
        _SEGMENTS,
        _crossing,
        counter_omissions,
        counter_palettes,
        shared_at_loss,
    )

    third, (clean, single, double, triple) = counter_palettes()

    def equal(blocks: tuple[str, ...]) -> int:
        return sum(
            block[: len(block) // 2] == block[len(block) // 2 :] for block in blocks
        )

    assert tuple(map(len, third)) == (16, 64, 80, 48, 36, 8)
    assert tuple(map(equal, third)) == (4, 0, 8, 0, 2, 0)
    assert tuple(map(len, (clean, single, double, triple))) == (256, 2048, 6656, 11776)
    assert tuple(map(equal, (clean, single, double, triple))) == (16, 0, 64, 0)

    clean_five = len(clean) ** 2
    single_five = 2 * len(clean) * len(single)
    equal_regular = len(clean) + equal(clean) + sum(map(equal, third[:4])) + 2

    # Every h5 beyond the singleton palette pays two loss units. One
    # representative per h5 covers each dirty h4, so charge its excess
    # loss above two before crediting any cheaper rules.
    # A deficit below the per-omission rate retains every positive credit
    # and leaves even h4 excess. An optional equal cost-four state saves
    # one rule but still contributes even excess. Odd loss wastes a unit.
    assert (len(triple) + 2 * len(third[4]) + 3 * len(third[5])) % 2 == 0

    expensive = len(third[4]) + len(third[5])
    used = (
        single_five
        + 2 * len(double)
        + 3 * len(triple)
        + 4 * len(third[4])
        + 5 * len(third[5])
    )
    cases = (
        (26, 5, 131_841_498, 1_054_730_825),
        (27, 5, 261_483_624, 2_091_867_833),
        (28, 6, 525_107_598, 4_200_859_625),
        (29, 6, 1_047_997_500, 8_383_978_841),
        (30, 6, 2_084_476_638, 16_675_811_945),
        (31, 6, 4_151_429_644, 33_211_435_993),
        (32, 6, 8_264_930_634, 66_119_443_913),
        (33, 7, 16_655_418_548, 133_243_347_225),
        (34, 7, 33_187_476_242, 265_499_808_777),
        (35, 7, 66_048_085_320, 528_384_681_401),
    )
    for n, width, source, workspace in cases:
        rate = 2 * width + 10
        equal_credit = 2 * width + 8
        price_credit = rate * single_five + 2 * rate * (len(single) + len(double))
        price_credit += rate * len(triple) - equal_credit * equal(double)
        # Higher-cost h3 labels spend their lower-level loss first.
        price_credit += 2 * rate * len(third[4]) - equal_credit * equal(third[4])
        price_credit += rate * len(third[5])
        omissions = counter_omissions(n)
        groups = 1 << (n - 6)
        high = 2 * groups - 1
        regular = high + clean_five + len(clean) + sum(map(len, third[:4])) + 14
        assert regular + omissions + len(single) + 4 <= 26**width
        base = _shared_price(n, regular, equal_regular, width) + price_credit
        if width == 5:
            assert base == 5 * (1 << n) // 4 + 2 * n + 24_191_111
        elif width == 6:
            assert base == 11 * (1 << n) // 8 + 2 * n + 26_610_150
        else:
            assert base == 3 * (1 << n) // 2 + 2 * n + 29_029_189
        assert _tree_price(n, omissions) == source
        assert 8 * (source - 145) + 1 == workspace

        # The fill spends the frontier in crossing order. The crossing
        # loss is the first even loss whose shared size reaches the
        # tree; the previous achievable even loss still ships shared.
        _, takes = _crossing(n, width)
        assert (
            sum(
                per_tile * take
                for (_, per_tile, _), take in zip(_SEGMENTS, takes, strict=True)
            )
            == omissions - used
        )
        assert all(
            take <= count for take, (count, _, _) in zip(takes, _SEGMENTS, strict=True)
        )
        assert shared_at_loss(n, omissions) > source
        segment = max(i for i, take in enumerate(takes) if take > 0)
        per_tile = _SEGMENTS[segment][1]
        previous = omissions - (per_tile if per_tile % 2 == 0 else 2 * per_tile)
        assert shared_at_loss(n, previous) < _tree_price(n, previous)
        fill = sum(takes)
        dirtier = len(double) + len(triple) + expensive + fill
        if n == 26:
            assert clean_five + dirtier <= groups == single_five
        elif n == 27:
            assert 0 < single_five + dirtier - groups < groups - clean_five
        else:
            assert clean_five <= single_five + dirtier < groups
            assert groups // clean_five < clean_five
        names = (
            regular + single_five + dirtier + len(single) + len(double) + len(triple)
        )
        names += 2 * expensive + 4
        assert 26 ** (width - 1) < names <= 26**width
