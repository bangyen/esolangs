"""Language-owned verification policy."""

from esolangs.registry._certification import CertificationSpec

# Seeded `2^8460347622` materializes over a gigabyte before the step cap.
# Four random digits keep literal exponents below 10,000.
CERTIFICATION = CertificationSpec(
    fuzz_max_digits=4,
    # Parity is symmetric and takes the counted route; a table of all three
    # inputs with no two alike takes the tree.
    folding_probe=(
        "00101101",
        ("11110000", "00001111", "11001100", "00110011", "10101010", "01010101"),
    ),
)
