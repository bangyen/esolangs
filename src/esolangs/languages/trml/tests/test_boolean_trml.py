"""Table semantics through the public source-binding path."""

from itertools import product

from esolangs import generate, run
from esolangs.operations.instantiation import instantiate


def test_folded_and_wrapped_templates() -> None:
    _check_shared_route()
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
