"""Model selection for n>=4: every candidate layout races on area.

Lives apart from ``__init__`` because the candidates import it back (a real
cycle), so ``__init__`` imports this module lazily, once.  Every name tests
monkeypatch is looked up at call time, through its module or a local import:
bound here, a patch made after the first import would never reach it, and a
first import under a patch would keep it (a zero pool floor made every later
build route the H pool, 2.3 s -> 6.2 s).
"""

from __future__ import annotations

from esolangs.languages.circuit_diagram.generator import (
    _essential_table,
    bundled_banks,
)
from esolangs.languages.circuit_diagram.generator.address_matrix import AddressMatrix
from esolangs.languages.circuit_diagram.generator.layout import _Layout, _layout_area


def select_competing_model(truth_table: str, inputs: int) -> _Layout | AddressMatrix:
    """Return the least-area lookup, primitive fold or bundled bank."""
    from esolangs.languages.circuit_diagram.generator.hpool import _large_pool_layout

    used, projected = _essential_table(truth_table, inputs)
    best: _Layout | AddressMatrix = AddressMatrix(projected, used, inputs)
    if len(used) >= 4:  # Both decoders retain at least one address bit.
        shifted = AddressMatrix(projected, used, inputs, extra_row_bit=True)
        best = min(best, shifted, key=_layout_area)
    area = _layout_area(best)
    if len(used) <= 8:
        primitive = _large_pool_layout(
            projected, input_order=used, port_inputs=inputs, ceiling=area
        )
        if primitive is not None and _layout_area(primitive) <= area:
            best, area = primitive, _layout_area(primitive)
    bank = bundled_banks.bundled_class_bank_candidate(truth_table, area)
    return bank if bank is not None and _layout_area(bank) < area else best
