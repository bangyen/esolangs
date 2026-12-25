"""Language-owned verification policy."""

from esolangs.registry._certification import CertificationSpec

CERTIFICATION = CertificationSpec(
    reader_checked=True,
    # Parity's walk takes 28 characters at any arity.
    size_bound=lambda _: 28,
    # Parity is walked; a table of all three inputs with no two alike is not.
    folding_probe=(
        "00101101",
        ("11110000", "00001111", "11001100", "00110011", "10101010", "01010101"),
    ),
)
