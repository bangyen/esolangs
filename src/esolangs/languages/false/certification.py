"""Language-owned verification policy."""

from esolangs.registry._certification import CertificationSpec

CERTIFICATION = CertificationSpec(
    reader_checked=True,
    # Parity is symmetric and takes the counted route; a table of all three
    # inputs with no two alike takes the tree.
    folding_probe=(
        "00101101",
        ("11110000", "00001111", "11001100", "00110011", "10101010", "01010101"),
    ),
)
