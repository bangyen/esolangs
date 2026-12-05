"""Table semantics through the public source-binding path."""

from itertools import product

from esolangs import generate, run
from esolangs.operations.instantiation import instantiate


def test_folded_and_wrapped_templates() -> None:
    _check_shared_route()
    _check_counter_extrema()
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


def _counter_shared_price(n: int, *, upper: bool = False) -> int:
    """Price the witness or bound every split-pair table, without building it."""
    from esolangs.languages.trml.tests.resource_witnesses import counter_height

    height = counter_height(n)
    states = []
    for level in range(2, n + 1):
        digits = 1 << (level - 1)
        if upper:
            distinct = 1 << min(n - level, digits)
            equal = 0
        elif level > height:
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
    assert _counter_shared_price(22, upper=True) < 146 + 2 * (1 << 22) + 44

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
