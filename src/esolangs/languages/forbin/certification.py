"""Language-owned verification policy."""

from esolangs.registry._certification import CertificationSpec

CERTIFICATION = CertificationSpec(
    # Parity takes the inline walk, one cell toggled; this table of all three
    # inputs takes the tree.
    folding_probe=(
        "00101101",
        ("11110000", "00001111", "11001100", "00110011", "10101010", "01010101"),
    ),
)
