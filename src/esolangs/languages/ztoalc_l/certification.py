"""ZTOALC L's folding probe takes the arrays."""

from esolangs.registry._certification import CertificationSpec

# A random table of four inputs, and tables that ignore its first or its last.
# A walk answers parity (194 -> 155 chars, 2026-12-26) but no table of one input.
_TABLE = "0100011111100101"
CERTIFICATION = CertificationSpec(
    folding_probe=(
        _TABLE,
        (_TABLE[8:] * 2, "".join(bit * 2 for bit in _TABLE[::2])),
    )
)
