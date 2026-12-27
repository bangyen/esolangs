"""Language-owned verification policy."""

from esolangs.registry._certification import CertificationSpec

CERTIFICATION = CertificationSpec(
    # Parity's walk loops, so only the input count's digits grow.
    size_bound=lambda _n: 158,
    # Parity is a two-state walk, 154 chars to the 147 of a one-input table,
    # so the probe is a table of all three inputs with no two alike.
    folding_probe=(
        "00101101",
        ("11110000", "00001111", "11001100", "00110011", "10101010", "01010101"),
    ),
)
