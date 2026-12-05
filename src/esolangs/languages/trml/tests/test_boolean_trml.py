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
    )
    for n, loss, source, shared, workspace, names in cases:
        _check_large_upper(n, loss, source)
        (table,) = resource_tables(n)
        _check_large_witness(table, n, loss, shared, names)
        assert 8 * (source - 145) + 1 == workspace


def _check_large_upper(n: int, loss: int, source: int) -> None:
    gross = 146 + 2 * (1 << n) + 2 * n
    assert gross - 2 * loss == source

    # If the tree beats the target it loses fewer than this many nodes.
    # Each dirty h4 occurrence of cost e pays one dirty h5 reference,
    # one dirty h4 label if e >= 2, and at most e - 2 expensive h3
    # labels. At e = 1 there are only 8*2**8 possible h4 labels.
    high = sum(1 << (n - height) for height in range(6, n + 1))
    clean4 = 1 << 8
    clean5 = 1 << 16
    cheap3 = 16 + 64 + 80  # 96 two-defect states minus 16 with a constant h2.
    regular = high + clean4 + clean5 + cheap3 + 14
    extras = loss - 1 + 8 * clean4
    assert regular + extras + 4 <= 26**4
    # Clean h4/h5, light h3 and h2 equal-child labels each save 16.
    equal = 16 + 256 + 12 + 2
    fixed = 16 + 2 * n + 4 + 2 * 28 + 2 * 20
    assert fixed + 36 * (regular + extras) - 16 * equal <= source

    if n == 23:
        # The budget stops exactly before the first five-character name.
        assert regular + extras + 4 == 26**4


def _check_large_witness(
    table: str, n: int, loss: int, shared: int, name_length: int
) -> None:
    assert len(table) == 1 << n
    # Count aligned unsplit pairs and rule out compressed height-two blocks.
    assert sum(a == b for a, b in zip(table[::2], table[1::2], strict=True)) == loss
    assert not any(
        a == b == c == d
        for a, b, c, d in zip(*(table[i::4] for i in range(4)), strict=True)
    )
    regular = 0
    equal = 0
    height_six = 1 << (n - 6)
    for height, expected in enumerate(
        (2, 14, 160, 2384, 65_536 + loss - 80, height_six), start=1
    ):
        block = 1 << height
        states = {table[i : i + block] for i in range(0, len(table), block)}
        states.difference_update({"0" * block, "1" * block})
        assert len(states) == expected
        if height > 1:
            regular += len(states)
            equal += sum(state[: block // 2] == state[block // 2 :] for state in states)
        if height == 6:
            assert all(state[:32] != state[32:] for state in states)
    regular += height_six - 1
    assert 26 ** (name_length - 1) < regular + 4 <= 26**name_length
    fixed = 16 + 2 * n + name_length + 2 * (3 * name_length + 16)
    fixed += 4 * (name_length + 6)
    assert (
        fixed + (4 * name_length + 20) * regular - (2 * name_length + 8) * equal
        == shared
    )
